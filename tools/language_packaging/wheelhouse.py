"""Reconstruct the original pinned public wheels from the checked-in release inputs."""
from hashlib import sha256
import json
from pathlib import Path

from .inventory import LANGID, NUMPY
from .wheels import regular_bytes


# Relative to the selected source checkout, including isolated release builds.
WHEEL_INPUTS = Path('tools/distribution_assets/language_wheels')


def checked(raw, expected):
    if sha256(raw).hexdigest() != expected:
        raise ValueError('Original wheel input SHA-256 differs')
    return raw


def materialize_wheels(fixtures, output):
    fixtures, output = Path(fixtures), Path(output)
    recipe = json.loads(regular_bytes(fixtures / 'numpy-abi-supplement.json'))
    sources = {}
    for key, name in (('base', NUMPY['3.14']['filename']),
                      ('supplement', 'numpy-abi-supplement.bin')):
        if recipe[key]['filename'] != name:
            raise ValueError('Unexpected wheel reconstruction source')
        sources[key] = checked(regular_bytes(fixtures / name), recipe[key]['sha256'])
    output.mkdir()
    for row in [*NUMPY.values(), LANGID]:
        name = row['filename']
        if name in recipe['wheels']:
            parts = []
            for chunk in recipe['wheels'][name]['chunks']:
                offset, size = chunk['offset'], chunk['size']
                part = sources[chunk['source']][offset:offset + size]
                if offset < 0 or size <= 0 or len(part) != size:
                    raise ValueError('Invalid original wheel extent')
                parts.append(checked(part, chunk['sha256']))
            raw = b''.join(parts)
        else:
            raw = regular_bytes(fixtures / name)
        if len(raw) != row['size']:
            raise ValueError('Original wheel size differs')
        (output / name).write_bytes(checked(raw, row['sha256']))
    return output
