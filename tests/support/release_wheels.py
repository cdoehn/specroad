"""Reconstruct pinned original wheels from losslessly deduplicated fixture bytes."""
from hashlib import sha256
import json
from language_packaging.inventory import LANGID, NUMPY


def materialize_wheels(fixtures, output):
    output.mkdir()
    data=json.loads((fixtures/'numpy-abi-supplement.json').read_bytes())
    sources={'base':(fixtures/data['base']['filename']).read_bytes(),
             'supplement':(fixtures/data['supplement']['filename']).read_bytes()}
    for key in sources:
        assert sha256(sources[key]).hexdigest()==data[key]['sha256']
    for row in [*NUMPY.values(),LANGID]:
        if row['filename'] in data['wheels']:
            recipe=data['wheels'][row['filename']];parts=[]
            for chunk in recipe['chunks']:
                raw=sources[chunk['source']][chunk['offset']:chunk['offset']+chunk['size']]
                assert len(raw)==chunk['size'] and sha256(raw).hexdigest()==chunk['sha256']
                parts.append(raw)
            raw=b''.join(parts)
        else:raw=(fixtures/row['filename']).read_bytes()
        # Independent pinned upstream inventory, not merely the fixture recipe.
        assert len(raw)==row['size'] and sha256(raw).hexdigest()==row['sha256']
        (output/row['filename']).write_bytes(raw)
    return output
