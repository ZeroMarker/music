"""Thin wrapper for Canon Python DSP rendering; implementation lives in scripts/render_python.py."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from render_python import main  # noqa: E402

if __name__ == "__main__":
    main(default_project=Path(__file__).resolve().parent)
