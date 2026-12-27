"""Where a token comes from: the environment, else the operator's token helper.

Access tokens are short-lived (an hour on YouTube, two on X, a day on TikTok) and this package
neither signs in nor renews one. ``TRNDSTTR_MEDIA_TOKEN_HELPER`` names a command of the operator's
that does, in the manner of a git credential helper: it is run as ``HELPER NAME`` and prints the
value of the variable ``NAME`` on standard output. It is asked only for a token or target variable
that the environment lacks, once per run, and its answer is never printed, logged or saved.

A helper that fails, times out or prints nothing leaves the variable unset, so the caller reports
the same ``operator_required`` or ``unavailable`` as without a helper. Its reason is kept for
``media channels``.
"""

from __future__ import annotations

import os
import shlex
import subprocess
from collections.abc import Callable, Iterable
from typing import Any

HELPER_ENV = "TRNDSTTR_MEDIA_TOKEN_HELPER"
TIMEOUT_SECONDS = 60
Runner = Callable[..., Any]


class Environment(dict[str, str]):
    """The process environment, with the token helper behind the variables in ``names``."""

    def __init__(self, base: dict[str, str], names: Iterable[str], run: Runner = subprocess.run) -> None:
        super().__init__(base)
        self._names = frozenset(names)
        self._run = run
        self._command = shlex.split(base.get(HELPER_ENV, ""))
        self.from_helper: set[str] = set()
        self.refused: dict[str, str] = {}

    def get(self, key: str, default: Any = None) -> Any:  # type: ignore[override]
        value = super().get(key)
        if value:
            return value
        if self._command and key in self._names and key not in self.refused:
            value = self._ask(key)
            if value:
                self[key] = value
                self.from_helper.add(key)
                return value
        return default

    def _ask(self, name: str) -> str | None:
        try:
            done = self._run([*self._command, name], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             timeout=TIMEOUT_SECONDS, check=False)
        except (OSError, subprocess.SubprocessError) as exc:
            self.refused[name] = f"the token helper did not run ({type(exc).__name__})"
            return None
        value = done.stdout.strip()
        if done.returncode != 0 or not value or "\n" in value:
            said = (done.stderr or "").strip().splitlines()
            reason = said[-1][:200] if said else "it printed no single value"
            self.refused[name] = f"the token helper exited {done.returncode}: {reason}"
            return None
        return value


def environment(names: Iterable[str], base: dict[str, str] | None = None, run: Runner = subprocess.run) -> Environment:
    return Environment(dict(os.environ if base is None else base), names, run)
