#!/usr/bin/env python3
"""Check (and optionally install) what the cap-data-analytics scripts need.

  python setup_check.py            # report only
  python setup_check.py --install  # pip install the missing packages

Exit 0 when everything required is present, 1 when something is missing.
Run once at the start of a Full-mode project. On claude.ai the packages are
normally already present.
"""
from __future__ import annotations

import argparse
import importlib
import subprocess
import sys
from pathlib import Path

REQUIRED = {"pandas": "pandas", "numpy": "numpy", "openpyxl": "openpyxl"}
OPTIONAL = {  # module: (pip name, what needs it)
    "matplotlib": ("matplotlib", "charts and PDF charts"),
    "reportlab": ("reportlab", "PDF reports"),
    "sklearn": ("scikit-learn", "model_baseline.py"),
    "scipy": ("scipy", "statistical tests"),
    "PIL": ("pillow", "images inside Excel reports"),
    "sqlalchemy": ("sqlalchemy", "sources.py for PostgreSQL / MySQL / SQL Server / other databases (SQLite needs nothing)"),
}


def have(mod: str) -> bool:
    try:
        importlib.import_module(mod)
        return True
    except Exception:  # noqa: BLE001
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--install", action="store_true", help="pip install missing packages")
    args = ap.parse_args()

    print(f"Python {sys.version.split()[0]} at {sys.executable}")
    if sys.version_info < (3, 9):
        print("Python 3.9+ is required.")
        return 1
    missing_req = [pip for mod, pip in REQUIRED.items() if not have(mod)]
    missing_opt = [(pip, why) for mod, (pip, why) in OPTIONAL.items() if not have(mod)]
    for mod in REQUIRED:
        print(f"  {'OK ' if have(mod) else 'MISSING'} {mod} (required)")
    for mod, (pip, why) in OPTIONAL.items():
        print(f"  {'OK ' if have(mod) else 'missing'} {pip} ({why})")

    todo = missing_req + [p for p, _ in missing_opt]
    if todo and args.install:
        print("Installing:", " ".join(todo))
        r = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", *todo])
        if r.returncode != 0:
            req = Path(__file__).resolve().parent.parent / "requirements.txt"
            print(f"pip failed. Try: {sys.executable} -m pip install --user -r {req}")
            return 1
        print("Installed.")
        return 0
    if todo:
        print(f"\nTo install: {sys.executable} -m pip install " + " ".join(todo))
    return 1 if missing_req else 0


if __name__ == "__main__":
    sys.exit(main())
