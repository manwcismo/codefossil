#!/usr/bin/env python3
"""Copy the codefossil package into docs/ for the Pyodide demo.

docs/index.html fetches docs/codefossil/**/*.py at runtime, so the
published demo is self-contained.  Run this after changing any file
under codefossil/; tests/test_docs_sync.py fails if you forget.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "codefossil"
DST = ROOT / "docs" / "codefossil"


def main() -> int:
    if DST.exists():
        shutil.rmtree(DST)
    copied = []
    for path in sorted(SRC.rglob("*.py")):
        target = DST / path.relative_to(SRC)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        copied.append(str(target.relative_to(ROOT)))
    print(f"synced {len(copied)} files into docs/codefossil/:")
    for name in copied:
        print(" ", name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
