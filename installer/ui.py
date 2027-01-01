"""Terminal helpers for the harness installer."""

from __future__ import annotations

import sys

# ── tiny terminal helpers ────────────────────────────────────────────────────

_TTY = sys.stdout.isatty()


def _c(code: str, s: str) -> str:
    return f"\033[{code}m{s}\033[0m" if _TTY else s


def bold(s: str) -> str:
    return _c("1", s)


def dim(s: str) -> str:
    return _c("2", s)


def green(s: str) -> str:
    return _c("32", s)


def yellow(s: str) -> str:
    return _c("33", s)


def red(s: str) -> str:
    return _c("31", s)


def cyan(s: str) -> str:
    return _c("36", s)


def rule(title: str = "") -> None:
    line = "─" * 68
    print(f"\n{dim(line)}")
    if title:
        print(bold(title))
        print(dim(line))
