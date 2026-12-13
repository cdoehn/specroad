"""Exercise real Debian archives and signed indexes with byte-sized payloads."""
import gzip
from hashlib import sha256
import os
import subprocess
from zipfile import ZipFile

import pytest

from release_packaging import apt_index, ubuntu
from release_packaging.completion import bash_completion
from specroad._metadata import __version__
import prepare_ubuntu_archive as publisher


def read(*args):
    return subprocess.check_output(args)


def tiny_deb(root, out, target, version='0.2.2', revision=1):
    ubuntu.write(root, 'usr/share/doc/specroad/example', b'independent package fixture\n')
    path = out / ubuntu.deb_name(version, target, revision)
    ubuntu.pack(root, path, version, target, revision)
    return path


def test_three_full_packages_select_one_verified_abi_and_keep_transport_private(tmp_path, monkeypatch):
    core = 'a' * 64
    calls = []
    def verify(path, *, expected_core_sha256):
        target, = [t for t in ubuntu.TARGETS if t.abi == path.stem]
        assert expected_core_sha256 == core
        calls.append((target.codename, target.minor))
        return {'python_minor': target.minor}, {'licenses/example/LICENSE': b'example terms'}, 'test'
    def install(site, manifest, files):
        ubuntu.write(site, 'specroad/__init__.py', b'')
        ubuntu.write(site, 'py3langid/data/model.npz.xz', manifest['python_minor'].encode())
    monkeypatch.setattr(ubuntu, 'manual', lambda readme: b'.TH SPECROAD 1\n')
    monkeypatch.setattr(ubuntu, 'verify_package', verify)
    monkeypatch.setattr(ubuntu, 'install_verified', install)
    assets = tmp_path / 'assets'
    assets.mkdir()
    wheel = tmp_path / 'wheel.zip'
    with ZipFile(wheel, 'w') as archive:
        for name in ('specroad.pyz', ubuntu.ARTIFACT_FILENAME, 'runtime-manifest.json', 'patchharbor-LICENSE', 'SHA256SUMS'):
            archive.writestr('specroad/_installed/' + name, name.encode())
    version = __version__
    tag = f'v{version}' + (f'-deb.{ubuntu.REVISION}' if ubuntu.REVISION > 1 else '')
    ubuntu.build_packages(assets, version, tag, core, wheel, lambda version, abi: abi + '.zip')
    assert calls == [('jammy', '3.10'), ('noble', '3.12'), ('resolute', '3.14')]
    assert len(list(assets.iterdir())) == 3
    for target in ubuntu.TARGETS:
        package = assets / ubuntu.deb_name(version, target)
        assert read('dpkg-deb', '-f', package, 'Architecture').strip() == b'amd64'
        assert read('dpkg-deb', '-f', package, 'Depends').decode().strip() == target.dependencies()
        unpacked = tmp_path / target.codename
        subprocess.run(['dpkg-deb', '-x', package, unpacked], check=True)
        assert os.access(unpacked / 'usr/bin/specroad', os.X_OK)
        assert not (unpacked / 'usr/bin/patchharbor').exists()
        site = unpacked / 'usr/lib/specroad'
        assert (site / 'py3langid/data/model.npz.xz').read_text() == target.minor
        assert (site / 'specroad/_installed' / ubuntu.ARTIFACT_FILENAME).read_bytes() == ubuntu.ARTIFACT_FILENAME.encode()
        doc = unpacked / 'usr/share/doc/specroad'
        assert (doc / 'licenses/example/LICENSE').read_bytes() == b'example terms'
        assert (f'/download/{tag}/' + ubuntu.ARCHIVE_NAME) in (doc / 'copyright').read_text()
        assert gzip.decompress((unpacked / 'usr/share/man/man1/specroad.1.gz').read_bytes()).startswith(b'.TH SPECROAD')
        assert (unpacked / 'usr/share/bash-completion/completions/specroad').stat().st_size


def test_generated_completion_resolves_real_group_and_leaf(tmp_path):
    file = tmp_path / 'specroad.bash'
    file.write_text(bash_completion())
    script = """source "$1"; shift; COMP_WORDS=(specroad "$@"); COMP_CWORD=$(("${#COMP_WORDS[@]}"-1))
_specroad_complete; printf '%s\\n' "${COMPREPLY[@]}" """
    def complete(*words):
        return read('bash', '-c', script, 'test', str(file), *words).decode().splitlines()
    assert 'change' in complete('proposal', 'ch')
    assert 'add-batch' in complete('proposal', 'change', 'add')
    assert '--input' in complete('proposal', 'change', 'add-batch', '--in')
    assert '--input' not in complete('version', '--in')


