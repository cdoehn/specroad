"""GitHub source distribution with two byte-sized inputs and no network."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile, ZipInfo

import pytest

import attach_github_sources as upload
import prepare_github_sources as fetch
from language_packaging import gnu_sources as gnu
from release_packaging.ubuntu import REVISION
from specroad._metadata import __version__


RELEASE_TAG = f'v{__version__}' + (f'-deb.{REVISION}' if REVISION > 1 else '')


def test_importing_release_tools_preserves_the_callers_search_path(tmp_path):
    root = Path(__file__).resolve().parents[1]
    # A worker may already have imported these tools while collecting other tests.
    script = """\
import importlib.util
from pathlib import Path
import sys

tools = Path(sys.argv[1])
original = sys.path.copy()
spec = importlib.util.spec_from_file_location('standalone_core_builder', tools / 'build_core.py')
spec.loader.exec_module(importlib.util.module_from_spec(spec))
if sys.path != original:
    raise RuntimeError('Loading the Core builder by filename changed the import search path')

sys.path[:0] = sys.argv[1:]
expected = sys.path.copy()
for module in ('prepare_github_release', 'prepare_github_sources', 'attach_github_sources'):
    importlib.import_module(module)
    if sys.path != expected:
        raise RuntimeError(f'{module} changed the import search path')
