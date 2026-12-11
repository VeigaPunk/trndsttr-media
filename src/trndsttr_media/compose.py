"""Compose platform cover images from a background and a local HTML template.

Headless Chromium renders the template at the platform's exact cover size; the
result is normalised with FFmpeg and committed with a provenance manifest that
records the background, the template and the Chromium build used.
"""

from __future__ import annotations

import base64
import html
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
from contextlib import ExitStack
from pathlib import Path

from . import media
from .generate import (
    CODEC,
    SUFFIX,
    _absent,
    _format_name,
    _image_info,
    _normalize,
    _now,
    _temp,
    _text,
)

TEMPLATE_DIR = Path(__file__).parent / "templates" / "covers"
DEFAULT_TEMPLATE = "title-band"
CHROMIUM_CANDIDATES = ("chromium", "google-chrome-stable", "chromium-browser")
CSP = (
    "default-src 'none'; img-src data:; style-src 'unsafe-inline'; font-src 'none'; "
    "script-src 'none'; connect-src 'none'; base-uri 'none'; form-action 'none'"
)

_MIME = {"png": "png", "mjpeg": "jpeg", "webp": "webp"}
_WIDE = ("W", "F")
_CLOSING = "、。，．・：；？！）」』】〕〉》”’ー…"
_OPENING = "（「『【〔〈《“‘"
_NAME = re.compile(r"[a-z0-9-]+")
_PLACEHOLDER = re.compile(r"\{\{[^{}]*\}\}")
_META_TAG = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
_META_ATTR = re.compile(r"""([A-Za-z_:][-A-Za-z0-9_:.]*)\s*=\s*(?:"([^"]*)"|'([^']*)')""")
_NUMERIC_PARAMS = ("title_width", "title_size", "min_title_size", "subtitle_size")


class ChromiumNotFound(media.MediaError):
    """Raised when no Chromium executable can be found."""

    def __init__(self, message: str = "chromium not found; install chromium or pass --chromium"):
        super().__init__(message, exit_code=1)


def available_templates() -> list[str]:
    """Names of the bundled cover templates, sorted."""
    if not TEMPLATE_DIR.is_dir():
        return []
    return sorted(path.stem for path in TEMPLATE_DIR.glob("*.html") if path.is_file())


def _read_template(spec: str) -> tuple[Path, str]:
    if spec and _NAME.fullmatch(spec):
        path = TEMPLATE_DIR / f"{spec}.html"
        if not path.is_file():
            names = ", ".join(available_templates()) or "none"
            raise media.MediaError(f"unknown cover template {spec!r}; available: {names}")
    else:
        path = Path(spec).expanduser()
        if not path.is_file() or path.suffix.lower() != ".html":
            raise media.MediaError(f"cover template is not an .html file: {path}")
    try:
        return path, path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise media.MediaError(f"cannot read cover template {path.name}: {exc}") from None


def _template_params(template: str) -> dict:
    for tag in _META_TAG.findall(template):
        attrs = {}
        for match in _META_ATTR.finditer(tag):
            name = match.group(1).lower()
            attrs[name] = match.group(2) if match.group(2) is not None else match.group(3)
        if attrs.get("name", "").lower() != "media-compose":
            continue
        content = attrs.get("content")
        if content is None:
            raise media.MediaError("cover template media-compose meta has no content")
        try:
            raw = json.loads(content)
        except json.JSONDecodeError as exc:
            raise media.MediaError(f"cover template media-compose meta is not valid JSON: {exc}") from None
        if not isinstance(raw, dict):
            raise media.MediaError("cover template media-compose meta must be a JSON object")
        params = dict(raw)
        for key in _NUMERIC_PARAMS:
            value = params.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) \
                    or not math.isfinite(value) or value <= 0:
                raise media.MediaError(f"cover template meta {key} must be a positive number")
            params[key] = float(value)
        max_lines = params.get("max_lines")
        if isinstance(max_lines, bool) or not isinstance(max_lines, int) or max_lines < 1:
            raise media.MediaError("cover template meta max_lines must be a positive integer")
        return params
    raise media.MediaError('cover template has no <meta name="media-compose"> layout parameters')


def load_template(spec: str) -> tuple[str, str, dict]:
    """Resolve a bundled template name or an .html path and read its layout meta."""
    path, template = _read_template(spec)
    return path.stem, template, _template_params(template)


