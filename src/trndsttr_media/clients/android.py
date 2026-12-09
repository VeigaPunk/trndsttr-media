"""ADB share-intent handoff (optionally alongside Andypip's ``status``).

The flow pushes the file into ``/sdcard/Download/trndsttr-media/``, asks the
MediaStore scanner to index it, resolves the ``content://media/...`` URI from the
MediaStore provider, and starts an ``ACTION_SEND`` intent with that content URI.
No ``file://`` URI is ever sent to an app (apps targeting API 24+ are not
expected to read them). Starting the intent is a handoff: the user still picks or
confirms the app, signs in, edits details and publishes.

``adb shell`` joins its arguments into one remote ``sh`` command line, so every
remote argument is ``shlex``-quoted and the remote file name is restricted to
``[A-Za-z0-9._-]``.
"""

from __future__ import annotations

import mimetypes
import re
import shlex
import shutil
import subprocess
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from .common import MediaFile, UploadError, bounded_text

REMOTE_DIR = "/sdcard/Download/trndsttr-media"
REMOTE_STORAGE_DIR = "/storage/emulated/0/Download/trndsttr-media"
MEDIA_URI = "content://media/external/video/media"
SEND = "android.intent.action.SEND"
EXTRA_STREAM = "android.intent.extra.STREAM"
YOUTUBE_PACKAGE = "com.google.android.youtube"

Runner = Callable[[Sequence[str], float], subprocess.CompletedProcess]
Sleep = Callable[[float], None]


def default_runner(argv: Sequence[str], timeout: float) -> subprocess.CompletedProcess:
    return subprocess.run(list(argv), capture_output=True, text=True, timeout=timeout, check=False)


def remote_name(media: MediaFile) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", media.name).lstrip(".")
    return cleaned or "video"


def video_mime(media: MediaFile) -> str:
    mime, _ = mimetypes.guess_type(media.name)
    if not mime or not mime.startswith("video/"):
        raise UploadError("invalid_arguments", "--file must have a video file extension (video/* MIME)")
    return mime


@dataclass
class Adb:
    binary: str = "adb"
    device: str | None = None
    runner: Runner = default_runner
    sleep: Sleep = time.sleep
    commands: list[list[str]] = field(default_factory=list)

    def resolve(self) -> str:
        if not shutil.which(self.binary):
            raise UploadError("unavailable", f"adb executable not found: {self.binary}")
        return self.binary

    def _run(self, argv: list[str], timeout: float = 60) -> subprocess.CompletedProcess:
        self.commands.append(argv)
        try:
            return self.runner(argv, timeout)
        except subprocess.TimeoutExpired:
            raise UploadError("transport_error", f"adb timed out: {argv[1:4]}") from None
        except OSError as exc:
            raise UploadError("unavailable", f"adb could not start: {exc.strerror}") from None

    def devices(self) -> list[dict[str, str]]:
        proc = self._run([self.binary, "devices"])
        if proc.returncode != 0:
            raise UploadError("transport_error", "adb devices failed",
                              stderr=bounded_text(proc.stderr.strip(), 300))
        rows = []
        for line in proc.stdout.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 2:
                rows.append({"serial": parts[0], "state": parts[1]})
        return rows

    def select_device(self) -> str:
        rows = self.devices()
        ready = [r["serial"] for r in rows if r["state"] == "device"]
        if self.device:
            if self.device not in ready:
                raise UploadError("operator_required", "requested --device is not attached in 'device' state",
                                  device=self.device, devices=rows)
            return self.device
        if len(ready) == 1:
            self.device = ready[0]
            return self.device
        raise UploadError("operator_required",
                          "no ready device" if not ready else "several devices are ready; pass --device",
                          devices=rows)

    def shell(self, *args: str, timeout: float = 60) -> subprocess.CompletedProcess:
        return self._run([self.binary, "-s", self.device or "", "shell", shlex.join(args)], timeout)

    def sdk(self) -> str:
        return self.shell("getprop", "ro.build.version.sdk").stdout.strip()

    def package_path(self, package: str) -> str | None:
        proc = self.shell("pm", "path", package)
        line = proc.stdout.strip()
        return line.removeprefix("package:") if proc.returncode == 0 and line.startswith("package:") else None

    def send_targets(self, mime: str) -> list[str]:
        proc = self.shell("cmd", "package", "query-activities", "--brief", "-a", SEND, "-t", mime)
        if proc.returncode != 0:
            raise UploadError("transport_error", "query-activities failed",
                              stderr=bounded_text(proc.stderr.strip(), 300))
        return [line.strip() for line in proc.stdout.splitlines()
                if re.fullmatch(r"[A-Za-z0-9_.]+/[A-Za-z0-9_.$]+", line.strip())]

    def push(self, media: MediaFile, name: str) -> str:
        remote = f"{REMOTE_DIR}/{name}"
        mk = self.shell("mkdir", "-p", REMOTE_DIR)
        if mk.returncode != 0:
            raise UploadError("transport_error", "could not create the device download folder")
        proc = self._run([self.binary, "-s", self.device or "", "push", str(media.path), remote],
                         timeout=3600)
        if proc.returncode != 0:
            raise UploadError("transport_error", "adb push failed",
                              stderr=bounded_text(proc.stderr.strip(), 300))
        size = self.shell("stat", "-c", "%s", remote).stdout.strip()
        if size != str(media.size):
            raise UploadError("transfer_incomplete", "pushed file size differs on device",
                              device_bytes=size, bytes=media.size)
        return remote

    def content_uri(self, name: str) -> str | None:
        """Index the pushed file and resolve its MediaStore content URI (one bounded re-query)."""
        self.shell("am", "broadcast", "-a", "android.intent.action.MEDIA_SCANNER_SCAN_FILE",
                   "-d", f"file://{REMOTE_DIR}/{name}")
        where = f"_data='{REMOTE_STORAGE_DIR}/{name}'"
        for attempt in range(2):
            proc = self.shell("content", "query", "--uri", MEDIA_URI, "--projection", "_id", "--where", where)
            match = re.search(r"_id=(\d+)", proc.stdout)
            if match:
                return f"{MEDIA_URI}/{match.group(1)}"
            if attempt == 0:
                self.sleep(2.0)
        return None

    def start_send(self, uri: str, mime: str, package: str | None) -> dict[str, Any]:
        args = ["am", "start", "-W", "-a", SEND, "-t", mime, "--eu", EXTRA_STREAM, uri,
                "--grant-read-uri-permission"]
        if package:
            args += ["-p", package]
        proc = self.shell(*args)
        out = proc.stdout.strip()
        started = proc.returncode == 0 and "Error" not in out and "Status: ok" in out
        return {"exit_status": proc.returncode, "am_output": bounded_text(out, 600), "started": started}


def andypip_status(binary: str | None, runner: Runner = default_runner) -> dict[str, Any]:
    found = shutil.which(binary) if binary else shutil.which("andypip")
    if not found:
        return {"available": False}
    try:
        proc = runner([found, "status"], 30)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": True, "error": type(exc).__name__}
    return {"available": True, "exit_status": proc.returncode,
            "output": bounded_text(proc.stdout.strip(), 600)}
