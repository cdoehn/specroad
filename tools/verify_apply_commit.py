"""Read and verify one completed Apply gate; never start tests or make commits."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'src'), str(ROOT)]
from verification_support.apply_gate import verify_commit_gate
from verification_support.commit_tests import read_object


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gate', type=Path, required=True)
    parser.add_argument('--source', required=True)
    parser.add_argument('--head', required=True)
    parser.add_argument('--test-plan', type=Path, required=True)
    parser.add_argument('--acceptance-output', type=Path)
    args = parser.parse_args(argv)
    _, plan = read_object(args.test_plan)
    if args.acceptance_output is not None:
        from verification_support.apply_acceptance import assemble_apply_acceptance
        from verification_support.publication import evidence_target, publish_report
        target = evidence_target(args.acceptance_output, ROOT)
        acceptance = assemble_apply_acceptance(ROOT, args.gate, source=args.source,
            head=args.head, test_plan=plan)
        proof = acceptance['gate']
        publish_report(target, ROOT, acceptance)
    else:
        proof = verify_commit_gate(ROOT, args.gate, source=args.source, head=args.head, test_plan=plan)
    print(json.dumps(proof, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