def text_units(text: str) -> float:
    """Estimated rendered width of ``text`` in em for bold sans text."""
    total = 0.0
    for char in text:
        if unicodedata.east_asian_width(char) in _WIDE:
            total += 1.0
        elif char == " ":
            total += 0.3
        else:
            total += 0.6
    return total


def _tokens(text: str) -> list[tuple[str, bool]]:
    tokens: list[tuple[str, bool]] = []
    word = ""
    word_space = False
    pending_space = False
    for char in text:
        if char.isspace():
            if word:
                tokens.append((word, word_space))
                word = ""
            pending_space = True
        elif char in _CLOSING or char in _OPENING or unicodedata.east_asian_width(char) in _WIDE:
            if word:
                tokens.append((word, word_space))
                word = ""
            tokens.append((char, pending_space and bool(tokens)))
            pending_space = False
        else:
            if not word:
                word_space = pending_space and bool(tokens)
                pending_space = False
            word += char
    if word:
        tokens.append((word, word_space))
    return tokens


def _chunks(tokens: list[tuple[str, bool]], capacity: float) -> list[tuple[str, bool]]:
    chunks: list[tuple[str, bool]] = []
    for text, space in tokens:
        if len(text) == 1 or text_units(text) <= capacity:
            chunks.append((text, space))
            continue
        chunk = ""
        first = True
        for char in text:
            if chunk and text_units(chunk + char) > capacity:
                chunks.append((chunk, space if first else False))
                first = False
                chunk = char
            else:
                chunk += char
        if chunk:
            chunks.append((chunk, space if first else False))
    return chunks


def _join(tokens: list[tuple[str, bool]]) -> str:
    parts: list[str] = []
    for index, (text, space) in enumerate(tokens):
        if index and space:
            parts.append(" ")
        parts.append(text)
    return "".join(parts)


def _fill(tokens: list[tuple[str, bool]], capacity: float) -> list[list[tuple[str, bool]]]:
    lines: list[list[tuple[str, bool]]] = []
    current: list[tuple[str, bool]] = []
    for token in tokens:
        if current and text_units(_join(current + [token])) > capacity:
            closer = token[0] in _CLOSING
            if closer and len(current) == 1 and current[0][0] not in _CLOSING:
                current.append(token)
                continue
            carry = [current.pop()] if closer else []
            while current and current[-1][0] in _OPENING:
                carry.insert(0, current.pop())
            if current:
                lines.append(current)
            current = carry + [token]
        else:
            current.append(token)
    if current:
        lines.append(current)
    return lines


def wrap_title(text: str, capacity_em: float) -> list[str]:
    """Greedily wrap ``text`` to ``capacity_em`` with CJK kinsoku and word splitting."""
    tokens = _tokens(" ".join(text.split()))
    if not tokens:
        return []
    return [_join(line) for line in _fill(_chunks(tokens, capacity_em), capacity_em)]


def fit_title(text: str, width: int, height: int, params: dict) -> tuple[list[str], int]:
    """Wrap the title at the largest template font that stays within ``max_lines``."""
    unit = min(width, height)
    size = max(1, round(float(params["title_size"]) * unit))
    floor = float(params["min_title_size"]) * unit
    capacity = float(params["title_width"]) * width
    max_lines = int(params["max_lines"])
    while True:
        lines = wrap_title(text, capacity / size)
        if len(lines) <= max_lines:
            return lines, size
        smaller = round(size * 0.92)
        if smaller >= size:
            smaller = size - 1
        if smaller < floor or smaller < 1:
            raise media.MediaError(
                f"title too long for template: {len(lines)} lines at {size}px, "
                f"minimum {floor:g}px and {max_lines} lines"
            )
        size = smaller