def test_repeatable_deb_uses_independent_packaging_revision(tmp_path):
    target = ubuntu.TARGETS[0]
    dist = tmp_path / 'other'
    dist.mkdir()
    a = tiny_deb(tmp_path/'a', tmp_path, target)
    b = tiny_deb(tmp_path/'b', dist, target)
    assert a.read_bytes() == b.read_bytes()
    newer = tiny_deb(tmp_path/'c', tmp_path, target, revision=2)
    assert ubuntu.tag_parts('v0.2.2-deb.2') == ('0.2.2', 2)
    assert read('dpkg', '--compare-versions', read('dpkg-deb', '-f', newer, 'Version').strip(), 'gt',
                read('dpkg-deb', '-f', a, 'Version').strip()) == b''
    with pytest.raises(ValueError):
        ubuntu.tag_parts('v0.2.2-deb.1')


def test_signed_indexes_bind_each_suite_and_reject_a_substituted_signer(tmp_path):
    site = tmp_path / 'site'
    for target in ubuntu.TARGETS:
        path = tiny_deb(tmp_path / target.codename, tmp_path, target)
        digest = sha256(path.read_bytes()).hexdigest()
        suite = apt_index.index_suite(site, target, [('0.2.2', 1, path, digest)])
        package_index = suite / 'main/binary-amd64/Packages'
        contents = package_index.read_bytes()
        assert gzip.decompress(package_index.with_suffix('.gz').read_bytes()) == contents
        assert f'Filename: pool/{target.codename}/{path.name}\n'.encode() in contents
        assert f'SHA256: {digest}\n'.encode() in contents
        assert (site/'pool'/target.codename/path.name).read_bytes() == path.read_bytes()
        assert sha256(contents).hexdigest() in (suite/'Release').read_text()
    home = tmp_path / 'keygen'
    home.mkdir(mode=0o700)
    gpg = ['gpg', '--homedir', str(home), '--batch', '--pinentry-mode', 'loopback', '--passphrase', '']
    subprocess.run([*gpg, '--quick-generate-key', 'Package fixture <fixture@example.invalid>', 'ed25519', 'sign', '1d'], check=True)
    fpr = next(line.split(':')[9] for line in read(*gpg, '--with-colons', '--fingerprint').decode().splitlines()
               if line.startswith('fpr:'))
    key = read(*gpg, '--export-secret-keys', fpr)
    with pytest.raises(ValueError, match='fingerprint'):
        apt_index.sign(site, key, '0' * 40)
    cert = read(*gpg, '--armor', '--export', fpr)
    apt_index.sign(site, key, fpr, public_certificate=cert)
    for target in ubuntu.TARGETS:
        release = site/'dists'/target.codename/'InRelease'
        subprocess.run(['gpgv', '--keyring', site/'specroad-archive-keyring.gpg', release], check=True)
        tampered = release.read_bytes().replace(b'Origin: SpecRoad', b'Origin: Unknown')
        assert subprocess.run(['gpgv', '--keyring', site/'specroad-archive-keyring.gpg', '-'], input=tampered).returncode


def test_apt_rejects_changed_bytes_and_wrong_series(tmp_path):
    target = ubuntu.TARGETS[0]
    file = tiny_deb(tmp_path/'root', tmp_path, target)
    with pytest.raises(ValueError, match='digest'):
        apt_index.index_suite(tmp_path/'bad', target, [('0.2.2', 1, file, '1' * 64)])
    with pytest.raises(ValueError, match='name'):
        apt_index.index_suite(tmp_path/'wrong', ubuntu.TARGETS[1], [('0.2.2', 1, file, sha256(file.read_bytes()).hexdigest())])


def test_archive_uses_stable_public_versions_in_debian_revision_order(monkeypatch):
    def item(tag, draft=False, pre=False):
        return dict(tag_name=tag, draft=draft, prerelease=pre, id=1)
    rows = [item('v0.2.1'), item('v0.2.3', draft=True), item('v0.2.2-deb.10'),
            item('v0.2.2'), item('v0.3.0', pre=True), item('v0.2.2-deb.2')]
    monkeypatch.setattr(publisher, 'api', lambda *args, **kwargs: rows)
    assert [r[3] for r in publisher.publications()] == ['v0.2.2-deb.10', 'v0.2.2-deb.2', 'v0.2.2']
    rows.append(item('0.2.2'))
    with pytest.raises(ValueError, match='Ambiguous'):
        publisher.publications()
