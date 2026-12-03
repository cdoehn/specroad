"""Build an offline 0.2.0 candidate; no installation, test, tag or publication."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'src')]
from release_packaging.build import build_candidate


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--wheelhouse', type=Path, required=True)
    parser.add_argument('--patchharbor-directory', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        path = build_candidate(ROOT / 'src', args.wheelhouse, args.patchharbor_directory, args.output)
        print(json.dumps(dict(path=str(path), sha256=sha256(path.read_bytes()).hexdigest(),
                              release_approved=False), sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(json.dumps(dict(error=type(error).__name__, reason=str(error), release_approved=False)),
              file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
