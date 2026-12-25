"""OpenTV project interop: inspect, safely extract, deliver and export OpenTV projects (stdlib only).

An OpenTV project is a folder (or a ``.opentv.zip`` archive of one) holding ``project.json``,
``canvases/*.canvas.json``, ``assets-index.json`` and the files under ``assets/``.  Archives are
read in place for inspection; delivery steps extract only the entries they need into a
temporary directory.
"""

from __future__ import annotations

import contextlib
import copy
import json
import os
import re
import shutil
import stat
import tempfile
import zipfile
import zlib
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterator

from . import media, music, release as release_mod

SCHEMA_VERSION = 1
MAX_ARCHIVE_ENTRIES = 50_000
MAX_ARCHIVE_BYTES = 4 * 1024**3
MAX_METADATA_BYTES = 32 * 1024 * 1024
# OpenTV's own archive reader (shared/project-archive.ts) rejects imports above 512 MiB.
MAX_IMPORT_ARCHIVE_BYTES = 512 * 1024 * 1024

PROJECT_KINDS = ("short-drama", "comic-drama", "video", "custom")
ASPECT_RATIOS = ("auto", "9:16", "16:9", "1:1", "4:3", "3:4", "3:2", "2:3", "21:9", "2.39:1")
TIMELINE_ASPECT_RATIOS = ("9:16", "16:9", "1:1", "4:3")
CANVAS_ID = "canvas-1"
CANVAS_FILE = "canvases/canvas-1.canvas.json"
FINAL_ASSET = "assets/videos/final.mp4"
FINAL_ROOT = "final.mp4"
DEFAULT_PROJECT_ID = "opentv-project"
EXPORT_FILES = ("assets-index.json", FINAL_ASSET, CANVAS_FILE, FINAL_ROOT, "project.json")

_RESERVED_INDEX_KEYS = frozenset({"schemaVersion"})
_IGNORED_PARTS = frozenset({"__MACOSX", ".DS_Store"})
_IGNORED_LEAVES = frozenset({"thumbs.db", "desktop.ini"})
_DRIVE = re.compile(r"^[A-Za-z]:")
_ID_UNSAFE = re.compile(r"[^a-zA-Z0-9_-]")
_ID_WORD = re.compile(r"[a-zA-Z0-9]")
_CANVAS_GLOB = re.compile(r"^canvases/[^/]+\.canvas\.json$")
_CHUNK = 1 << 20
_ARCHIVE_READ_ERRORS = (zipfile.BadZipFile, EOFError, ValueError, NotImplementedError, RuntimeError, zlib.error)


class OpenTVError(media.MediaError):
    """Invalid or unsafe OpenTV project input."""


# --------------------------------------------------------------------------- paths


def is_safe_rel_path(rel: str) -> bool:
    """True for a relative POSIX path that cannot escape or alias its root."""
    if not isinstance(rel, str) or not rel:
        return False
    if "\0" in rel or ":" in rel or "\\" in rel or rel.startswith("/") or _DRIVE.match(rel):
        return False
    return all(part and not part.endswith((".", " ")) for part in rel.split("/"))


def _ignored(name: str) -> bool:
    parts = name.rstrip("/").split("/")
    return any(part in _IGNORED_PARTS for part in parts) or parts[-1].lower() in _IGNORED_LEAVES


