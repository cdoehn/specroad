"""Classify mechanical specification bindings without filtering the test gate."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re
import subprocess

from plan_location import OLD_SPEC_PATH, SPEC_PATH
from .catalog import Case
from .common import decode_object


SHARED_INPUTS = ('verification/catalog.json', 'verification/apply_test_numbers.json',
                 'verification/fixtures.json')


def binding_only(case_id, previous, current, old_digest, new_digest):
    if old_digest == new_digest:
        return False
    try:
        for raw, digest in ((previous, old_digest), (current, new_digest)):
            # Only a self-contained legacy manifest can have a digest-only edit.
            case = Case(decode_object(raw), sha256(raw).hexdigest(), specification_sha256=digest)
            if case.test_case_id != case_id:
                return False
    except (ValueError, RecursionError, TypeError):
        return False
    matches = list(re.finditer(rb'"specification_sha256"\s*:\s*"([0-9a-f]{64})"', previous))
    if len(matches) != 1 or matches[0][1].decode() != old_digest:
        return False
    start, end = matches[0].span(1)
    return current == previous[:start] + new_digest.encode('ascii') + previous[end:]


def _git(root, *args, data=b''):
    return subprocess.check_output(['git', '--no-replace-objects', *args], cwd=root, input=data)


def _tree(root, revision):
    if not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('Expected an exact commit')
    tree = _git(root, 'ls-tree', '-rz', revision, '--', SPEC_PATH, OLD_SPEC_PATH,
                'verification/requirements', *SHARED_INPUTS)
    return {path.decode('utf-8', 'surrogateescape'): info.split() for info, path in
            (row.split(b'\t', 1) for row in tree.split(b'\0') if row)}


def _blobs(root, ids):
    objects = sorted(set(ids))
    batch = BytesIO(_git(root, 'cat-file', '--batch', data=b'\n'.join(objects) + b'\n'))
    result = {}
    for expected in objects:
        oid, kind, size = batch.readline().split()
        content = batch.read(int(size))
        if (oid != expected or kind != b'blob' or len(content) != int(size)
                or batch.read(1) != b'\n'):
            raise ValueError('Unbound source blob')
        result[oid] = content
    if batch.read(1):
        raise ValueError('Unexpected source blob')
    return result


def compare(root, base, head):
    left, right = _tree(root, base), _tree(root, head)
    changed = {path for path in left.keys() | right.keys()
               if (path in SHARED_INPUTS or path.startswith('verification/requirements/'))
               and left.get(path) != right.get(path)}
    candidates = sorted(path for path in changed if re.fullmatch(r'verification/requirements/SR-TC-[0-9]{4}\.json', path)
                        and path in left and path in right and left[path][:2] == right[path][:2] == [b'100644', b'blob'])
    specs = []
    for tree in (left, right):
        matches = [tree[name] for name in (SPEC_PATH, OLD_SPEC_PATH) if name in tree]
        if len(matches) != 1 or matches[0][:2] != [b'100644', b'blob']:
            return changed, []
        specs.append(matches[0][2])
    if not candidates or specs[0] == specs[1]:
        return changed, []
    raw = _blobs(root, specs + [tree[path][2] for tree in (left, right) for path in candidates])
    old, new = (sha256(raw[oid]).hexdigest() for oid in specs)
    mechanical = [path for path in candidates if binding_only(
        Path(path).stem, raw[left[path][2]], raw[right[path][2]], old, new)]
    return changed.difference(mechanical), mechanical


def summary(root, base, head, repository):
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', repository):
        raise ValueError('Expected repository owner and name')
    other, mechanical = compare(root, base, head)
    diff = f'https://github.com/{repository}/compare/{base}...{head}'
    lines = ['## Verification changes', '', f'[Full diff]({diff}) · {len(other)} catalog files to inspect · '
             f'{len(mechanical)} verified digest-only changes', '']
    for path in sorted(other):
        if path in SHARED_INPUTS or re.fullmatch(r'verification/requirements/SR-TC-[0-9]{4}\.json', path):
            lines.append('- `' + path + '`')
        else:
            lines.append('- Unrecognized path. See the full diff.')
    if mechanical:
        lines.extend(['', '<details><summary>Verified digest-only changes</summary>', ''])
        lines.extend('- `' + path + '`' for path in mechanical)
        lines.extend(['', '</details>'])
    lines.extend(['', f'Full patch locally with `git diff {base} {head} -- verification`.', ''])
    return '\n'.join(lines)
