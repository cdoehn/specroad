"""Read the reference export once per worker. Only loose-input tests need files."""
from functools import lru_cache
import gzip
from pathlib import Path
from types import MappingProxyType

from analyzer_benchmark.frozen import REFERENCE, read_frozen
from analyzer_benchmark.records import load

ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def reference():
    return MappingProxyType(read_frozen(ROOT, only=REFERENCE)[REFERENCE])


def loose_reference(destination):
    """Build a separate, mutable legacy measurement from verified records."""
    source = reference()
    records = load(source)
    destination.mkdir(parents=True)
    (destination / 'receipt.json').write_bytes(source['receipt.json'])
    for name, raw in records.items():
        path = destination / (name + '.gz')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(gzip.compress(raw, compresslevel=1, mtime=0))
    return destination