def _under(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def _now() -> str:
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"


def _is_symlink_entry(info: zipfile.ZipInfo) -> bool:
    return stat.S_ISLNK(info.external_attr >> 16)


# --------------------------------------------------------------------------- archive scanning


def _scan_zip(archive: zipfile.ZipFile) -> tuple[str, dict[str, zipfile.ZipInfo]]:
    """Validate every entry and return ``(prefix, {project-relative path: entry})``."""
    infos = archive.infolist()
    if len(infos) > MAX_ARCHIVE_ENTRIES:
        raise OpenTVError(f"archive exceeds extraction limits: more than {MAX_ARCHIVE_ENTRIES} entries")
    expanded = metadata = 0
    files: list[zipfile.ZipInfo] = []
    seen: set[str] = set()
    for info in infos:
        metadata += len(info.orig_filename.encode("utf-8", "surrogateescape")) + len(info.extra) + len(info.comment)
        expanded += info.file_size
        if metadata > MAX_METADATA_BYTES or expanded > MAX_ARCHIVE_BYTES:
            raise OpenTVError("archive exceeds extraction limits")
        name = info.orig_filename
        if _is_symlink_entry(info):
            raise OpenTVError(f"unsafe path in archive (symlink): {name!r}")
        is_dir = name.endswith("/")
        if not is_safe_rel_path(name[:-1] if is_dir else name):
            raise OpenTVError(f"unsafe path in archive: {name!r}")
        if is_dir or _ignored(name):
            continue
        if name in seen:
            raise OpenTVError(f"unsafe path in archive (duplicate entry): {name!r}")
        seen.add(name)
        files.append(info)
    if not files:
        raise OpenTVError("invalid OpenTV archive: no files found")
    prefix = _project_prefix(files)
    entries: dict[str, zipfile.ZipInfo] = {}
    for info in files:
        name = info.filename
        if name.startswith(prefix):
            entries[name[len(prefix):]] = info
        elif "/" in name:
            raise OpenTVError(f"invalid OpenTV archive: entry outside project folder: {name!r}")
    return prefix, entries


def _project_prefix(files: list[zipfile.ZipInfo]) -> str:
    if any(info.filename == "project.json" for info in files):
        return ""
    folders = sorted({info.filename[: -len("project.json")] for info in files
                      if re.fullmatch(r"[^/]+/project\.json", info.filename)})
    if len(folders) > 1:
        raise OpenTVError(f"invalid OpenTV archive: contains {len(folders)} project folders; "
                          "import one project at a time")
    if not folders:
        raise OpenTVError("invalid OpenTV archive: missing project.json")
    return folders[0]


def _open_zip(path: Path) -> zipfile.ZipFile:
    try:
        size = path.stat().st_size
    except OSError as exc:
        raise OpenTVError(f"cannot read archive {path}: {exc.strerror or exc}") from None
    if size == 0:
        raise OpenTVError(f"archive is empty: {path}")
    if size > MAX_ARCHIVE_BYTES:
        raise OpenTVError(f"archive exceeds maximum allowed size: {path}")
    try:
        return zipfile.ZipFile(path)
    except (zipfile.BadZipFile, zipfile.LargeZipFile, ValueError, EOFError) as exc:
        raise OpenTVError(f"corrupt OpenTV archive {path.name}: {exc}") from None


def _copy_entry(archive: zipfile.ZipFile, info: zipfile.ZipInfo, target: Path) -> None:
    try:
        with archive.open(info) as src, open(target, "xb") as dst:
            while block := src.read(_CHUNK):
                dst.write(block)
    except _ARCHIVE_READ_ERRORS as exc:
        target.unlink(missing_ok=True)
        raise OpenTVError(f"corrupt archive entry {info.filename!r}: {exc}") from None


# --------------------------------------------------------------------------- project sources


class _Project:
    """Read-only view over an OpenTV project folder or archive."""

    def __init__(self, source: Path | str):
        self.path = Path(source)
        self.name = self.path.name
        self.archive: zipfile.ZipFile | None = None
        self.entries: dict[str, zipfile.ZipInfo] = {}
        if not self.path.exists():
            raise OpenTVError(f"OpenTV source not found: {self.path}")
        if self.path.is_dir():
            self.type = "folder"
            self.root = self.path.resolve()
            self.name = self.root.name
            self.files = self._walk()
        elif self.path.suffix.lower() == ".zip":
            self.type = "zip"
            self.archive = _open_zip(self.path)
            try:
                _, self.entries = _scan_zip(self.archive)
            except BaseException:
                self.archive.close()
                raise
            self.files = set(self.entries)
        else:
            raise OpenTVError(f"not an OpenTV project folder or .zip archive: {self.path}")

    def close(self) -> None:
        if self.archive is not None:
            self.archive.close()

    def __enter__(self) -> _Project:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def _walk(self) -> set[str]:
        files: set[str] = set()
        for dirpath, dirnames, filenames in os.walk(self.root):
            dirnames[:] = [d for d in dirnames if d not in _IGNORED_PARTS]
            base = Path(dirpath)
            for filename in filenames:
                full = base / filename
                rel = full.relative_to(self.root).as_posix()
                if _ignored(rel) or not is_safe_rel_path(rel):
                    continue
                if full.is_symlink() and not _under(full.resolve(), self.root):
                    continue
                if full.is_file():
                    files.add(rel)
        return files

    def local_path(self, rel: str) -> Path:
        if not is_safe_rel_path(rel):
            raise OpenTVError(f"unsafe path in OpenTV project: {rel!r}")
        path = self.root / rel
        if not _under(path.resolve(), self.root):
            raise OpenTVError(f"path escapes the OpenTV project: {rel!r}")
        return path

    def read_bytes(self, rel: str) -> bytes:
        if rel not in self.files:
            raise OpenTVError(f"missing {rel} in OpenTV project {self.name}")
        if self.archive is not None:
            info = self.entries[rel]
            if info.file_size > MAX_METADATA_BYTES:
                raise OpenTVError(f"archive document exceeds maximum allowed size: {rel}")
            try:
                return self.archive.read(info)
            except _ARCHIVE_READ_ERRORS as exc:
                raise OpenTVError(f"corrupt archive document {rel}: {exc}") from None
        path = self.local_path(rel)
        if path.stat().st_size > MAX_METADATA_BYTES:
            raise OpenTVError(f"document exceeds maximum allowed size: {rel}")
        return path.read_bytes()

    def read_json(self, rel: str) -> Any:
        try:
            return json.loads(self.read_bytes(rel).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise OpenTVError(f"{rel} in OpenTV project {self.name} is not valid JSON: {exc}") from None

    def materialize(self, rel: str, directory: Path) -> Path:
        """A readable local path for ``rel``: the file itself for folders, an extracted copy for archives."""
        if rel not in self.files:
            raise OpenTVError(f"asset file is missing from OpenTV project {self.name}: {rel}")
        if self.archive is None:
            return self.local_path(rel)
        target = directory / PurePosixPath(rel).name
        _copy_entry(self.archive, self.entries[rel], target)
        return target

    @contextlib.contextmanager
    def open_binary(self, rel: str) -> Iterator[Any]:
        """A readable binary stream for the project file ``rel``."""
        if rel not in self.files:
            raise OpenTVError(f"asset file is missing from OpenTV project {self.name}: {rel}")
        if self.archive is None:
            with open(self.local_path(rel), "rb") as handle:
                yield handle
            return
        try:
            handle = self.archive.open(self.entries[rel])
        except _ARCHIVE_READ_ERRORS as exc:
            raise OpenTVError(f"corrupt archive entry {rel!r}: {exc}") from None
        with handle:
            yield handle


def _check_schema(doc: dict[str, Any], label: str) -> None:
    if "schemaVersion" not in doc:
        return
    version = doc["schemaVersion"]
    if isinstance(version, bool) or not isinstance(version, int) or version < 1:
        raise OpenTVError(f"{label}: invalid schemaVersion {version!r}")
    if version > SCHEMA_VERSION:
        raise OpenTVError(f"{label}: unsupported schemaVersion {version} (supported: {SCHEMA_VERSION})")


def _external_url(url: Any) -> bool:
    return isinstance(url, str) and re.match(r"(?:https?://|data:|blob:)", url, re.IGNORECASE) is not None


def _foreign_ref(ref: Any) -> bool:
    """Asset refs owned by another project or served from an external URL (OpenTV never checks them locally)."""
    return isinstance(ref, dict) and (bool(ref.get("sourceProjectId")) or _external_url(ref.get("url")))


def _asset_ref_path(ref: Any) -> Any:
    if isinstance(ref, dict):
        if _foreign_ref(ref):
            return None
        return ref.get("relativePath")
    return ref


def _list_field(value: Any, label: str, field: str) -> list[Any]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise OpenTVError(f"{label}: {field} must be a list")
    return value


def _ref_groups(data: dict[str, Any]) -> list[list[Any]]:
    groups = [data.get("inputAssets"), data.get("outputAssets")]
    groups += [take.get("outputAssets") for take in data.get("takeHistory") or [] if isinstance(take, dict)]
    return [group for group in groups if isinstance(group, list)]


def _stage_slots(data: dict[str, Any]) -> list[tuple[dict[str, Any], str]]:
    """``(holder, key)`` slots of every stage3d asset path on a node (mirrors OpenTV's checkCanvasAssets)."""
    stage = data.get("stage3d")
    if not isinstance(stage, dict):
        return []
    slots = [(stage, "glbRelativePath"), (stage, "backdropImagePath")]
    slots += [(prop, "glbRelativePath") for prop in stage.get("props") or [] if isinstance(prop, dict)]
    slots += [(cam, "lastCapturePath") for cam in stage.get("cameras") or []
              if isinstance(cam, dict) and not _external_url(cam.get("lastCaptureUrl"))]
    slots += [(snap, "assetPath") for snap in stage.get("snapshots") or [] if isinstance(snap, dict)]
    return slots


def _canvas_refs(canvas: dict[str, Any], label: str) -> tuple[list[tuple[str, dict[str, Any]]], list[str]]:
    """``([(path, ref fields)], [lastRenderedAssetPath in node order])`` for one canvas document."""
    refs: list[tuple[str, dict[str, Any]]] = []
    rendered: list[str] = []

    def add(value: Any, fields: Any = None) -> str | None:
        if value is None or value == "":
            return None
        if not isinstance(value, str) or not is_safe_rel_path(value):
            raise OpenTVError(f"unsafe asset path in {label}: {value!r}")
        refs.append((value, fields if isinstance(fields, dict) else {}))
        return value

    nodes = canvas.get("nodes")
    if nodes is None:
        nodes = []
    if not isinstance(nodes, list):
        raise OpenTVError(f"{label}: nodes must be a list")
    for node in nodes:
        if not isinstance(node, dict):
            continue
        data = node.get("data")
        if not isinstance(data, dict):
            continue
        for group in (
            _list_field(data.get("inputAssets"), label, "inputAssets"),
            _list_field(data.get("outputAssets"), label, "outputAssets"),
        ):
            for ref in group:
                if not _foreign_ref(ref):
                    add(_asset_ref_path(ref), ref)
        for take in _list_field(data.get("takeHistory"), label, "takeHistory"):
            if isinstance(take, dict):
                for ref in _list_field(take.get("outputAssets"), label, "takeHistory.outputAssets"):
                    if not _foreign_ref(ref):
                        add(_asset_ref_path(ref), ref)
        stage3d = data.get("stage3d")
        if stage3d is not None:
            if not isinstance(stage3d, dict):
                raise OpenTVError(f"{label}: stage3d must be an object")
            _list_field(stage3d.get("props"), label, "stage3d.props")
            _list_field(stage3d.get("cameras"), label, "stage3d.cameras")
            _list_field(stage3d.get("snapshots"), label, "stage3d.snapshots")
            for holder, key in _stage_slots(data):
                add(holder.get(key), {})
        timeline = data.get("editorTimeline")
        if isinstance(timeline, dict):
            for clip in _list_field(timeline.get("clips"), label, "editorTimeline.clips"):
                if isinstance(clip, dict) and not clip.get("sourceProjectId"):
                    add(clip.get("assetPath"))
            path = add(timeline.get("lastRenderedAssetPath"))
            if path is not None:
                rendered.append(path)
    return refs, rendered


def _node_kind(node: Any) -> str:
    if not isinstance(node, dict):
        return "unknown"
    data = node.get("data") if isinstance(node.get("data"), dict) else {}
    return str(data.get("nodeType") or node.get("type") or "unknown")


def _analyze(project: _Project) -> dict[str, Any]:
    """Parse and cross-check a project; returns the inspect report plus private ``_`` keys."""
    if "project.json" not in project.files:
        raise OpenTVError(f"missing project.json in OpenTV project {project.name}")
    doc = project.read_json("project.json")
    if not isinstance(doc, dict):
        raise OpenTVError("project.json must be a JSON object")
    _check_schema(doc, "project.json")
    entries = doc.get("canvases") or []
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        raise OpenTVError("project.json: canvases must be a list of objects")
    ordered = sorted(enumerate(entries), key=lambda pair: (
        pair[1]["order"] if isinstance(pair[1].get("order"), (int, float)) and not isinstance(pair[1].get("order"), bool)
        else float("inf"), pair[0]))
    canvas_files: list[tuple[dict[str, Any], str]] = []
    for _, entry in ordered:
        file = entry.get("file")
        if not is_safe_rel_path(file):
            raise OpenTVError(f"unsafe canvas path in project.json: {file!r}")
        if file not in project.files:
            raise OpenTVError(f"missing canvas file referenced by project.json: {file}")
        canvas_files.append((entry, file))
    listed = {file for _, file in canvas_files}
    canvas_files += [({}, file) for file in sorted(project.files) if _CANVAS_GLOB.match(file) and file not in listed]

    canvases: list[dict[str, Any]] = []
    canvas_docs: list[tuple[dict[str, Any], str, dict[str, Any]]] = []
    refs: list[tuple[str, dict[str, Any]]] = []
    rendered: list[str] = []
    for entry, file in canvas_files:
        canvas = project.read_json(file)
        if not isinstance(canvas, dict):
            raise OpenTVError(f"{file} must be a JSON object")
        _check_schema(canvas, file)
        nodes = canvas.get("nodes") or []
        if not isinstance(nodes, list):
            raise OpenTVError(f"{file}: nodes must be a list")
        kinds: dict[str, int] = {}
        for node in nodes:
            kind = _node_kind(node)
            kinds[kind] = kinds.get(kind, 0) + 1
        canvases.append({"id": str(entry.get("id") or canvas.get("id") or ""),
                         "name": str(entry.get("name") or canvas.get("name") or ""),
                         "file": file, "nodes": len(nodes), "kinds": kinds})
        canvas_refs, canvas_rendered = _canvas_refs(canvas, file)
        refs += canvas_refs
        rendered += canvas_rendered
        canvas_docs.append((entry, file, canvas))
    refs += [(path, {}) for path in _project_paths(doc) if is_safe_rel_path(path)]

    index: dict[str, dict[str, Any]] = {}
    raw: dict[str, Any] = {}
    if "assets-index.json" in project.files:
        raw = project.read_json("assets-index.json")
        if not isinstance(raw, dict):
            raise OpenTVError("assets-index.json must be a JSON object")
        for key, item in raw.items():
            if key in _RESERVED_INDEX_KEYS:
                continue
            item = item if isinstance(item, dict) else {}
            rel_path = item.get("relativePath")
            if not is_safe_rel_path(key) or (rel_path is not None and not is_safe_rel_path(rel_path)):
                raise OpenTVError(f"unsafe asset path in assets-index.json: {key!r}")
            index[key] = item

    fields: dict[str, dict[str, Any]] = {}
    for path, ref in refs:
        fields.setdefault(path, ref)
    paths = set(index) | set(fields) | {f for f in project.files if f.startswith("assets/")}
    assets = []
    for path in sorted(paths):
        meta = index.get(path) or fields.get(path) or {}
        assets.append({"path": path, "name": str(meta.get("name") or PurePosixPath(path).name),
                       "kind": meta.get("kind"), "category": meta.get("category"), "role": meta.get("role"),
                       "indexed": path in index, "present": path in project.files})
    missing = sorted(a["path"] for a in assets if a["path"].startswith("assets/") and not a["present"])

    def present(items: Any) -> list[str]:
        return [p for p in items if p in project.files]

    finals = sorted(p for p, item in index.items() if "final" in (item.get("role"), item.get("category")))
    videos = sorted(f for f in project.files if re.fullmatch(r"assets/videos/[^/]+\.mp4", f, re.IGNORECASE))
    final_videos = [f for f in videos if PurePosixPath(f).name.lower().startswith("final")]
    tiers = [present(rendered), present(finals), present([FINAL_ROOT]), final_videos, videos]
    final_video = next((tier[0] for tier in tiers if tier), None)
    output_videos = sorted({p for tier in tiers for p in tier})

    tags = doc.get("tags")
    return {
        "kind": "opentv-inspect",
        "schema_version": SCHEMA_VERSION,
        "source": {"type": project.type, "name": project.name},
        "project": {
            "id": str(doc.get("id") or ""),
            "name": str(doc.get("name") or ""),
            "description": doc.get("description") if isinstance(doc.get("description"), str) else None,
            "kind": str(doc.get("kind") or ""),
            "aspectRatio": str(doc.get("aspectRatio") or ""),
            "activeCanvasId": doc.get("activeCanvasId") if isinstance(doc.get("activeCanvasId"), str) else None,
            "schemaVersion": SCHEMA_VERSION,
            "canvasCount": len(canvases),
            "nodeCount": sum(c["nodes"] for c in canvases),
            "tags": list(tags) if isinstance(tags, list) else [],
        },
        "canvases": canvases,
        "assets": assets,
        "assetCount": len(assets),
        "missingAssets": missing,
        "outputVideos": output_videos,
        "finalVideo": final_video,
        "_index": index,
        "_files": project.files,
        "_fields": fields,
        "_project_doc": doc,
        "_canvas_docs": canvas_docs,
        "_raw_index": raw,
    }


def _project_paths(doc: dict[str, Any]) -> list[Any]:
    """Project-level asset paths: ``coverAssetPath`` and every ``entities[].refAssetPath``."""
    entities = doc.get("entities")
    return [doc.get("coverAssetPath")] + [
        entity.get("refAssetPath") for entity in (entities if isinstance(entities, list) else [])
        if isinstance(entity, dict)]


def _public(report: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in report.items() if not key.startswith("_")}


def inspect_project(source: Path | str) -> dict[str, Any]:
    """Describe an OpenTV project folder or archive without extracting it."""
    with _Project(source) as project:
        return _public(_analyze(project))


# --------------------------------------------------------------------------- asset resolution


def _candidates(report: dict[str, Any]) -> list[str]:
    files = report["_files"]
    paths = set(report["_index"]) | {f for f in files if f.startswith("assets/")}
    if FINAL_ROOT in files:
        paths.add(FINAL_ROOT)
    return sorted(paths)


def _available(report: dict[str, Any], limit: int = 40) -> str:
    paths = [p for p in _candidates(report) if p in report["_files"]]
    if not paths:
        return "(none)"
    shown = ", ".join(paths[:limit])
    return shown + (f", … ({len(paths) - limit} more)" if len(paths) > limit else "")


def _resolve(report: dict[str, Any], asset: str | None) -> str:
    """Project-relative path of the selected asset (default: the final video)."""
    name = report["project"]["name"] or report["source"]["name"]
    if asset is None:
        if report["finalVideo"] is None:
            raise OpenTVError(f"no final video found in OpenTV project {name!r}; pass --asset NAME to "
                              f"choose one of the available assets: {_available(report)}")
        return report["finalVideo"]
    if any(ch in asset for ch in "/\\\0") or asset in (".", "..") or _DRIVE.match(asset):
        if not is_safe_rel_path(asset):
            raise OpenTVError(f"unsafe --asset path: {asset!r}")
    index = report["_index"]
    candidates = _candidates(report)
    tiers: list[Callable[[str], bool]] = [
        lambda p: p == asset or index.get(p, {}).get("relativePath") == asset,
        lambda p: index.get(p, {}).get("id") == asset,
        lambda p: index.get(p, {}).get("name") == asset,
        lambda p: PurePosixPath(p).name == asset,
    ]
    for match in tiers:
        hits = [p for p in candidates if match(p)]
        if len(hits) > 1:
            raise OpenTVError(f"--asset {asset!r} is ambiguous in OpenTV project {name!r}: matches "
                              f"{', '.join(hits)}; pass the relative path instead")
        if hits:
            if hits[0] not in report["_files"]:
                raise OpenTVError(f"asset {asset!r} is indexed but its file is missing: {hits[0]}")
            return hits[0]
    raise OpenTVError(f"no asset matches --asset {asset!r} in OpenTV project {name!r}; "
                      f"available assets: {_available(report)}")


def resolve_asset(source: Path | str, asset: str | None = None) -> str:
    """Project-relative path selected by ``asset`` (or the final video) in a folder or archive."""
    with _Project(source) as project:
        return _resolve(_analyze(project), asset)


def _scratch_dir() -> Path | None:
    """Where commands without an output file unpack media: ``TMPDIR`` when set, else the user cache.

    Never the system default, which is ``/tmp`` and often a RAM disk.
    """
    if os.environ.get("TMPDIR"):
        return None
    cache = os.environ.get("XDG_CACHE_HOME", "")
    scratch = (Path(cache) if os.path.isabs(cache) else Path.home() / ".cache") / "trndsttr-media"
    scratch.mkdir(parents=True, exist_ok=True)
    return scratch


@contextlib.contextmanager
def _selected(source: Path | str, asset: str | None,
              temp_dir: Path | None = None) -> Iterator[tuple[Path, str, dict[str, Any]]]:
    """Yield ``(local path, relative path, report)`` for the selected asset; archive copies are temporary."""
    with _Project(source) as project:
        report = _analyze(project)
        rel = _resolve(report, asset)
        if project.archive is None:
            yield project.materialize(rel, Path()), rel, report
            return
        with tempfile.TemporaryDirectory(dir=temp_dir or _scratch_dir(), prefix=".opentv-") as tmp:
            yield project.materialize(rel, Path(tmp)), rel, report


# --------------------------------------------------------------------------- extract


def _remove_tree(path: Path) -> None:
    resolved = path.resolve()
    if resolved == Path(resolved.anchor) or resolved == Path.home().resolve() or _under(Path.cwd().resolve(), resolved):
        raise OpenTVError(f"refusing to remove {path}: unsafe overwrite target")
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink()


def _staging_dir(target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp"))
    umask = os.umask(0)
    os.umask(umask)
    staging.chmod(0o777 & ~umask)
    return staging


def _place_dir(staging: Path, target: Path, overwrite: bool) -> None:
    if target.is_dir() and not target.is_symlink() and not any(target.iterdir()):
        target.rmdir()
    elif target.exists() or target.is_symlink():
        if not overwrite:
            raise OpenTVError(f"refusing to overwrite existing {target}; pass --overwrite")
        _remove_tree(target)
    os.replace(staging, target)


def extract_zip(zip_path: Path | str, dest: Path | str, *, overwrite: bool = False) -> dict[str, Any]:
    """Safely extract an OpenTV archive so that ``dest/project.json`` exists."""
    zip_path, dest = Path(zip_path), Path(dest)
    if not zip_path.is_file():
        raise OpenTVError(f"OpenTV archive not found: {zip_path}")
    if zip_path.suffix.lower() != ".zip":
        raise OpenTVError(f"not a .zip archive: {zip_path}")
    if dest.exists() and not (dest.is_dir() and not any(dest.iterdir())) and not overwrite:
        raise OpenTVError(f"refusing to extract into non-empty {dest}; pass --overwrite")
    with _Project(zip_path) as project:
        _analyze(project)
        archive, entries = project.archive, project.entries
        staging = _staging_dir(dest)
        try:
            root = staging.resolve()
            for rel in sorted(entries):
                target = staging / rel
                if not _under(target.resolve(), root):
                    raise OpenTVError(f"unsafe path in archive: {rel!r}")
                target.parent.mkdir(parents=True, exist_ok=True)
                _copy_entry(archive, entries[rel], target)
            _place_dir(staging, dest, overwrite)
        except BaseException:
            shutil.rmtree(staging, ignore_errors=True)
            raise
    return {"kind": "opentv-extract", "schema_version": SCHEMA_VERSION,
            "source": {"type": "zip", "name": zip_path.name}, "out": str(dest),
            "projectRoot": str(dest), "entries": sorted(entries)}


# --------------------------------------------------------------------------- delivery


def plan(source: Path | str, platform: dict[str, Any], *, asset: str | None = None, frame: str | None = None,
         fit: str = "contain", clip: dict[str, float] | None = None, poster_at: float | None = None,
         ffprobe: str = "ffprobe", runner: media.Runner = media.run_argv) -> dict[str, Any]:
    with _selected(source, asset) as (path, _, _):
        info = media.probe(path, ffprobe, runner)
        return media.plan_media(info, platform, frame=frame, fit=fit, clip=clip, poster_at=poster_at,
                                input_name=path.name)


def render(source: Path | str, out: Path | str, platform: dict[str, Any], *, asset: str | None = None,
           frame: str | None = None, fit: str = "contain", clip: dict[str, float] | None = None,
           poster_at: float | None = None, poster_out: Path | str | None = None, overwrite: bool = False,
           ffmpeg: str = "ffmpeg", ffprobe: str = "ffprobe",
           runner: media.Runner = media.run_argv) -> tuple[int, dict[str, Any]]:
    out = Path(out)
    poster = Path(poster_out) if poster_out is not None else None
    out.parent.mkdir(parents=True, exist_ok=True)
    with _selected(source, asset, temp_dir=out.parent) as (path, _, _):
        return media.render(path, out, platform, frame=frame, fit=fit, clip=clip, poster_at=poster_at,
                            poster_out=poster, overwrite=overwrite, ffmpeg=ffmpeg, ffprobe=ffprobe,
                            runner=runner)


def verify(source: Path | str, platform: dict[str, Any], *, asset: str | None = None,
           ffprobe: str = "ffprobe", runner: media.Runner = media.run_argv) -> tuple[int, dict[str, Any]]:
    with _selected(source, asset) as (path, _, _):
        info = media.probe(path, ffprobe, runner)
    role = (platform.get("music") or {}).get("role")
    audio_only = media.video_stream(info) is None
    if audio_only and role != "distributor":
        raise media.MediaError(
            "input has no video stream; this platform needs a rendered video "
            f"(media render INPUT --platform {platform['id']} --cover ART --out OUT.mp4)"
        )
    checks = media.verify_probe(info, platform, audio_only=audio_only)
    ok = all(c["ok"] for c in checks)
    return (0 if ok else 1), {"kind": "media-verify", "schema_version": 1, "platform": platform["id"],
                              "input": {"name": path.name}, "ok": ok, "checks": checks}


def metadata(source: Path | str, platform: dict[str, Any], *, title: str, description: str | None = None,
             chapters: Any = None, tags: Any = None, generated: list[dict[str, Any]] | None = None,
             asset: str | None = None, ffprobe: str = "ffprobe",
             runner: media.Runner = media.run_argv) -> dict[str, Any]:
    with _selected(source, asset) as (path, _, _):
        info = media.probe(path, ffprobe, runner)
    options: dict[str, Any] = {"input_name": path.name, "title": title, "description": description,
                               "chapters": chapters, "tags": tags}
    if generated:
        options["generated"] = generated
    return media.build_metadata(info, platform, **options)


def _is_audio(rel: str, item: dict[str, Any] | None) -> bool:
    return PurePosixPath(rel).suffix.lower() in music.AUDIO_SUFFIXES or (item or {}).get("kind") == "audio"


def release(source: Path | str, platform: dict[str, Any], out: Path | str, *, asset: str | None = None,
            artist: str | None = None, background: Path | str | None = None,
            cover_dir: Path | str | None = None, normalize: bool = False, recursive: bool = False,
            overwrite: bool = False, ffmpeg: str = "ffmpeg", ffprobe: str = "ffprobe",
            runner: media.Runner = media.run_argv) -> tuple[int, dict[str, Any]]:
    with _Project(source) as project:
        report = _analyze(project)
        index = report["_index"]
        if asset is not None:
            rel = _resolve(report, asset)
            if not _is_audio(rel, index.get(rel)):
                raise OpenTVError(f"--asset {asset!r} selects {rel}, which is not an audio asset")
            selected = [rel]
        else:
            indexed = [p for p, item in index.items() if item.get("kind") == "audio" and p in project.files]
            loose = [f for f in project.files
                     if f.startswith("assets/") and PurePosixPath(f).suffix.lower() in music.AUDIO_SUFFIXES]
            selected = sorted(set(indexed) | set(loose))
            if not selected:
                raise OpenTVError(f"no audio assets found in OpenTV project {project.name}; "
                                  f"pass --asset NAME (available assets: {_available(report)})")
        names: dict[str, str] = {}
        for rel in selected:
            base = PurePosixPath(rel).name
            if base in names:
                raise OpenTVError(f"audio assets {names[base]} and {rel} share the file name {base}; "
                                  "pass --asset NAME to release one of them")
            names[base] = rel
        out = Path(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent, prefix=".opentv-release-") as tmp:
            staging = Path(tmp)
            for base, rel in names.items():
                target = staging / base
                if project.archive is None:
                    shutil.copyfile(project.local_path(rel), target)
                else:
                    _copy_entry(project.archive, project.entries[rel], target)
            return release_mod.build_release(
                staging, platform, out, artist=artist, background=background, cover_dir=cover_dir,
                normalize=normalize, recursive=recursive, overwrite=overwrite, source_label=source,
                ffmpeg=ffmpeg, ffprobe=ffprobe, runner=runner)


# --------------------------------------------------------------------------- export


def _sanitize_id(raw: Any) -> str | None:
    if not isinstance(raw, str):
        return None
    cleaned = _ID_UNSAFE.sub("-", raw.strip())
    if not _ID_WORD.search(cleaned) or ".." in cleaned:
        return None
    return cleaned


PROJECT_ASPECT_RATIOS = tuple(aspect for aspect in ASPECT_RATIOS if aspect != "auto")


def _nearest_aspect(ratio: float, choices: tuple[str, ...]) -> str:
    def distance(aspect: str) -> float:
        width_part, height_part = (float(part) for part in aspect.split(":"))
        return abs(ratio - width_part / height_part)
    return min(choices, key=distance)


def _aspect_from_dims(width: int, height: int) -> str:
    if width <= 0 or height <= 0:
        return "1:1"
    return _nearest_aspect(width / height, PROJECT_ASPECT_RATIOS)


def _orientation(aspect: str) -> int | None:
    """-1 portrait, 0 square, 1 landscape; None for ``auto`` (no fixed shape)."""
    if aspect == "auto":
        return None
    width, height = (float(x) for x in aspect.split(":"))
    return (width > height) - (width < height)


def _timeline_aspect(aspect: str, width: int, height: int) -> str:
    """Editor timelines accept fewer ratios than projects; fall back to the video's own shape."""
    if aspect in TIMELINE_ASPECT_RATIOS:
        return aspect
    if width <= 0 or height <= 0:
        return "1:1"
    return _nearest_aspect(width / height, TIMELINE_ASPECT_RATIOS)


def _json_bytes(doc: Any) -> bytes:
    return (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _export_docs(project_id: str, name: str, description: str, kind: str, aspect: str,
                 width: int, height: int, duration: float | None, size: int, sha: str) -> dict[str, bytes]:
    ts = _now()
    ref = {"id": f"asset-{sha[:8]}", "relativePath": FINAL_ASSET, "kind": "video", "category": "final",
           "role": "final", "mimeType": "video/mp4", "name": "final.mp4", "width": width, "height": height,
           "durationSec": duration, "sizeBytes": size, "createdAt": ts}
    project_doc = {
        "schemaVersion": SCHEMA_VERSION, "id": project_id, "name": name, "description": description,
        "kind": kind, "linkedExternal": False, "aspectRatio": aspect, "activeCanvasId": CANVAS_ID,
        "canvases": [{"id": CANVAS_ID, "name": "Canvas 1", "file": CANVAS_FILE, "order": 0,
                      "nodeCount": 1, "updatedAt": ts}],
        "totalCostUsd": 0, "tags": [], "createdAt": ts, "updatedAt": ts,
    }
    canvas_doc = {
        "schemaVersion": SCHEMA_VERSION, "id": CANVAS_ID, "projectId": project_id, "name": "Canvas 1",
        "nodes": [{"id": "final-video", "type": "editor", "position": {"x": 0, "y": 0}, "data": {
            "label": name, "nodeType": "editor", "status": "completed", "outputAssets": [ref],
            "editorTimeline": {"aspectRatio": _timeline_aspect(aspect, width, height), "fps": 30,
                               "resolution": "1080p" if max(width, height) >= 1920 else "720p",
                               "clips": [], "subtitles": [], "burnSubtitles": False, "keepClipAudio": True,
                               "lastRenderedAssetPath": FINAL_ASSET}}}],
        "edges": [], "viewport": {"x": 0, "y": 0, "zoom": 1}, "createdAt": ts, "updatedAt": ts,
    }
    index_doc = {"schemaVersion": SCHEMA_VERSION,
                 FINAL_ASSET: {**ref, "projectId": project_id, "projectName": name, "sha256": sha,
                               "source": "local"}}
    return {"project.json": _json_bytes(project_doc), CANVAS_FILE: _json_bytes(canvas_doc),
            "assets-index.json": _json_bytes(index_doc)}


def _write_export_folder(out: Path, docs: dict[str, bytes], video: Path, overwrite: bool) -> None:
    staging = _staging_dir(out)
    try:
        for rel, data in docs.items():
            target = staging / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        for rel in (FINAL_ASSET, FINAL_ROOT):
            target = staging / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(video, target)
        _place_dir(staging, out, overwrite)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def _write_export_zip(out: Path, prefix: str, docs: dict[str, bytes], video: Path) -> None:
    fd, tmp = media.sibling_temp(out, ".tmp")
    try:
        with os.fdopen(fd, "wb") as handle, zipfile.ZipFile(handle, "w", zipfile.ZIP_DEFLATED) as archive:
            for rel in EXPORT_FILES:
                info = zipfile.ZipInfo(f"{prefix}/{rel}", date_time=(1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = (stat.S_IFREG | 0o644) << 16
                if rel in docs:
                    archive.writestr(info, docs[rel])
                    continue
                with open(video, "rb") as src, archive.open(info, "w", force_zip64=True) as dst:
                    while block := src.read(_CHUNK):
                        dst.write(block)
        size = tmp.stat().st_size
        if size > MAX_IMPORT_ARCHIVE_BYTES:
            raise OpenTVError(
                f"exported OpenTV archive is {size} bytes, exceeding OpenTV's "
                f"{MAX_IMPORT_ARCHIVE_BYTES}-byte import limit"
            )
        os.replace(tmp, out)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _remap_canvas(canvas: dict[str, Any], remap: dict[str, str]) -> None:
    """Rewrite every project-local asset path on ``canvas`` through ``remap`` (in place)."""
    for node in canvas.get("nodes") or []:
        data = node.get("data") if isinstance(node, dict) else None
        if not isinstance(data, dict):
            continue
        for group in _ref_groups(data):
            for i, ref in enumerate(group):
                if isinstance(ref, dict):
                    if not _foreign_ref(ref) and ref.get("relativePath") in remap:
                        ref["relativePath"] = remap[ref["relativePath"]]
                elif isinstance(ref, str) and ref in remap:
                    group[i] = remap[ref]
        slots = _stage_slots(data)
        timeline = data.get("editorTimeline")
        if isinstance(timeline, dict):
            slots.append((timeline, "lastRenderedAssetPath"))
            slots += [(clip, "assetPath") for clip in timeline.get("clips") or []
                      if isinstance(clip, dict) and not clip.get("sourceProjectId")]
        for holder, key in slots:
            value = holder.get(key)
            if isinstance(value, str) and value in remap:
                holder[key] = remap[value]


def _unused_path(taken: set[str]) -> str:
    if FINAL_ASSET not in taken:
        return FINAL_ASSET
    candidate, n = "assets/videos/final-export.mp4", 1
    while candidate in taken:
        n += 1
        candidate = f"assets/videos/final-export-{n}.mp4"
    return candidate


def _preserved_docs(report: dict[str, Any], selected: str, *, project_id: str, name: str, description: str,
                    kind: str, aspect: str, width: int, height: int, duration: float | None, size: int,
                    sha: str) -> tuple[dict[str, bytes], dict[str, str]]:
    """``({output doc path: bytes}, {output asset path: source path})`` keeping the source graph and assets."""
    ts = _now()
    files = report["_files"]
    copies = {rel: rel for rel in sorted(files) if rel.startswith("assets/")}
    selected_out = selected
    if not selected.startswith("assets/"):
        selected_out = _unused_path(set(files) | {a["path"] for a in report["assets"]})
    remap = {selected: selected_out} if selected_out != selected else {}
    copies[selected_out] = selected
    source_final = report["finalVideo"]
    changed = remap.get(source_final, source_final) != selected_out

    # canvases, in source order (listed first, then unlisted canvas files)
    canvas_out: list[tuple[str, dict[str, Any], dict[str, Any]]] = []
    for position, (entry, file, source_canvas) in enumerate(report["_canvas_docs"]):
        canvas = copy.deepcopy(source_canvas)
        canvas_id = str(entry.get("id") or canvas.get("id")
                        or PurePosixPath(file).name.removesuffix(".canvas.json") or f"canvas-{position + 1}")
        canvas.setdefault("id", canvas_id)
        canvas.setdefault("name", str(entry.get("name") or f"Canvas {position + 1}"))
        canvas["schemaVersion"] = SCHEMA_VERSION
        canvas["projectId"] = project_id
        for key in ("createdAt", "updatedAt"):
            if not isinstance(canvas.get(key), str):
                canvas[key] = ts
        if not isinstance(canvas.get("nodes"), list):
            canvas["nodes"] = []
        if remap:
            _remap_canvas(canvas, remap)
        ref = copy.deepcopy(entry)
        ref.update(id=canvas_id, name=str(entry.get("name") or canvas["name"]), file=file)
        if not isinstance(ref.get("updatedAt"), str):
            ref["updatedAt"] = canvas["updatedAt"]
        canvas_out.append((file, canvas, ref))
    if not canvas_out:
        canvas = {"schemaVersion": SCHEMA_VERSION, "id": CANVAS_ID, "projectId": project_id, "name": "Canvas 1",
                  "nodes": [], "edges": [], "viewport": {"x": 0, "y": 0, "zoom": 1}, "createdAt": ts, "updatedAt": ts}
        canvas_out.append((CANVAS_FILE, canvas, {"id": CANVAS_ID, "name": "Canvas 1", "file": CANVAS_FILE,
                                                  "updatedAt": ts}))
    canvas_ids = [ref["id"] for _, _, ref in canvas_out]
    source_doc = report["_project_doc"]
    active = source_doc.get("activeCanvasId") if source_doc.get("activeCanvasId") in canvas_ids else canvas_ids[0]

    # assets index
    index: dict[str, Any] = {"schemaVersion": SCHEMA_VERSION}
    for key, item in report["_raw_index"].items():
        if key in _RESERVED_INDEX_KEYS:
            continue
        item = copy.deepcopy(item) if isinstance(item, dict) else {}
        if item.get("relativePath") in remap:
            item["relativePath"] = remap[item["relativePath"]]
        item["projectId"], item["projectName"] = project_id, name
        index[remap.get(key, key)] = item
    final_fields = {"kind": "video", "category": "final", "role": "final"}
    if changed:
        for key, item in index.items():
            if key in _RESERVED_INDEX_KEYS or key == selected_out:
                continue
            if item.get("category") == "final":
                item["category"] = "video"
            if item.get("role") == "final":
                item["role"] = "clip"
    entry_item = index.get(selected_out)
    if entry_item is None:
        base = {k: copy.deepcopy(v) for k, v in report["_fields"].get(selected, {}).items()
                if k not in ("sourceProjectId", "url")}
        entry_item = {"id": f"asset-{sha[:8]}", "name": PurePosixPath(selected_out).name, "mimeType": "video/mp4",
                      "createdAt": ts, "source": "local", **base,
                      "relativePath": selected_out, "width": width, "height": height, "durationSec": duration,
                      "sizeBytes": size, "sha256": sha, "projectId": project_id, "projectName": name}
        index[selected_out] = entry_item
    entry_item.update(final_fields, relativePath=selected_out)

    # point the graph at the selected video when it is not already the project's final video
    if changed:
        ref = {"id": entry_item.get("id") or f"asset-{sha[:8]}", "relativePath": selected_out, **final_fields,
               "mimeType": "video/mp4", "name": entry_item.get("name") or PurePosixPath(selected_out).name,
               "width": width, "height": height, "durationSec": duration, "sizeBytes": size, "createdAt": ts}
        target: dict[str, Any] | None = None
        for _, canvas, canvas_ref in canvas_out:
            editors = [node for node in canvas["nodes"] if isinstance(node, dict)
                       and isinstance(node.get("data"), dict) and isinstance(node["data"].get("editorTimeline"), dict)]
            if canvas_ref["id"] == active:
                target = target or (editors[0] if editors else None)
                break
            # a rendered timeline on a canvas ordered before the active one would still win OpenTV's lookup
            target = target or next((node for node in editors
                                     if node["data"]["editorTimeline"].get("lastRenderedAssetPath") in copies), None)
        if target is not None:
            data = target["data"]
            data["editorTimeline"]["lastRenderedAssetPath"] = selected_out
            data["editorTimeline"]["aspectRatio"] = _timeline_aspect(aspect, width, height)
            outputs = data.get("outputAssets")
            if not isinstance(outputs, list):
                outputs = data["outputAssets"] = []
            if not any(_asset_ref_path(r) == selected_out for r in outputs):
                outputs.append(ref)
        else:
            canvas = next(c for _, c, r in canvas_out if r["id"] == active)
            ids = {node.get("id") for node in canvas["nodes"] if isinstance(node, dict)}
            node_id, suffix = "final-video", 1
            while node_id in ids:
                suffix += 1
                node_id = f"final-video-{suffix}"
            spots = [node["position"] for node in canvas["nodes"] if isinstance(node, dict)
                     and isinstance(node.get("position"), dict) and isinstance(node["position"].get("x"), (int, float))]
            right = max(spots, key=lambda p: p["x"]) if spots else None
            y = right.get("y") if right is not None and isinstance(right.get("y"), (int, float)) else 0
            canvas["nodes"].append({
                "id": node_id, "type": "editor",
                "position": {"x": right["x"] + 360 if right is not None else 0, "y": y},
                "data": {"label": name, "nodeType": "editor", "status": "completed", "outputAssets": [ref],
                         "editorTimeline": {"aspectRatio": _timeline_aspect(aspect, width, height), "fps": 30,
                                            "resolution": "1080p" if max(width, height) >= 1920 else "720p",
                                            "clips": [], "subtitles": [], "burnSubtitles": False,
                                            "keepClipAudio": True, "lastRenderedAssetPath": selected_out}}})

    # project
    doc = copy.deepcopy(source_doc)
    doc.pop("rootDir", None)
    doc.pop("videoOrders", None)
    canvas_refs = []
    for order, (_, canvas, ref) in enumerate(canvas_out):
        ref["order"], ref["nodeCount"] = order, len(canvas["nodes"])
        canvas_refs.append(ref)
    out_files = set(copies)

    def keep(path: Any) -> str | None:
        path = remap.get(path, path) if isinstance(path, str) else path
        return path if is_safe_rel_path(path) and path in out_files else None

    if "coverAssetPath" in doc:
        cover = keep(doc["coverAssetPath"])
        if cover is None:
            del doc["coverAssetPath"]
        else:
            doc["coverAssetPath"] = cover
    for entity in doc.get("entities") if isinstance(doc.get("entities"), list) else []:
        if isinstance(entity, dict) and "refAssetPath" in entity:
            ref_path = keep(entity["refAssetPath"])
            if ref_path is None:
                del entity["refAssetPath"]
            else:
                entity["refAssetPath"] = ref_path
    doc.update(schemaVersion=SCHEMA_VERSION, id=project_id, name=name, description=description, kind=kind,
               aspectRatio=aspect, linkedExternal=False, activeCanvasId=active, canvases=canvas_refs,
               createdAt=doc["createdAt"] if isinstance(doc.get("createdAt"), str) else ts, updatedAt=ts)

    docs = {"project.json": _json_bytes(doc), "assets-index.json": _json_bytes(index)}
    for file, canvas, _ in canvas_out:
        docs[file] = _json_bytes(canvas)
    return docs, {rel: src for rel, src in copies.items() if rel not in docs}


def _zip_info(name: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = (stat.S_IFREG | 0o644) << 16
    return info


def _write_preserved_folder(out: Path, docs: dict[str, bytes], copies: dict[str, str], project: _Project,
                            overwrite: bool) -> None:
    staging = _staging_dir(out)
    try:
        for rel in sorted(docs.keys() | copies.keys()):
            target = staging / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            if rel in docs:
                target.write_bytes(docs[rel])
                continue
            with project.open_binary(copies[rel]) as src, open(target, "xb") as dst:
                shutil.copyfileobj(src, dst, _CHUNK)
        _place_dir(staging, out, overwrite)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def _write_preserved_zip(out: Path, prefix: str, docs: dict[str, bytes], copies: dict[str, str],
                         project: _Project) -> None:
    fd, tmp = media.sibling_temp(out, ".tmp")
    try:
        with os.fdopen(fd, "wb") as handle, zipfile.ZipFile(handle, "w", zipfile.ZIP_DEFLATED) as archive:
            for rel in sorted(docs.keys() | copies.keys()):
                info = _zip_info(f"{prefix}/{rel}")
                if rel in docs:
                    archive.writestr(info, docs[rel])
                    continue
                with project.open_binary(copies[rel]) as src, archive.open(info, "w", force_zip64=True) as dst:
                    shutil.copyfileobj(src, dst, _CHUNK)
        size = tmp.stat().st_size
        if size > MAX_IMPORT_ARCHIVE_BYTES:
            raise OpenTVError(
                f"exported OpenTV archive is {size} bytes, exceeding OpenTV's "
                f"{MAX_IMPORT_ARCHIVE_BYTES}-byte import limit"
            )
        os.replace(tmp, out)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def export_project(input_path: Path | str, out: Path | str, *, name: str | None = None,
                   description: str | None = None, project_id: str | None = None, kind: str | None = None,
                   aspect_ratio: str | None = None, asset: str | None = None, overwrite: bool = False,
                   ffprobe: str = "ffprobe", runner: media.Runner = media.run_argv) -> dict[str, Any]:
    """Package an MP4 as a new importable OpenTV project, or re-export an OpenTV project with its graph and assets.

    Project inputs keep every canvas, node, edge and ``assets/`` file; the selected video (``asset`` or the
    project's final video) becomes the exported project's final video.
    """
    input_path, out = Path(input_path), Path(out)
    if not input_path.exists():
        raise OpenTVError(f"input not found: {input_path}")
    if kind is not None and kind not in PROJECT_KINDS:
        raise OpenTVError(f"invalid --kind {kind!r}: expected one of {', '.join(PROJECT_KINDS)}")
    if aspect_ratio is not None and aspect_ratio not in ASPECT_RATIOS:
        raise OpenTVError(f"invalid --aspect-ratio {aspect_ratio!r}: expected one of {', '.join(ASPECT_RATIOS)}")
    explicit_id = None
    if project_id is not None:
        explicit_id = _sanitize_id(project_id)
        if explicit_id is None:
            raise OpenTVError(f"invalid --project-id {project_id!r}: use letters, digits, '-' or '_'")
    fmt = "zip" if out.suffix.lower() == ".zip" else "folder"
    if out.exists() or out.is_symlink():
        if not overwrite:
            raise OpenTVError(f"refusing to overwrite existing {out}; pass --overwrite")
        if fmt == "zip" and out.is_dir():
            raise OpenTVError(f"cannot replace directory {out} with a .zip archive")

    is_project = input_path.is_dir() or input_path.suffix.lower() == ".zip"
    if not is_project and asset is not None:
        raise OpenTVError("--asset applies only to OpenTV project inputs (folder or .zip)")
    with contextlib.ExitStack() as stack:
        source: dict[str, Any] = {}
        project: _Project | None = None
        if is_project:
            project = stack.enter_context(_Project(input_path))
            report = _analyze(project)
            rel = _resolve(report, asset)
            tmp = Path()
            if project.archive is not None:
                out.parent.mkdir(parents=True, exist_ok=True)
                tmp = Path(stack.enter_context(
                    tempfile.TemporaryDirectory(dir=out.parent, prefix=".opentv-")))
            video = project.materialize(rel, tmp)
            source = report["project"]
            label = rel
        else:
            video, label = input_path, input_path.name
        if video.suffix.lower() != ".mp4":
            raise OpenTVError(f"final video must be an .mp4 file: {label}")
        info = media.probe(video, ffprobe, runner)
        stream = media.video_stream(info)
        if stream is None:
            raise OpenTVError(f"input has no video stream: {label}")
        width, height = media.display_dims(stream)
        duration = media.media_duration(info)
        size = video.stat().st_size
        sha = media.sha256_file(video)

        stem = input_path.resolve().name if input_path.is_dir() else input_path.stem
        if input_path.suffix.lower() == ".zip" and stem.lower().endswith(".opentv"):
            stem = stem[: -len(".opentv")]
        final_name = name or source.get("name") or stem
        final_id = explicit_id or next(
            (v for v in (_sanitize_id(name), _sanitize_id(source.get("id")), _sanitize_id(stem)) if v),
            DEFAULT_PROJECT_ID)
        final_description = description if description is not None else (source.get("description") or "")
        source_kind = source.get("kind") if source.get("kind") in PROJECT_KINDS else None
        final_kind = kind or source_kind or "video"
        derived = _aspect_from_dims(width, height)
        source_aspect = source.get("aspectRatio")
        if source_aspect not in ASPECT_RATIOS or (
                source_aspect != "auto" and _orientation(source_aspect) != _orientation(derived)):
            source_aspect = None  # the selected video's own shape wins over a mismatched project ratio
        aspect = aspect_ratio or source_aspect or derived

        if project is not None:
            docs, copies = _preserved_docs(report, rel, project_id=final_id, name=final_name,
                                           description=final_description, kind=final_kind, aspect=aspect,
                                           width=width, height=height, duration=duration, size=size, sha=sha)
            if fmt == "zip":
                _write_preserved_zip(out, final_id, docs, copies, project)
            else:
                _write_preserved_folder(out, docs, copies, project, overwrite)
            files = sorted(docs.keys() | copies.keys())
        else:
            docs = _export_docs(final_id, final_name, final_description, final_kind, aspect,
                                width, height, duration, size, sha)
            if fmt == "zip":
                _write_export_zip(out, final_id, docs, video)
            else:
                _write_export_folder(out, docs, video, overwrite)
            files = sorted(EXPORT_FILES)
    result = {"kind": "opentv-export", "schema_version": SCHEMA_VERSION, "ok": True, "out": str(out),
              "format": fmt,
              "project": {"id": final_id, "name": final_name, "kind": final_kind, "aspectRatio": aspect,
                          "schemaVersion": SCHEMA_VERSION},
              "files": files,
              "video": {"sha256": sha, "width": width, "height": height, "duration": duration, "sizeBytes": size}}
    if project is not None:
        result["preserved"] = True
    return result