def render_html(template: str, *, title: str, subtitle: str | None, background_uri: str,
                width: int, height: int, params: dict) -> str:
    """Substitute the template placeholders for one cover page."""
    lines, title_px = fit_title(title, width, height, params)
    subtitle_px = max(1, round(float(params["subtitle_size"]) * min(width, height)))
    values = {
        "{{WIDTH}}": str(int(width)),
        "{{HEIGHT}}": str(int(height)),
        "{{BACKGROUND}}": html.escape(background_uri, quote=True),
        "{{TITLE_PX}}": str(title_px),
        "{{SUBTITLE_PX}}": str(subtitle_px),
        "{{TITLE_LINES}}": "".join(
            f'<span class="line">{html.escape(line, quote=True)}</span>' for line in lines),
        "{{SUBTITLE}}": html.escape(subtitle, quote=True) if subtitle else "",
        "{{SUBTITLE_DISPLAY}}": "block" if subtitle else "none",
        "{{CSP}}": CSP,
    }
    unknown = sorted(set(_PLACEHOLDER.findall(template)) - set(values))
    if unknown:
        raise media.MediaError(f"cover template has unresolved placeholders: {', '.join(unknown)}")
    return _PLACEHOLDER.sub(lambda match: values[match.group(0)], template)


def find_chromium(explicit: str | None = None) -> str:
    """Locate a Chromium executable from an explicit hint or the usual PATH names."""
    if explicit:
        found = shutil.which(explicit)
        if found:
            return found
        path = Path(explicit).expanduser()
        if path.is_file() and os.access(path, os.X_OK):
            return str(path)
        raise ChromiumNotFound(f"chromium executable not found: {explicit}")
    for name in CHROMIUM_CANDIDATES:
        found = shutil.which(name)
        if found:
            return found
    raise ChromiumNotFound("chromium not found on PATH; install chromium or pass --chromium")


