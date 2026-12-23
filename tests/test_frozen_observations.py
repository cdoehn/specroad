"""Small independent inputs for the historical observation reader."""
from io import BytesIO
import lzma
import tarfile

import pytest

from analyzer_benchmark.frozen import BUILDS, INDEX, REFERENCE, _members, read_frozen
from analyzer_benchmark.records import digest
from verification_support.frozen_inputs import decode_xz


REF = REFERENCE + '/receipt.json'
BUILD = BUILDS + '/' + 'a' * 64 + '/receipt.json'
INVENTORY = {name: {'bytes': 1, 'sha256': digest(value)} for name, value in ((REF, b'x'), (BUILD, b'y'))}


def archive(*entries):
    payload = BytesIO()
    with tarfile.open(fileobj=payload, mode='w', format=tarfile.GNU_FORMAT) as pack:
        for name, value, kind in entries:
            entry = tarfile.TarInfo(name)
            entry.type = kind
            entry.size = len(value)
            if kind in (tarfile.SYMTYPE, tarfile.LNKTYPE):
                entry.linkname = REF
            pack.addfile(entry, BytesIO(value))
    return payload.getvalue()


FIRST = (REF, b'x', tarfile.REGTYPE)
SECOND = (BUILD, b'y', tarfile.REGTYPE)


def test_one_requested_set_is_returned_only_after_a_complete_read():
    raw = archive(FIRST, SECOND)
    assert _members(raw, INVENTORY, REFERENCE) == {REFERENCE: {'receipt.json': b'x'}}
    assert _members(raw, INVENTORY, BUILD.rsplit('/', 1)[0]) == {BUILD.rsplit('/', 1)[0]: {'receipt.json': b'y'}}
    with pytest.raises(ValueError):
        _members(raw[:1024], INVENTORY, REFERENCE)


@pytest.mark.parametrize('others', [
    (), (SECOND, SECOND), (SECOND, ('foreign', b'y', tarfile.REGTYPE)),
    (('../escape', b'y', tarfile.REGTYPE),), (('/absolute', b'y', tarfile.REGTYPE),),
    ((BUILD, b'z', tarfile.REGTYPE),), ((BUILD, b'yy', tarfile.REGTYPE),),
    ((BUILD, b'y', tarfile.SYMTYPE),), ((BUILD, b'y', tarfile.LNKTYPE),),
    ((BUILD, b'y', tarfile.DIRTYPE),), ((BUILD, b'y', tarfile.FIFOTYPE),),
], ids=['missing', 'duplicate', 'extra', 'parent', 'absolute', 'hash', 'size', 'symlink',
        'hardlink', 'directory', 'pipe'])
def test_unrequested_sets_cannot_hide_invalid_entries(others):
    with pytest.raises(ValueError):
        _members(archive(FIRST, *others), INVENTORY, REFERENCE)


def test_the_complete_xz_stream_must_fit_the_bound():
    raw = lzma.compress(b'tiny', preset=0)
    assert decode_xz(raw, 4) == b'tiny'
    for invalid in (b'garbage', raw[:-1], raw + raw, raw + b'junk'):
        with pytest.raises(ValueError):
            decode_xz(invalid, 4)
    with pytest.raises(ValueError):
        decode_xz(raw, 3)


def test_index_size_is_bounded_before_digest_validation(tmp_path):
    path = tmp_path / INDEX
    path.parent.mkdir(parents=True)
    with path.open('wb') as stream:
        stream.truncate(256 << 10)
    with pytest.raises(ValueError, match='wrong_frozen_digest'):
        read_frozen(tmp_path)
    with path.open('ab') as stream:
        stream.write(b'x')
    with pytest.raises(ValueError, match='invalid_frozen_input'):
        read_frozen(tmp_path)
