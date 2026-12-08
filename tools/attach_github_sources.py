"""Attach verified release downloads to their GitHub tag and check the remote bytes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import quote

if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(root / 'tools'), str(root / 'src')]

from language_packaging import gnu_sources as gnu
from release_packaging.github_assets import release_inventory, release_version

PROJECT = 'cdoehn/specroad'


def gh(*arguments, **kwargs):
    return subprocess.run(['gh', *arguments], check=True, **kwargs)


def api(endpoint, *, pages=False):
    options = ['--paginate', '--slurp'] if pages else []
    value = json.loads(gh('api', *options, endpoint, stdout=subprocess.PIPE).stdout)
    return [item for page in value for item in page] if pages else value


def find_release(tag, release_id):
    root = 'repos/' + PROJECT + '/releases'
    if release_id:
        release = api(f'{root}/{release_id}')
        if release['tag_name'] != tag:
            raise ValueError('GitHub release ID and tag differ')
        return release
    return next((r for r in api(root + '?per_page=100', pages=True) if r['tag_name'] == tag), None)


def check_tag(tag, commit):
    root = 'repos/' + PROJECT + '/git/'
    row = api(root + 'ref/tags/' + quote(tag, safe=''))['object']
    while row['type'] == 'tag':
        row = api(root + 'tags/' + row['sha'])['object']
    if row['type'] != 'commit' or row['sha'] != commit:
        raise ValueError('GitHub tag no longer identifies the built commit')


def release_assets(release_id):
    rows = api(f'repos/{PROJECT}/releases/{release_id}/assets?per_page=100', pages=True)
    by_name = {row['name']: row for row in rows}
    if len(by_name) != len(rows):
        raise ValueError('Ambiguous GitHub asset names')
    return by_name


def verify_asset(asset, expected):
    size, digest = expected
    if asset['state'] != 'uploaded' or asset['size'] != size:
        raise ValueError('GitHub asset is incomplete or differs in size')
    if asset.get('digest'):
        if asset['digest'] != 'sha256:' + digest:
            raise ValueError('GitHub asset has different bytes')
    else:
        with tempfile.TemporaryFile() as output:
            gh('api', '-H', 'Accept: application/octet-stream',
               f'repos/{PROJECT}/releases/assets/{asset["id"]}', stdout=output)
            if output.tell() != size:
                raise ValueError('GitHub asset differs in size')
            output.seek(0)
            result = sha256()
            for chunk in iter(lambda: output.read(1024 * 1024), b''):
                result.update(chunk)
            if result.hexdigest() != digest:
                raise ValueError('GitHub asset has different bytes')


def attach_files(directory, expected, tag, release_id, create_draft, *, commit=None):
    if not tag or tag.startswith('-'):
        raise ValueError('Expected a release tag')
    if commit is not None:
        check_tag(tag, commit)
    release = find_release(tag, release_id)
    if release is None and create_draft:
        gh('release', 'create', tag, '--repo', PROJECT, '--verify-tag', '--draft',
           '--title', tag, '--notes', '')
        release = find_release(tag, None)
    if release is None:
        raise ValueError('GitHub release or draft not found')
    existing = release_assets(release['id'])
    for name in expected.keys() & existing.keys():
        verify_asset(existing[name], expected[name])
    missing = expected.keys() - existing.keys()
    if missing and release.get('immutable'):
        raise ValueError('Prepare all assets in a draft before publishing an immutable release')
    # Make the corresponding sources available before distributing binaries.
    # The checksum file is uploaded after every build has been verified remotely.
    for name in sorted(missing, key=lambda n: (n != gnu.ARCHIVE_NAME, n == 'SHA256SUMS', n)):
        try:
            gh('release', 'upload', tag, str(directory / name), '--repo', PROJECT)
        except subprocess.CalledProcessError:
            existing = release_assets(release['id'])
            if name not in existing:
                raise
        else:
            existing = release_assets(release['id'])
        if name not in existing:
            raise ValueError(f'GitHub did not return the uploaded asset: {name}')
        verify_asset(existing[name], expected[name])
    if commit is not None:
        check_tag(tag, commit)
    # A previous partial upload or a concurrent change is never a complete release.
    final = release_assets(release['id'])
    for name, identity in expected.items():
        if name not in final:
            raise ValueError(f'Missing remote release asset: {name}')
        verify_asset(final[name], identity)
    return {name: final[name]['browser_download_url'] for name in expected}


def attach(archive, tag, release_id=None, *, create_draft=False):
    """Retain the source-only command for existing distributions."""
    if archive.name != gnu.ARCHIVE_NAME:
        raise ValueError('Expected the named GNU source archive')
    gnu.verify_companion(archive)
    expected = {archive.name: (gnu.ARCHIVE_BYTES, gnu.ARCHIVE_SHA256)}
    return attach_files(archive.parent, expected, tag, release_id, create_draft)[archive.name]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--archive', type=Path)
    inputs.add_argument('--assets-directory', type=Path)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--commit')
    parser.add_argument('--release-id', type=int)
    parser.add_argument('--create-draft', action='store_true')
    args = parser.parse_args(argv)
    try:
        if args.archive is not None:
            print(attach(args.archive.absolute(), args.tag, args.release_id, create_draft=args.create_draft))
        else:
            directory = args.assets_directory.absolute()
            if not args.commit:
                parser.error('--assets-directory requires --commit')
            expected = release_inventory(directory, release_version(args.tag))
            urls = attach_files(directory, expected, args.tag, args.release_id,
                                args.create_draft, commit=args.commit)
            print(json.dumps(urls, sort_keys=True))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(2, f'GitHub release assets unavailable: {error}\n')
    return 0


if __name__ == '__main__':
    main()
