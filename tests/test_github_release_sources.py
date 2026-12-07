"""GitHub source distribution with two byte-sized inputs and no network."""
from hashlib import sha256
from io import BytesIO
import json
import subprocess
from zipfile import ZipFile, ZipInfo

import pytest

import attach_github_sources as upload
import prepare_github_sources as fetch
from language_packaging import gnu_sources as gnu


@pytest.fixture
def originals(monkeypatch):
    rpms = {'one.src.rpm': b'one', 'two.src.rpm': b'two'}
    rows = [dict(source_rpm=k, source_rpm_bytes=len(v),
                 source_rpm_sha256=sha256(v).hexdigest()) for k, v in rpms.items()]
    docs = {'originals.json': json.dumps({'components': rows}).encode()}
    monkeypatch.setattr(gnu, 'notices', lambda: docs)
    # Independent canonical ZIP. This fixture never needs a real compiler source.
    reference = BytesIO()
    with ZipFile(reference, 'w') as archive:
        for name, raw in sorted({**rpms, **docs}.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw)
    expected = reference.getvalue()
    monkeypatch.setattr(gnu, 'ARCHIVE_BYTES', len(expected))
    monkeypatch.setattr(gnu, 'ARCHIVE_SHA256', sha256(expected).hexdigest())
    return rpms, expected


def test_download_binds_two_originals_and_reuses_the_finished_asset(tmp_path, monkeypatch, originals):
    rpms, expected = originals
    requests = []
    def open_upstream(url, *, timeout):
        requests.append(url)
        assert url.startswith(fetch.ORIGIN)
        return BytesIO(rpms[url.removeprefix(fetch.ORIGIN)])
    monkeypatch.setattr(fetch, 'urlopen', open_upstream)
    path = fetch.prepare(tmp_path)
    assert path.read_bytes() == expected
    assert fetch.prepare(tmp_path) == path
    assert requests == [fetch.ORIGIN + name for name in rpms]


def test_wrong_upstream_bytes_leave_no_asset(tmp_path, monkeypatch, originals):
    monkeypatch.setattr(fetch, 'urlopen', lambda url, *, timeout: BytesIO(b'bad'))
    with pytest.raises(ValueError, match='SHA-256'):
        fetch.prepare(tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_existing_archive_with_extra_bytes_is_preserved_and_rejected(tmp_path, originals):
    _, expected = originals
    path = tmp_path / gnu.ARCHIVE_NAME
    path.write_bytes(expected + b'!')
    with pytest.raises(ValueError, match='size'):
        fetch.prepare(tmp_path)
    assert path.read_bytes() == expected + b'!'


def test_changed_remote_asset_is_never_replaced(tmp_path, monkeypatch, originals):
    _, expected = originals
    path = tmp_path / gnu.ARCHIVE_NAME
    path.write_bytes(expected)
    monkeypatch.setattr(upload, 'find_release', lambda tag, rid: {'id': 42})
    bad = dict(state='uploaded', size=len(expected), digest='sha256:' + '0'*64)
    monkeypatch.setattr(upload, 'source_asset', lambda rid: bad)
    monkeypatch.setattr(upload, 'gh', lambda *args: pytest.fail('unexpected GitHub mutation'))
    with pytest.raises(ValueError, match='different bytes'):
        upload.attach(path, 'v1')


def test_matching_asset_after_racing_upload_is_success(tmp_path, monkeypatch, originals):
    _, expected = originals
    path = tmp_path / gnu.ARCHIVE_NAME
    path.write_bytes(expected)
    monkeypatch.setattr(upload, 'find_release', lambda tag, rid: {'id': 42})
    ready = dict(state='uploaded', size=len(expected), digest='sha256:' + gnu.ARCHIVE_SHA256,
                 browser_download_url='https://github.com/example/releases/download/v1/sources.zip')
    replies = iter((None, ready))
    monkeypatch.setattr(upload, 'source_asset', lambda rid: next(replies))
    calls = []
    def race(*args):
        calls.append(args)
        raise subprocess.CalledProcessError(1, args)
    monkeypatch.setattr(upload, 'gh', race)
    assert upload.attach(path, 'v1') == ready['browser_download_url']
    assert calls == [('release', 'upload', 'v1', str(path), '--repo', upload.PROJECT)]
