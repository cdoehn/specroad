"""Index exact release DEBs and sign the suite metadata in a fresh directory."""
from datetime import datetime, timezone
from email.utils import format_datetime
from hashlib import sha256
import gzip
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from .ubuntu import TARGETS, deb_name, package_version


def call(args, *, data=None, env=None):
    return subprocess.run(args, input=data, stdout=subprocess.PIPE, check=True, env=env).stdout


def index_suite(site, target, packages):
    """Each input carries the verified upstream version, revision, path and release digest."""
    pool = site / 'pool' / target.codename
    binary = site / 'dists' / target.codename / 'main/binary-amd64'
    pool.mkdir(parents=True)
    binary.mkdir(parents=True)
    rows = []
    for version, revision, path, digest in packages:
        name = deb_name(version, target, revision)
        if path.name != name:
            raise ValueError('Package name does not match target and revision')
        dest = pool / name
        with path.open('rb') as source, dest.open('xb') as copy:
            shutil.copyfileobj(source, copy)
        actual = sha256(dest.read_bytes()).hexdigest()
        if actual != digest:
            raise ValueError('APT pool and GitHub release digest differ')
        actual_fields = call(['dpkg-deb', '-f', dest, 'Package', 'Version', 'Architecture']).decode().splitlines()
        if actual_fields != ['Package: specroad', 'Version: ' + package_version(version, target, revision),
                             'Architecture: amd64']:
            raise ValueError('Package control identity differs')
        fields = call(['dpkg-deb', '-f', dest]).decode().strip()
        rows.append(f'{fields}\nFilename: {dest.relative_to(site).as_posix()}\nSize: {dest.stat().st_size}\nSHA256: {actual}\n\n')
    if not rows:
        raise ValueError('Empty Ubuntu suite')
    plain = ''.join(rows).encode()
    (binary / 'Packages').write_bytes(plain)
    (binary / 'Packages.gz').write_bytes(gzip.compress(plain, mtime=0))
    suite = binary.parents[1]
    release = (f'Origin: SpecRoad\nLabel: SpecRoad\nSuite: {target.codename}\nCodename: {target.codename}\n'
               'Architectures: amd64\nComponents: main\n'
               f'Date: {format_datetime(datetime.now(timezone.utc), usegmt=True)}\nAcquire-By-Hash: yes\nSHA256:\n')
    by_hash = binary / 'by-hash/SHA256'
    by_hash.mkdir(parents=True)
    for file in sorted(binary.glob('Packages*')):
        blob = file.read_bytes()
        digest = sha256(blob).hexdigest()
        release += f' {digest} {len(blob)} {file.relative_to(suite).as_posix()}\n'
        (by_hash / digest).write_bytes(blob)
    (suite / 'Release').write_text(release, encoding='ascii')
    return suite


def sign(site, key_bytes, fingerprint, *, public_certificate=None):
    fingerprint = fingerprint.strip().upper()
    if not re.fullmatch(r'[0-9A-F]{40}|[0-9A-F]{64}', fingerprint) or not key_bytes.strip():
        raise ValueError('A pinned full APT fingerprint and signing key are required')
    with TemporaryDirectory() as home:
        env = {**os.environ, 'GNUPGHOME': home}
        gpg = ['gpg', '--no-options', '--batch', '--no-tty', '--pinentry-mode', 'loopback']
        if public_certificate is not None:
            entries = [r.split(':') for r in call([*gpg, '--with-colons', '--show-keys'],
                                                   data=public_certificate, env=env).decode().splitlines()]
            published = [entries[n + 1][9] for n, row in enumerate(entries) if row[0] == 'pub']
            if published != [fingerprint] or any(row[0] == 'sec' for row in entries):
                raise ValueError('Tagged public certificate and configured fingerprint differ')
        call([*gpg, '--import'], data=key_bytes, env=env)
        rows = [r.split(':') for r in call([*gpg, '--with-colons', '--fingerprint', '--list-secret-keys'],
                                          env=env).decode().splitlines()]
        primary = [rows[n + 1][9] for n, row in enumerate(rows) if row[0] == 'sec']
        if primary != [fingerprint]:
            raise ValueError('APT signing key does not match the pinned primary fingerprint')
        keyring = site / 'specroad-archive-keyring.gpg'
        keyring.write_bytes(call([*gpg, '--export-options', 'export-minimal', '--export', fingerprint], env=env))
        for target in TARGETS:
            suite = site / 'dists' / target.codename
            release = suite / 'Release'
            call([*gpg, '--local-user', fingerprint, '--output', str(suite/'InRelease'), '--clearsign',
                  str(release)], env=env)
            call(['gpgv', '--keyring', str(keyring.resolve()), str(suite/'InRelease')], env=env)
