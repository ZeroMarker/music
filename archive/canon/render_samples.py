"""Thin wrapper for Canon recorded-sample rendering; implementation lives in scripts/render_samples.py."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))

from render_samples import main  # noqa: E402

if __name__ == '__main__':
    main(default_project=Path(__file__).resolve().parent)