def chromium_version(binary: str) -> str:
    """Report the version banner of ``binary``, or ``unknown`` when it cannot be read."""
    try:
        result = media.run_argv([binary, "--version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    if result.returncode != 0:
        return "unknown"
    return (result.stdout or "").strip() or (result.stderr or "").strip() or "unknown"


def _last_line(text: str | None) -> str:
    lines = [line.strip() for line in (text or "").splitlines() if line.strip()]
    return lines[-1] if lines else ""


def compose_cover(platform: dict, background: Path, title: str, out: Path, *,
                  subtitle=None, template=DEFAULT_TEMPLATE, chromium=None) -> dict:
    """Write a composed cover and its provenance manifest for ``platform``."""
    target = ((platform or {}).get("generation") or {}).get("targets", {}).get("cover")
    if target is None:
        raise media.MediaError("platform has no generation target for role 'cover'")
    width, height = int(target["width"]), int(target["height"])
    out = Path(out)
    fmt = SUFFIX.get(out.suffix.lower())
    if fmt is None:
        raise media.MediaError(f"image output must end in .png, .jpg or .jpeg: {out.name}")
    formats = target.get("formats")
    if formats and fmt not in {_format_name(value) for value in formats}:
        raise media.MediaError(f"{out.suffix} is not accepted by the cover target")
    sidecar = out.with_name(out.name + ".generation.json")
    _absent(out, "output")
    _absent(sidecar, "generation manifest")
    title = _text(title, "title")
    if subtitle is not None and not isinstance(subtitle, str):
        raise media.MediaError("subtitle must be a string")
    subtitle = subtitle if subtitle and subtitle.strip() else None
    key = os.environ.get("AMR_API_KEY", "").strip()
    if key and any(key in value for value in (title, subtitle or "", str(out))):
        raise media.MediaError("generation inputs must not contain AMR_API_KEY")
    background = Path(background)
    if not background.is_file():
        raise media.MediaError(f"background not found: {background}")
    _, _, bg_codec = _image_info(background)
    bg_sha = media.sha256_file(background)
    bg_meta = background.with_name(background.name + ".generation.json")
    synthetic = False
    bg_provider = bg_model = None
    if bg_meta.is_file():
        try:
            data = json.loads(bg_meta.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise media.MediaError(f"background manifest is not valid JSON: {exc}") from None
        output = media._manifest_output(data)
        if output.get("sha256") != bg_sha:
            raise media.MediaError(f"background manifest sha256 does not match {background.name}")
        synthetic = data["synthetic"]
        bg_provider = data.get("provider")
        bg_model = data.get("model")
    spec = template if isinstance(template, str) else str(template)
    template_path, template_text = _read_template(spec)
    params = _template_params(template_text)
    name = template_path.stem
    background_uri = f"data:image/{_MIME[bg_codec]};base64,{base64.b64encode(background.read_bytes()).decode('ascii')}"
    binary = find_chromium(chromium)
    version = chromium_version(binary)
    started = _now()
    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(dir=out.parent, prefix=f".{out.name}.compose-"))
    with ExitStack() as stack:
        stack.callback(shutil.rmtree, work, ignore_errors=True)
        page = work / "page.html"
        page.write_text(
            render_html(template_text, title=title, subtitle=subtitle, background_uri=background_uri,
                        width=width, height=height, params=params),
            encoding="utf-8",
        )
        raw_png = work / "screenshot.png"
        argv = [
            binary, "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--force-device-scale-factor=1", f"--window-size={width},{height}",
            f"--user-data-dir={work / 'profile'}", "--no-first-run", "--no-default-browser-check",
            "--disable-extensions", "--disable-background-networking", "--disable-sync",
            "--disable-component-update", "--disable-default-apps", "--mute-audio",
            "--host-resolver-rules=MAP * ~NOTFOUND", "--proxy-server=127.0.0.1:9",
            "--proxy-bypass-list=<-loopback>", "--virtual-time-budget=5000",
            f"--screenshot={raw_png}", page.as_uri(),
        ]
        try:
            result = media.run_argv(argv, capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            raise media.MediaError("chromium screenshot timed out", exit_code=1) from None
        if result.returncode != 0:
            detail = _last_line(result.stderr) or _last_line(result.stdout) or f"exit {result.returncode}"
            raise media.MediaError(f"chromium screenshot failed: {detail}", exit_code=1)
        if not raw_png.is_file() or raw_png.stat().st_size == 0:
            raise media.MediaError("chromium wrote no screenshot", exit_code=1)
        raw_width, raw_height, _ = _image_info(raw_png)
        if (raw_width, raw_height) != (width, height):
            raise media.MediaError(
                f"chromium screenshot is {raw_width}x{raw_height}, expected {width}x{height} (DPR drift)",
                exit_code=1,
            )
        stage = _temp(out, out.suffix)
        stack.callback(stage.unlink, missing_ok=True)
        postprocess = _normalize(raw_png, stage, fmt, None)
        staged_width, staged_height, staged_codec = _image_info(stage)
        size = stage.stat().st_size
        if (staged_width, staged_height) != (width, height):
            raise media.MediaError(
                f"image is {staged_width}x{staged_height}, expected {width}x{height}", exit_code=1)
        if staged_codec != CODEC[fmt]:
            raise media.MediaError(
                f"image codec {staged_codec or 'unknown'} does not match {out.suffix}", exit_code=1)
        max_bytes = target.get("max_bytes")
        if max_bytes is not None and size > max_bytes:
            raise media.MediaError(f"image is {size} bytes, over {max_bytes}", exit_code=1)
        manifest = {
            "schema_version": 1, "kind": "image", "role": "cover",
            "platform": platform.get("id"),
            "provider": "local-compose", "model": name,
            "request": {
                "prompt": None, "negative_prompt": None,
                "width": width, "height": height, "duration_seconds": None, "seed": None,
                "title": title, "subtitle": subtitle,
                "references": [
                    {"name": background.name, "sha256": bg_sha, "role": "background",
                     "synthetic": synthetic, "provider": bg_provider, "model": bg_model},
                    {"name": template_path.name, "sha256": media.sha256_file(template_path),
                     "role": "template"},
                ],
            },
            "provider_task_id": None,
            "output": {
                "name": out.name, "sha256": media.sha256_file(stage), "bytes": size,
                "width": width, "height": height, "duration_seconds": None,
                "postprocess": [
                    f"chromium screenshot {width}x{height} dpr1 template={name} ({version})",
                    f"background sha256:{bg_sha}",
                    postprocess,
                ],
            },
            "synthetic": synthetic,
            "started_at": started, "finished_at": _now(),
            "evidence": "empirically_tested",
        }
        check = media.generated_cover(platform, [manifest])
        if not check or not check["ok"]:
            failures = [c for c in (check or {}).get("checks", []) if not c["ok"]]
            detail = "; ".join(f"{c['name']}: {c['detail']}" for c in failures) or "no cover target"
            raise media.MediaError(f"cover failed platform checks: {detail}", exit_code=1)
        try:
            os.link(stage, out)
        except FileExistsError:
            raise media.MediaError(f"refusing to overwrite existing output: {out.name}") from None
        try:
            _absent(sidecar, "generation manifest")
            media.write_json_atomic(sidecar, manifest)
        except BaseException:
            out.unlink(missing_ok=True)
            raise
        return manifest