"""
    subprocess.run([sys.executable, '-IB', '-c', script, root / 'tools', root / 'src'],
                   cwd=tmp_path, check=True)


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
    monkeypatch.setattr(upload, 'release_assets', lambda rid: {path.name: bad})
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
    replies = iter(({}, {path.name: ready}, {path.name: ready}))
    monkeypatch.setattr(upload, 'release_assets', lambda rid: next(replies))
    calls = []
    def race(*args):
        calls.append(args)
        raise subprocess.CalledProcessError(1, args)
    monkeypatch.setattr(upload, 'gh', race)
    assert upload.attach(path, 'v1') == ready['browser_download_url']
    assert calls == [('release', 'upload', 'v1', str(path), '--repo', upload.PROJECT)]


@pytest.fixture
def release_downloads(tmp_path, originals):
    from release_packaging.github_assets import download_names, release_inventory, release_version
    from release_packaging.chatbot import FILENAME, build_chatbot

    version = release_version(RELEASE_TAG)
    for name in download_names(version) - {FILENAME}:
        raw = originals[1] if name == gnu.ARCHIVE_NAME else name.encode('ascii')
        (tmp_path / name).write_bytes(raw)
    build_chatbot(tmp_path, version)
    expected = release_inventory(tmp_path, version, seal=True)
    return tmp_path, version, expected


def test_release_set_requires_both_zipapps_all_five_abis_and_matching_checksums(release_downloads):
    from release_packaging.github_assets import release_inventory

    directory, version, expected = release_downloads
    abis = ('cp310', 'cp311', 'cp312', 'cp313', 'cp314')
    assert set(expected) == {'specroad-chatbot.zip', 'specroad.pyz', 'patchharbor-2.0.6.pyz', 'install_specroad.py',
        f'specroad-{version}-py3-none-any.whl', f'specroad-{version}-offline-linux-x86_64.zip',
        f'specroad-{version}-wheelhouse-linux-x86_64.zip', 'SHA256SUMS', gnu.ARCHIVE_NAME,
        *(f'specroad-language-{version}-{abi}-linux-x86_64.zip' for abi in abis),
        *(f'specroad_{version}-{REVISION}ubuntu{series}.1_amd64.deb' for series in ('22.04', '24.04', '26.04'))}
    assert release_inventory(directory, version) == expected
    pyz = directory / 'specroad.pyz'
    original = pyz.read_bytes()
    pyz.unlink()
    with pytest.raises(ValueError, match='missing'):
        release_inventory(directory, version)
    pyz.write_bytes(original + b'!')
    with pytest.raises(ValueError, match='SHA256SUMS'):
        release_inventory(directory, version)
    pyz.write_bytes(original)
    (directory / 'unlisted.zip').touch()
    with pytest.raises(ValueError, match='extra'):
        release_inventory(directory, version)


def test_release_retries_only_missing_builds_and_checks_sources_before_binaries(release_downloads, monkeypatch):
    directory, version, expected = release_downloads
    tag = 'v' + version
    remote = {}
    calls = []
    interrupted = True
    monkeypatch.setattr(upload, 'find_release', lambda ref, rid: {'id': 42, 'tag_name': ref})
    monkeypatch.setattr(upload, 'release_assets', lambda rid: dict(remote))

    def publish(*args):
        nonlocal interrupted
        verb, action, ref, filename, repo_option, repository = args
        assert (verb, action, ref, repo_option, repository) == ('release', 'upload', tag, '--repo', upload.PROJECT)
        path = directory / filename
        if interrupted and path.name == 'specroad.pyz':
            interrupted = False
            raise subprocess.CalledProcessError(1, args)
        assert path.name not in remote
        calls.append(path.name)
        raw = path.read_bytes()
        remote[path.name] = dict(state='uploaded', size=len(raw),
            digest='sha256:' + sha256(raw).hexdigest(), browser_download_url=path.name)

    monkeypatch.setattr(upload, 'gh', publish)
    with pytest.raises(subprocess.CalledProcessError):
        upload.attach_files(directory, expected, tag, 42, False)
    assert 'specroad.pyz' not in remote and 'SHA256SUMS' not in remote
    assert calls[0] == gnu.ARCHIVE_NAME
    urls = upload.attach_files(directory, expected, tag, 42, False)
    assert set(urls) == set(expected) == set(calls)
    assert calls[-1] == 'SHA256SUMS'
    assert upload.attach_files(directory, expected, tag, 42, False) == urls
    assert len(calls) == len(expected)


def test_conflicting_asset_or_incomplete_immutable_release_fails_before_upload(release_downloads, monkeypatch):
    directory, version, expected = release_downloads
    release = {'id': 42, 'immutable': True}
    remote = {}
    monkeypatch.setattr(upload, 'find_release', lambda *args: release)
    monkeypatch.setattr(upload, 'release_assets', lambda rid: remote)
    monkeypatch.setattr(upload, 'gh', lambda *args: pytest.fail('unexpected release mutation'))
    with pytest.raises(ValueError, match='immutable'):
        upload.attach_files(directory, expected, version, 42, False)
    release['immutable'] = False
    remote['specroad.pyz'] = dict(state='uploaded', size=expected['specroad.pyz'][0],
                                  digest='sha256:' + '0' * 64)
    with pytest.raises(ValueError, match='different bytes'):
        upload.attach_files(directory, expected, version, 42, False)


def test_release_tag_must_match_package_version_and_resolve_to_the_built_commit(monkeypatch):
    from release_packaging.github_assets import release_version

    tag = RELEASE_TAG
    commit = 'a' * 40
    tag_object = 'b' * 40
    root = 'repos/' + upload.PROJECT + '/git/'
    rows = {root + 'ref/tags/' + tag: {'object': {'type': 'tag', 'sha': tag_object}},
            root + 'tags/' + tag_object: {'object': {'type': 'commit', 'sha': commit}}}
    monkeypatch.setattr(upload, 'api', rows.__getitem__)
    assert release_version(tag) == release_version(tag[1:]) == __version__
    with pytest.raises(ValueError, match='Tag'):
        release_version(f'v{__version__}-deb.2' if REVISION == 1 else f'v{__version__}')
    with pytest.raises(ValueError, match='Tag'):
        release_version('v999.9.9')
    upload.check_tag(tag, commit)
    rows[root + 'ref/tags/' + tag] = {'object': {'type': 'commit', 'sha': commit}}
    upload.check_tag(tag, commit)
    with pytest.raises(ValueError, match='built commit'):
        upload.check_tag(tag, 'c' * 40)


def test_offline_installer_media_contains_all_seven_wheels_and_the_installer(tmp_path):
    from language_packaging.inventory import LANGID, NUMPY
    from prepare_github_release import write_wheelhouse
    from release_packaging.github_assets import wheel_name, wheelhouse_name

    version = '0.2.0'
    upstream = tmp_path / 'upstream'
    upstream.mkdir()
    contents = {'wheels/' + wheel_name(version): b'core', 'install_specroad.py': b'installer'}
    (tmp_path / wheel_name(version)).write_bytes(b'core')
    (tmp_path / 'install_specroad.py').write_bytes(b'installer')
    for row in [LANGID, *NUMPY.values()]:
        name = row['filename']
        contents['wheels/' + name] = name.encode('ascii')
        (upstream / name).write_bytes(contents['wheels/' + name])
    (upstream / 'unrelated.whl').touch()
    write_wheelhouse(tmp_path, upstream, version)
    with ZipFile(tmp_path / wheelhouse_name(version)) as archive:
        assert len(archive.namelist()) == len(contents) == 8
        assert {name: archive.read(name) for name in archive.namelist()} == contents


def test_chatbot_download_runs_the_exact_release_runtimes_in_isolation(tmp_path):
    from support.portable import build_distribution
    from prepare_github_release import ASSETS
    from release_packaging.chatbot import FILENAME, build_chatbot, verify_chatbot, smoke_chatbot
    from specroad.transport._contract import ARTIFACT_FILENAME

    _, core = build_distribution(tmp_path / 'build')
    (tmp_path / 'specroad.pyz').write_bytes(core.read_bytes())
    (tmp_path / ARTIFACT_FILENAME).write_bytes((ASSETS / ARTIFACT_FILENAME).read_bytes())
    build_chatbot(tmp_path, __version__)
    verify_chatbot(tmp_path, __version__)
    with ZipFile(tmp_path / FILENAME) as archive:
        for name in ('specroad.pyz', ARTIFACT_FILENAME):
            assert archive.read(name) == (tmp_path / name).read_bytes()
    smoke_chatbot(tmp_path, __version__)


@pytest.mark.parametrize('modified', ['specroad.pyz', 'patchharbor-2.0.1.pyz', 'patchharbor-2.0.6.pyz'])
def test_chatbot_sealing_rejects_mismatched_standalone_bytes(release_downloads, modified):
    from release_packaging.github_assets import release_inventory

    directory, version, expected = release_downloads
    if modified == 'patchharbor-2.0.1.pyz':
        # A previous standalone download cannot replace the pinned release member.
        (directory / 'patchharbor-2.0.6.pyz').rename(directory / modified)
        with pytest.raises(ValueError, match='Release files differ'):
            release_inventory(directory, version)
        (directory / 'SHA256SUMS').unlink()
        with pytest.raises(ValueError, match='Release files differ'):
            release_inventory(directory, version, seal=True)
        assert not (directory / 'SHA256SUMS').exists()
        return
    replacement = b'another build'
    (directory / modified).write_bytes(replacement)
    sums = directory / 'SHA256SUMS'

    # Bind the manifest to the replacement while the ZIP still contains the original.
    original = sums.read_bytes()
    old_line = f'{expected[modified][1]}  {modified}\n'.encode('ascii')
    new_line = f'{sha256(replacement).hexdigest()}  {modified}\n'.encode('ascii')
    assert original.count(old_line) == 1
    updated = original.replace(old_line, new_line)
    sums.write_bytes(updated)
    with pytest.raises(ValueError, match='Chatbot download differs'):
        release_inventory(directory, version)
    assert sums.read_bytes() == updated

    sums.unlink()
    with pytest.raises(ValueError, match='Chatbot download differs'):
        release_inventory(directory, version, seal=True)
    assert not sums.exists()
