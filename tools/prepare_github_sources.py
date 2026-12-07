"""Fetch the pinned upstream sources and build SpecRoad's GitHub Release asset."""
import argparse
from pathlib import Path
import sys
import tempfile
from urllib.request import urlopen
from zipfile import BadZipFile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from language_packaging import gnu_sources as gnu

ORIGIN = 'https://vault.centos.org/7.9.2009/os/Source/SPackages/'


def prepare(output_directory, source_rpms=None):
    output_directory = Path(output_directory)
    if source_rpms is not None or (output_directory / gnu.ARCHIVE_NAME).exists():
        return gnu.prepare_companion(source_rpms or output_directory, output_directory)
    with tempfile.TemporaryDirectory(prefix='specroad-source-rpms-') as name:
        originals = Path(name)
        for filename, (size, digest) in gnu.source_inventory(gnu.notices()).items():
            with urlopen(ORIGIN + filename, timeout=90) as response:
                with (originals / filename).open('xb') as destination:
                    gnu.copy_checked(response, destination, size, digest)
        return gnu.prepare_companion(originals, output_directory)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--output-directory', type=Path, required=True)
    parser.add_argument('--source-rpms', type=Path, help='reuse original files already on disk')
    args = parser.parse_args(argv)
    try:
        path = prepare(args.output_directory, args.source_rpms)
        gnu.verify_companion(path)
        print(path)
    except (OSError, ValueError, BadZipFile) as error:
        parser.exit(2, f'Source archive unavailable: {error}\n')


if __name__ == '__main__':
    main()
