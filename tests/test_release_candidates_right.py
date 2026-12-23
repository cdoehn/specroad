"""Independent payload, type and reproducibility checks; no documentation oracles."""
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
from zipfile import ZipFile, ZipInfo

import pytest
from release_packaging.archive import archive_bytes, publish
from release_packaging.build import build_candidate, inventory
from release_packaging.verify import verify_candidate, members
from language_packaging.archive import encoded
from support.release_wheels import WHEELS
from support.transport_outbound import ROOT
from test_release_candidates import candidate


def test_independent_verification_and_rebuild_keep_exact_candidate_bytes(candidate,tmp_path):
    root, original, manifest = candidate
    original_hash = sha256(original.read_bytes()).hexdigest()
    assert verify_candidate(original,expected_sha256=original_hash) == manifest
    sources = tmp_path/'src';shutil.copytree(ROOT/'src',sources)
    # Files outside the explicit distribution contract must never enter a build.
    for name in ('private-project.json','.env','specroad/private-secrets.json',
                 'specroad/__pycache__/cached.pyc'):
        path=sources/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(b'PRIVATE SENTINEL')
    for path in sources.rglob('*'):
        if path.is_file():os.utime(path,(1234567890,1234567890));path.chmod(0o600)
    rebuilt=build_candidate(sources,root/'wheelhouse',
        ROOT/'tools/distribution_assets/patchharbor201',tmp_path/'rebuild.zip')
    assert sha256(rebuilt.read_bytes()).hexdigest() == original_hash
    assert verify_candidate(rebuilt,expected_sha256=original_hash) == manifest
    with pytest.raises(ValueError,match='hash mismatch'):
        verify_candidate(rebuilt,expected_sha256='0'*64)
    with pytest.raises(FileExistsError):
        build_candidate(sources,root/'wheelhouse',
            ROOT/'tools/distribution_assets/patchharbor201',rebuilt)
    assert sha256(rebuilt.read_bytes()).hexdigest() == original_hash


def test_self_rehashed_candidate_cannot_claim_approval_or_substitute_license(candidate,tmp_path):
    _, original, _ = candidate
    with ZipFile(original) as archive:payload={n:archive.read(n) for n in archive.namelist()}
    manifest=json.loads(payload.pop('candidate.json'))
    # Full native candidate on both paths; retain all five original ABI packages.
    for change in ('approval','license','private-file'):
        files=dict(payload);data=dict(manifest)
        if change=='approval':data['release_approved']=True
        elif change=='license':files['runtime/LICENSE']=b'not the original license'
        else:files['private-project.json']=b'private'
        data['files']=inventory(files);files['candidate.json']=encoded(data)
        raw=archive_bytes(files);path=tmp_path/(change+'.zip');path.write_bytes(raw)
        digest=sha256(raw).hexdigest();del raw
        with pytest.raises(ValueError):verify_candidate(path,expected_sha256=digest)
        path.unlink()


@pytest.mark.parametrize('kind',['symlink','fifo','directory','duplicate','traversal','encrypted'])
def test_non_regular_or_ambiguous_archive_member_is_rejected_without_extraction(kind):
    stream=BytesIO()
    with ZipFile(stream,'w') as archive:
        info=ZipInfo('../escape' if kind=='traversal' else 'item',(1980,1,1,0,0,0))
        modes={'symlink':0o120777,'fifo':0o010644,'directory':0o040755}
        info.external_attr=modes.get(kind,0o100644)<<16
        archive.writestr(info,b'input')
        if kind=='duplicate':archive.writestr(info,b'duplicate')
    raw=stream.getvalue()
    if kind=='encrypted':
        raw=bytearray(raw);pos=raw.index(b'PK\x01\x02');raw[pos+8]|=1;raw=bytes(raw)
    with pytest.raises(ValueError):members(raw)


def test_candidate_links_and_special_files_are_rejected_without_blocking(tmp_path):
    source=tmp_path/'source';source.write_bytes(b'original')
    linked=tmp_path/'linked';linked.symlink_to(source)
    hardlink=tmp_path/'hardlink';os.link(source,hardlink)
    fifo=tmp_path/'fifo';os.mkfifo(fifo)
    for path in (linked,hardlink,fifo):
        with pytest.raises(ValueError):verify_candidate(path,expected_sha256=sha256(b'original').hexdigest())
    with pytest.raises(ValueError):publish(b'candidate',linked)
    assert source.read_bytes()==b'original'


def test_untrusted_runtime_input_never_yields_a_candidate(tmp_path):
    runtime=tmp_path/'runtime';shutil.copytree(ROOT/'tools/distribution_assets/patchharbor201',runtime)
    (runtime/'patchharbor-2.0.1.pyz').write_bytes(b'not the pinned runtime')
    with pytest.raises(ValueError,match='Unexpected PatchHarbor runtime'):
        build_candidate(ROOT / 'src', WHEELS, runtime, tmp_path / 'out.zip')
    assert not (tmp_path/'out.zip').exists()
