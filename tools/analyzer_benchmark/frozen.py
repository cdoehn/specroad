"""Read the pinned historical measurement archive without writing any files."""
from io import BytesIO
import lzma
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile

from .records import digest, object_bytes, require


INDEX_SHA256 = '3a8c122b95576d793cb84d760fb2660c3da397a8770c4623e4ab568e08f4d473'
FIXTURES = Path('verification/fixtures')
INDEX = FIXTURES / 'analyzer-resources.json'
ARCHIVE = FIXTURES / 'analyzer-resources.tar.xz'
REFERENCE = 'analyzer-resources-20261121'
BUILDS = 'analyzer-resources-builds'


def _regular_bytes(path, limit):
    require(not any(p.is_symlink() for p in (path, *path.parents)), 'linked_frozen_input')
    meta = path.lstat()
    require(stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1 and meta.st_size <= limit, 'invalid_frozen_input')
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    after = path.lstat()
    require(len(raw) == meta.st_size and all(getattr(meta, field) == getattr(after, field)
            for field in ('st_dev', 'st_ino', 'st_mode', 'st_size', 'st_mtime_ns', 'st_ctime_ns')),
            'changed_frozen_input')
    return raw


def _pinned(path, limit, expected):
    raw = _regular_bytes(path, limit)
    require(digest(raw) == expected, 'wrong_frozen_digest')
    return raw


def decode_xz(raw, limit):
    """Bound the decoder dictionary and the single stream output separately."""
    try:
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=64 << 20)
        result = decoder.decompress(raw, max_length=limit + 1)
    except lzma.LZMAError as error:
        raise ValueError('invalid_xz_input') from error
    if len(result) > limit or not decoder.eof or decoder.unused_data:
        raise ValueError('oversized_incomplete_or_trailing_xz_input')
    return result


def _members(tar_bytes, inventory, only=None):
    """Check every member before returning any set, even for one build."""
    result = {}
    seen = set()
    try:
        with tarfile.open(fileobj=BytesIO(tar_bytes), mode='r:') as archive:
            for entry in archive:
                name = entry.name
                path = PurePosixPath(name)
                require(path.parts and not path.is_absolute() and '..' not in path.parts
                        and path.as_posix() == name and '\\' not in name, 'unsafe_evidence_path')
                require(name in inventory and name not in seen, 'unexpected_or_duplicate_evidence')
                row = inventory[name]
                require(entry.type == tarfile.REGTYPE and entry.sparse is None and not entry.linkname
                        and entry.size == row['bytes'], 'invalid_evidence_member')
                with archive.extractfile(entry) as stream:
                    raw = stream.read(entry.size + 1)
                require(len(raw) == entry.size and digest(raw) == row['sha256'], 'changed_evidence_member')
                prefix = 1 if path.parts[0] == REFERENCE else 2
                group, local = '/'.join(path.parts[:prefix]), '/'.join(path.parts[prefix:])
                require(local and (group == REFERENCE or re.fullmatch(BUILDS + '/[0-9a-f]{64}', group)),
                        'unknown_evidence_set')
                if only is None or group == only:
                    result.setdefault(group, {})[local] = raw
                seen.add(name)
    except tarfile.TarError as error:
        raise ValueError('invalid_evidence_archive') from error
    require(seen == inventory.keys(), 'incomplete_evidence_archive')
    return result


def read_frozen(root, only=None):
    """The index pins the original paths, sizes, hashes and the entire XZ stream."""
    root = Path(root)
    index = object_bytes(_pinned(root / INDEX, 256 << 10, INDEX_SHA256))
    inventory = index['files']
    groups = {name.rsplit('/', 1)[0] for name in inventory if name.endswith('/receipt.json')}
    require(index['format_version'] == 1 and len(inventory) == 816 and len(groups) == 17
            and REFERENCE in groups, 'incomplete_frozen_inventory')
    builds = root / FIXTURES / BUILDS
    if os.path.lexists(builds):
        require(stat.S_ISDIR(builds.lstat().st_mode), 'invalid_builds_directory')
    for group in groups:
        require(not os.path.lexists(root / FIXTURES / group), 'duplicate_evidence_source')
    raw = _pinned(root / ARCHIVE, index['bytes'], index['sha256'])
    # An unrelated build does not need to decompress the historical series.
    if only is not None and only not in groups:
        return {}
    tar = decode_xz(raw, index['tar_bytes'])
    require(len(tar) == index['tar_bytes'], 'invalid_evidence_size')
    return _members(tar, inventory, only)


def _declared(root):
    """Older checkouts and standalone probes can supply loose observations only."""
    if any(os.path.lexists(root / name) for name in (INDEX, ARCHIVE)):
        return True
    registry = root / 'verification/fixtures.json'
    if not os.path.lexists(registry):
        return False
    definitions = object_bytes(_regular_bytes(registry, 4 << 20)).get('definitions', {})
    require(isinstance(definitions, dict), 'invalid_fixture_definitions')
    entry = definitions.get('SR-FIX-ANALYZER-RESOURCES-v1', {})
    require(isinstance(entry, dict) and isinstance(entry.get('provider', ''), str), 'invalid_fixture_provider')
    return ARCHIVE.as_posix() in (name.strip() for name in entry.get('provider', '').split(';'))


def build_source(root, build):
    """Look up only an exact build. The reference series is never a fallback."""
    require(isinstance(build, str) and re.fullmatch('[0-9a-f]{64}', build), 'invalid_expected_build')
    root = Path(root)
    group = BUILDS + '/' + build
    directory = root / FIXTURES / group
    require(not any(p.is_symlink() for p in directory.parents), 'linked_evidence_path')
    if _declared(root):
        stored = read_frozen(root, only=group)
        if group in stored:
            return stored[group]
    try:
        directory.lstat()  # A dangling link is supplied evidence and must be checked.
    except FileNotFoundError:
        return None
    return directory
