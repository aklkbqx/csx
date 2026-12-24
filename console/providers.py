"""Locate private, versioned installations without using shell aliases or PATH."""

import platform
from pathlib import Path

BUNDLED = Path(__file__).resolve().parent.parent / "providers"
ROOT = BUNDLED if BUNDLED.is_dir() else Path.home() / ".local/share/csx/providers"
ARCH = {"arm64": "arm64", "x86_64": "x64"}.get(platform.machine(), "unsupported")


def executable(version):
    package = f"codex-auth-darwin-{ARCH}"
    return ROOT / version / "node_modules/@loongphy" / package / "bin/codex-auth"


CURRENT = executable("0.4.1")
COMPAT = executable("0.2.10")
