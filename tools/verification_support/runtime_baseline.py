"""One measured full run and a frozen, count-based Apply exclusion list."""
from hashlib import sha256
import lzma
import os
from pathlib import Path
import stat
import tempfile

from .ci_reference import _decode_report, _load_report
from .frozen_inputs import decode_xz
from .runtime_measurement import (
    RuntimeMeasurements, encoded, _hash, _identity, _timestamp, validate_imports, validate_measurement,
)


LEGACY_BASELINE = "verification/test_runtime_baseline.json"
BASELINE = LEGACY_BASELINE + ".xz"
MAX_BASELINE = 32 << 20


def make_baseline(measurement):
    value = validate_measurement(measurement)
    rows = sorted(({"test_id": row["test_id"], "nodeid": row["nodeid"],
                    "duration_ns": sum(row["phase_ns"].values())} for row in value["tests"]),
                  key=lambda row: row["test_id"])
    excluded = sorted(row["test_id"] for row in
        sorted(rows, key=lambda row: (-row["duration_ns"], row["test_id"]))[:len(rows) // 5])
    result = {"format_version": 1, "kind": "specroad-frozen-runtime-filter-v1",
            "measured_source_sha256": value["source_sha256"],
            "measurement_sha256": sha256(encoded(value)).hexdigest(),
            "measured_at": value["measured_at"], "workers": value["workers"],
            "exclude_numerator": 1, "exclude_denominator": 5,
            "tests": rows, "excluded_test_ids": excluded}

    if value.get("measurement_imports"):
        result.update(format_version=2, kind="specroad-frozen-runtime-filter-v2",
                      measurement_imports=value["measurement_imports"])
    return result


def validate_baseline(value):
    if type(value) is dict and value.get("format_version") == 2:
        ordinary = dict(value)
        imports = ordinary.pop("measurement_imports", None)
        if ordinary.get("kind") != "specroad-frozen-runtime-filter-v2":
            raise ValueError("Invalid historical baseline kind")
        ordinary.update(format_version=1, kind="specroad-frozen-runtime-filter-v1")
        validate_baseline(ordinary)
        validate_imports(imports, value["measured_source_sha256"], [r["test_id"] for r in value["tests"]])
        return value
    fields = {"format_version", "kind", "measured_source_sha256", "measurement_sha256",
              "measured_at", "workers", "exclude_numerator", "exclude_denominator",
              "tests", "excluded_test_ids"}
    if (type(value) is not dict or set(value) != fields
            or type(value["format_version"]) is not int or value["format_version"] != 1
            or value["kind"] != "specroad-frozen-runtime-filter-v1"
            or not _hash(value["measured_source_sha256"]) or not _hash(value["measurement_sha256"])
            or not _timestamp(value["measured_at"])
            or type(value["workers"]) is not int or value["workers"] < 1
            or type(value["exclude_numerator"]) is not int or value["exclude_numerator"] != 1
            or type(value["exclude_denominator"]) is not int or value["exclude_denominator"] != 5
            or type(value["tests"]) is not list or not value["tests"]
            or type(value["excluded_test_ids"]) is not list):
        raise ValueError("Invalid frozen runtime baseline")
    identities, nodes = set(), set()
    for row in value["tests"]:
        if (type(row) is not dict or set(row) != {"test_id", "nodeid", "duration_ns"}
                or not _identity(row["test_id"]) or not _identity(row["nodeid"])
                or row["test_id"] in identities or row["nodeid"] in nodes
                or type(row["duration_ns"]) is not int or row["duration_ns"] < 0):
            raise ValueError("Invalid frozen test duration")
        identities.add(row["test_id"]); nodes.add(row["nodeid"])
    expected = sorted(row["test_id"] for row in sorted(value["tests"],
        key=lambda row: (-row["duration_ns"], row["test_id"]))[:len(value["tests"]) // 5])
    if value["excluded_test_ids"] != expected:
        raise ValueError("Exclusions differ from the measured slowest fifth")
    return value


def _baseline_path(root):
    """Allow an older checkout or a packed one, never competing inputs."""
    found = None
    for name in (BASELINE, LEGACY_BASELINE):
        path = Path(root) / name
        try:
            path.lstat()  # A dangling link is a supplied input.
        except FileNotFoundError:
            continue
        if found is not None:
            raise ValueError("Ambiguous timing baseline")
        found = path
    return found


def _baseline_bytes(path):
    meta = path.lstat()
    if (not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1
            or any(parent.is_symlink() for parent in path.parents)):
        raise ValueError("Timing baseline must be a regular, unlinked file")
    if meta.st_size > MAX_BASELINE:
        raise ValueError("Oversized timing baseline")
    with path.open("rb") as stream:
        data = stream.read(meta.st_size + 1)
    if len(data) != meta.st_size:
        raise ValueError("Timing baseline changed while reading")
    return data


def load_baseline(root):
    """Bind the original JSON bytes, independently of the storage format."""
    path = _baseline_path(root)
    if path is None:
        return None
    source = _baseline_bytes(path)
    raw = decode_xz(source, MAX_BASELINE) if path.suffix == ".xz" else source
    value = validate_baseline(_decode_report(raw.decode("utf-8")))
    if _baseline_path(root) != path or _baseline_bytes(path) != source:
        raise ValueError("Timing baseline changed while reading")
    return sha256(raw).hexdigest(), value


def filter_partition(selected, baseline):
    if baseline is None:
        return dict(selected), None
    digest, value = baseline
    validate_baseline(value)
    if not _hash(digest):
        raise ValueError("Invalid timing baseline byte binding")
    excluded = set(value["excluded_test_ids"])
    retained = {n: i for n, i in selected.items() if i not in excluded}
    if not retained:
        raise ValueError("A completely excluded Apply group cannot claim a pass")
    receipt = {"format_version": 1, "baseline_sha256": digest,
               "measured_tests": len(value["tests"]),
               "baseline_excluded_tests": len(excluded),
               "partition_tests": len(selected),
               "excluded_test_ids": sorted(set(selected.values()) & excluded)}
    return retained, receipt


def freeze(measurement_path, root):
    """Explicit one-time publication; never overwrite or silently recalibrate."""
    path = Path(root) / BASELINE
    if not stat.S_ISDIR(path.parent.lstat().st_mode) or any(p.is_symlink() for p in path.parents):
        raise ValueError("Baseline directory must be a real directory")
    existing = _baseline_path(root)
    if existing is not None:
        raise FileExistsError(existing)
    value = make_baseline(_load_report(Path(measurement_path)))
    raw = encoded(value)
    if len(raw) > MAX_BASELINE:
        raise ValueError("Oversized timing baseline")
    packed = lzma.compress(raw, format=lzma.FORMAT_XZ, preset=3)
    if len(packed) > MAX_BASELINE:
        raise ValueError("Oversized timing baseline")
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".runtime-baseline-",
                                     delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(packed)
            stream.flush()
            os.fsync(stream.fileno())
            os.chmod(temporary, 0o644)
            if os.path.lexists(Path(root) / LEGACY_BASELINE):
                raise FileExistsError(LEGACY_BASELINE)
            os.link(temporary, path)
        finally:
            temporary.unlink()
    return value
