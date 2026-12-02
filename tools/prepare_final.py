"""Prepare final inputs or explicitly measure; no implicit tests or Apply actions."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'), str(ROOT/'src'), str(ROOT)]

if __name__ == '__main__':
    from dev.final_preparation.cli import main
    raise SystemExit(main(ROOT))
