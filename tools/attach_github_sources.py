"""Attach checked sources to the intended GitHub release without replacing assets."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from language_packaging import gnu_sources as gnu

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


def source_asset(release_id):
    rows = api(f'repos/{PROJECT}/releases/{release_id}/assets?per_page=100', pages=True)
    return next((row for row in rows if row['name'] == gnu.ARCHIVE_NAME), None)


def verify_asset(asset):
    if asset['state'] != 'uploaded' or asset['size'] != gnu.ARCHIVE_BYTES:
        raise ValueError('GitHub source asset is incomplete or differs in size')
    if asset.get('digest'):
        if asset['digest'] != 'sha256:' + gnu.ARCHIVE_SHA256:
            raise ValueError('GitHub source asset has different bytes')
    else:
        with tempfile.TemporaryFile() as output:
            gh('api', '-H', 'Accept: application/octet-stream',
               f'repos/{PROJECT}/releases/assets/{asset["id"]}', stdout=output)
            output.seek(0)
            gnu.copy_checked(output, None, gnu.ARCHIVE_BYTES, gnu.ARCHIVE_SHA256)


def attach(archive, tag, release_id=None, *, create_draft=False):
    if archive.name != gnu.ARCHIVE_NAME or not tag or tag.startswith('-'):
        raise ValueError('Expected the named source archive and a release tag')
    with gnu.input_file(archive) as stream:
        gnu.copy_checked(stream, None, gnu.ARCHIVE_BYTES, gnu.ARCHIVE_SHA256)
    release = find_release(tag, release_id)
    if release is None and create_draft:
        gh('release', 'create', tag, '--repo', PROJECT, '--verify-tag', '--draft',
           '--title', tag, '--notes', '')
        release = find_release(tag, None)
    if release is None:
        raise ValueError('GitHub release or draft not found')
    existing = source_asset(release['id'])
    if existing is None:
        if release.get('immutable'):
            raise ValueError('Prepare the missing asset in a draft before publishing an immutable release')
        try:
            gh('release', 'upload', tag, str(archive), '--repo', PROJECT)
        except subprocess.CalledProcessError:
            # A concurrent publisher may already have uploaded these exact bytes.
            existing = source_asset(release['id'])
            if existing is None:
                raise
        else:
            existing = source_asset(release['id'])
    if existing is None:
        raise ValueError('GitHub did not return the uploaded source asset')
    verify_asset(existing)
    return existing['browser_download_url']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--release-id', type=int)
    parser.add_argument('--create-draft', action='store_true')
    args = parser.parse_args(argv)
    try:
        print(attach(args.archive.absolute(), args.tag, args.release_id,
                     create_draft=args.create_draft))
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(2, f'GitHub source asset unavailable: {error}\n')


if __name__ == '__main__':
    main()
