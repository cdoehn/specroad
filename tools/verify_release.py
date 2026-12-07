"""Verify an explicit candidate and external SHA-256 without executing its code."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'tools'),str(ROOT/'src')]
from release_packaging.verify import verify_candidate
from language_packaging.archive import encoded


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('candidate',type=Path)
    parser.add_argument('--expected-sha256',required=True)
    args = parser.parse_args(argv)
    try:
        value=verify_candidate(args.candidate,expected_sha256=args.expected_sha256)
        print(json.dumps(dict(candidate_sha256=args.expected_sha256,core_build=value['core_build'],
                              manifest_sha256=sha256(encoded(value)).hexdigest(),
                              integrity_verified=True,release_approved=False),sort_keys=True))
        return 0
    except (OSError,ValueError) as error:
        print(json.dumps(dict(error=type(error).__name__,reason=str(error),release_approved=False)),file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
