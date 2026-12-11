"""Fetch attested public release assets and create a signed static APT archive."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root / 'tools'), str(root / 'src')]

from attach_github_sources import PROJECT, api, gh, release_assets
from release_packaging.apt_index import index_suite, sign
from release_packaging.ubuntu import TARGETS, deb_name, tag_parts


def publications():
    releases = []
    for item in api(f'repos/{PROJECT}/releases?per_page=100', pages=True):
        if item['draft'] or item['prerelease']:
            continue
        tag = item['tag_name']
        try:
            version, revision = tag_parts(tag)
        except ValueError:
            continue
        order = tuple(map(int, version.split('.'))) + (revision,)
        if order >= (0, 2, 2, 1):
            releases.append((order, version, revision, tag, item['id']))
    releases.sort(reverse=True)
    if len({r[0] for r in releases}) != len(releases):
        raise ValueError('Ambiguous public packaging revisions')
    return releases


def download(asset, dest):
    if asset['state'] != 'uploaded':
        raise ValueError('Release asset is incomplete')
    with dest.open('xb') as out:
        gh('api', '-H', 'Accept: application/octet-stream',
           f"repos/{PROJECT}/releases/assets/{asset['id']}", stdout=out)
    digest = sha256(dest.read_bytes()).hexdigest()
    if asset['size'] != dest.stat().st_size or asset.get('digest') not in (None, 'sha256:' + digest):
        raise ValueError('GitHub asset digest or size differs')
    return digest


def collect(release, work):
    _, version, revision, tag, ident = release
    by_name = release_assets(ident)
    work.mkdir()
    sums = work / 'SHA256SUMS'
    download(by_name[sums.name], sums)
    expected = {}
    for line in sums.read_text(encoding='ascii').splitlines():
        match = re.fullmatch(r'([a-f0-9]{64})  ([A-Za-z0-9._-]+)', line)
        if not match or match[2] in expected:
            raise ValueError('Invalid or ambiguous SHA256SUMS')
        expected[match[2]] = match[1]
    actual_names = {k for k in by_name if k.endswith('.deb')}
    if actual_names != {deb_name(version, target, revision) for target in TARGETS}:
        raise ValueError('Incomplete release DEB set')
    commit = api(f'repos/{PROJECT}/commits/{tag}')['sha']
    out = {}
    for target in TARGETS:
        path = work / deb_name(version, target, revision)
        digest = download(by_name[path.name], path)
        if digest != expected.get(path.name):
            raise ValueError('DEB differs from release SHA256SUMS')
        gh('attestation', 'verify', str(path), '--repo', PROJECT,
           '--signer-workflow', PROJECT + '/.github/workflows/release-sources.yml',
           '--source-ref', 'refs/tags/' + tag, '--source-digest', commit)
        out[target] = (version, revision, path, digest)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    parser.add_argument('--previous-before', metavar='TAG',
                        help='Download only the latest older verified DEBs for the offline upgrade gate.')
    args = parser.parse_args()
    signing_key = os.environ.pop('APT_SIGNING_KEY', '').encode()
    releases = publications()
    if args.previous_before:
        v, rev = tag_parts(args.previous_before)
        order = (*map(int, v.split('.')), rev)
        older = [r for r in releases if r[0] < order]
        if older:
            collect(older[0], args.output)
        else:
            args.output.mkdir()
        return
    if not releases:
        raise ValueError('No published stable DEB release')
    with TemporaryDirectory(dir=args.output.absolute().parent) as tmp:
        work = Path(tmp)
        site = work / 'site'
        # Two complete public versions fit on Pages and permit staged upgrades.
        sets = [collect(row, work / row[3]) for row in releases[:2]]
        for target in TARGETS:
            index_suite(site, target, [s[target] for s in sets])
        certificate = Path(__file__).parent / 'distribution_assets/ubuntu-archive.asc'
        sign(site, signing_key, os.environ['APT_SIGNING_FINGERPRINT'], public_certificate=certificate.read_bytes())
        site.rename(args.output)


if __name__ == '__main__':
    main()
