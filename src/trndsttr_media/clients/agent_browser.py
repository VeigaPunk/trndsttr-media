"""agent-browser CLI driver (argv only, ``--json`` output, one owned session per platform).

Observed with agent-browser 0.38.2 (2026-12-09): ``--json`` prints
``{"success": bool, "data": {...}, "error": str|null}`` for ``read``, ``open``,
``get count``, ``snapshot`` and ``close``. No profile, ``--auto-connect``,
``--cdp``, ``--state`` or ``--restore`` flag is ever passed, so no existing
browser cookies or saved credentials are read.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

from .common import UploadError, bounded_text

Runner = Callable[[Sequence[str], float], subprocess.CompletedProcess]


def default_runner(argv: Sequence[str], timeout: float) -> subprocess.CompletedProcess:
    return subprocess.run(list(argv), capture_output=True, text=True, timeout=timeout, check=False)


@dataclass
class AgentBrowser:
    session: str
    binary: str = "agent-browser"
    headed: bool = False
    executable_path: str | None = None
    runner: Runner = default_runner
    timeout: float = 90.0
    commands: list[list[str]] = field(default_factory=list)

    def resolve(self) -> str:
        found = shutil.which(self.binary)
        if not found:
            raise UploadError("unavailable", f"agent-browser executable not found: {self.binary}",
                              hint="install agent-browser or pass --agent-browser PATH")
        return found

    def _argv(self, *args: str) -> list[str]:
        argv = [self.binary, "--session", self.session, "--json"]
        if self.headed:
            argv.append("--headed")
        if self.executable_path:
            argv += ["--executable-path", self.executable_path]
        return argv + list(args)

    def run(self, *args: str) -> dict[str, Any]:
        argv = self._argv(*args)
        self.commands.append(argv)
        try:
            proc = self.runner(argv, self.timeout)
        except subprocess.TimeoutExpired:
            raise UploadError("transport_error", f"agent-browser {args[0]} timed out") from None
        except OSError as exc:
            raise UploadError("unavailable", f"agent-browser could not start: {exc.strerror}") from None
        try:
            reply = json.loads(proc.stdout)
        except ValueError:
            raise UploadError("transport_error", f"agent-browser {args[0]} printed non-JSON",
                              exit_status=proc.returncode,
                              stderr=bounded_text(proc.stderr.strip(), 300)) from None
        if not isinstance(reply, dict) or not reply.get("success") or proc.returncode != 0:
            error = reply.get("error") if isinstance(reply, dict) else None
            raise UploadError("transport_error", f"agent-browser {args[0]} failed: {bounded_text(error, 300)}",
                              exit_status=proc.returncode)
        data = reply.get("data")
        return data if isinstance(data, dict) else {}

    def version(self) -> str:
        argv = [self.binary, "--version"]
        self.commands.append(argv)
        proc = self.runner(argv, 30)
        return proc.stdout.strip()
