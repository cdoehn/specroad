"""Write a two-way Git patch between two verified, complete SpecRoad projects."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def project(path, digest):
    from specroad.bundles import BundleContainer, verify_bundle
    raw = path.read_bytes()
    verify_bundle(raw, expected_sha256=digest)
    bundle = BundleContainer(raw)
    if bundle.manifest['bundle_kind'] != 'project' or bundle.manifest['idempotency_scope'] != 'portable':
        raise ValueError('Both inputs must be complete projects with portable receipt history')
    return bundle


def write_patch(before, after, output):
    if before.manifest['project_id'] != after.manifest['project_id']:
        raise ValueError('The project IDs differ')
    with tempfile.TemporaryDirectory() as work:
        for directory, bundle in [('before', before), ('after', after)]:
            root = Path(work) / directory
            root.mkdir()
            # Native validation has checked the path namespace, membership and bytes.
            # Materialize only original payloads, excluding extraction bookkeeping.
            for name, raw in bundle.files.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
        proc = subprocess.run(['git', '-c', 'core.autocrlf=false', '-c', 'core.attributesFile=' + os.devnull,
                               'diff', '--no-index', '--binary', '--full-index', '--no-color',
                               '--no-ext-diff', '--no-textconv', '--no-renames', '--no-prefix',
                               '--', 'before', 'after'], cwd=work, stdout=subprocess.PIPE, check=False)
        if proc.returncode not in (0, 1):
            raise RuntimeError(f'Git diff exited with status {proc.returncode}')
        output.write(proc.stdout)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('before_sha256')
    parser.add_argument('after', type=Path)
    parser.add_argument('after_sha256')
    args = parser.parse_args()
    # The release ZIP supplies the matching, independently verified Core here.
    core = Path(__file__).resolve().with_name('specroad.pyz')
    if not core.is_file():
        parser.error('Place project-diff.py beside specroad.pyz from the same verified release ZIP')
    sys.path.insert(0, str(core))
    write_patch(project(args.before, args.before_sha256), project(args.after, args.after_sha256), sys.stdout.buffer)
