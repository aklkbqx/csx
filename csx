#!/usr/bin/env python3
import sys

if sys.version_info < (3, 11):  # Keep this block valid on old Pythons.
    import os
    import shutil

    path = os.environ.get("PATH", os.defpath) + ":/opt/homebrew/bin:/usr/local/bin"
    for minor in range(20, 10, -1):
        python = shutil.which("python3.%d" % minor, path=path)
        if python:
            os.execv(python, [python, os.path.abspath(__file__)] + sys.argv[1:])
    raise SystemExit(
        "CSX needs Python 3.11 or newer. Install it with: brew install python@3.14"
    )

from console.cli import main

raise SystemExit(main())
