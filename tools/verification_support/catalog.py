"""Developer verification: catalog responsibilities."""

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import stat
from .common import CatalogError, _hash, _strings, json_bytes, read_object, sha256


def _check_manifest(value, specification_sha256):
    """Validate executable data contracts, never wording, Markdown or layout."""
    required = {
        "test_case_format_version", "test_case_id", "requirement_id", "specification_sha256",
        "primary_verification_id", "implementation_status", "method", "fixture_ids",
        "preconditions", "steps", "oracle", "expected_diagnostics", "expected_exit_codes",
        "json_pointers", "required_environment", "resources", "evidence_kind", "test_ids", "open_items",
    }
    if not isinstance(value, dict) or not required <= value.keys():
        raise CatalogError("Missing required test binding")
    if type(value["test_case_format_version"]) is not int or value["test_case_format_version"] != 1:
        raise CatalogError("Unsupported test-case format")
    if "test_numbers" in value or "test_registry" in value:
        raise CatalogError("Unexpected register fields in an expanded case")
    case_id = value["test_case_id"]
    if not isinstance(case_id, str) or not re.fullmatch(r"SR-TC-[0-9]{4}", case_id):
        raise CatalogError("Invalid primary test-case identity")
    if value["requirement_id"] != case_id.replace("SR-TC-", "SR-REQ-"):
        raise CatalogError("Primary test and requirement numbers differ")
    if not _hash(specification_sha256) or value["specification_sha256"] != specification_sha256:
        raise CatalogError("Wrong specification binding")
    if not isinstance(value["primary_verification_id"], str) or not re.fullmatch(
            r"SR-VER-[0-9]{4}", value["primary_verification_id"]):
        raise CatalogError("Invalid primary verification identity")
    if value["implementation_status"] not in ("open", "partial", "implemented"):
        raise CatalogError("Unknown implementation status")
    if value["method"] not in ("automated_behavior", "pending", "manual_presentation"):
        raise CatalogError("Unknown verification method")
    for field in ("fixture_ids", "preconditions", "steps", "expected_diagnostics", "json_pointers",
                  "test_ids", "open_items"):
        if not _strings(value[field]):
            raise CatalogError("Invalid sequence field: " + field)
    if (not isinstance(value["oracle"], dict)
            or value["oracle"].get("kind") not in ("behavior", "pending", "manual_presentation")):
        raise CatalogError("Invalid behavior oracle")
    if (type(value["expected_exit_codes"]) is not list
            or any(type(code) is not int or not 0 <= code <= 255 for code in value["expected_exit_codes"])
            or len(set(value["expected_exit_codes"])) != len(value["expected_exit_codes"])):
        raise CatalogError("Invalid exit-code contract")
    if not isinstance(value["required_environment"], dict) or not isinstance(value["resources"], dict):
        raise CatalogError("Missing environment/resource contract")
    if value["evidence_kind"] not in ("specroad-dev-unittest-v1", "specroad-dev-pytest-v1"):
        raise CatalogError("Unknown developer evidence format")
    if value["oracle"]["kind"] != "behavior" and value["test_ids"]:
        raise CatalogError("Human presentation or pending oracles cannot have automated pass tests")
    if value["implementation_status"] == "open" and value["test_ids"]:
        raise CatalogError("An open case cannot pretend to have an executable implementation")
    if value["implementation_status"] != "open" and (
        not value["test_ids"] or not value["fixture_ids"] or not value["steps"]
        or not value["preconditions"] or value["method"] != "automated_behavior"
        or value["oracle"]["kind"] != "behavior"
    ):
        raise CatalogError("Implemented scope needs real behavior tests and fixtures")
    if value["implementation_status"] != "implemented" and not value["open_items"]:
        raise CatalogError("Incomplete requirements must declare their remaining work")
    if value["implementation_status"] == "implemented" and value["open_items"]:
        raise CatalogError("Open work cannot be declared implemented")
    for pointer in value["json_pointers"]:
        if not pointer.startswith("/"):
            raise CatalogError("Invalid JSON pointer")


def validate_manifest(value, specification_sha256):
    """Return a detached copy of a validated, expanded manifest."""
    _check_manifest(value, specification_sha256)
    return json.loads(json_bytes(value))


@dataclass(frozen=True, init=False)
class Case:
    """Immutable bindings shared by discovery, evidence, navigation and review."""

    _encoded: bytes
    manifest_sha256: str
    test_case_id: str
    requirement_id: str
    specification_sha256: str
    implementation_status: str
    evidence_kind: str
    test_ids: tuple[str, ...]

    def __init__(self, data, manifest_sha256, *, specification_sha256=None, registry_prefix=None):
        if not _hash(manifest_sha256):
            raise CatalogError("Invalid manifest hash")
        if specification_sha256 is None:
            specification_sha256 = data.get("specification_sha256")
        if registry_prefix is not None:
            data = _expand_case(data, specification_sha256, registry_prefix)
        _check_manifest(data, specification_sha256)
        if registry_prefix is not None:
            # Evidence binds the expansion. The catalog binds the stored bytes.
            manifest_sha256 = sha256(expanded_bytes(data))
        object.__setattr__(self, "manifest_sha256", manifest_sha256)
        for key in ("test_case_id", "requirement_id", "specification_sha256",
                    "implementation_status", "evidence_kind"):
            object.__setattr__(self, key, data[key])
        # Share the register's immutable strings. Keep nested data private and
        # retain the test_ids key's position in the canonical snapshot.
        object.__setattr__(self, "test_ids", tuple(data["test_ids"]))
        object.__setattr__(self, "_encoded", json_bytes(dict(data, test_ids=None)))

    @property
    def data(self):
        snapshot = json.loads(self._encoded)
        snapshot["test_ids"] = list(self.test_ids)
        return snapshot


@dataclass(frozen=True)
class Catalog:
    cases: tuple
    specification_sha256: str
    catalog_sha256: str
    complete: bool
    fixture_registry_sha256: str | None = None
    _encoded_policy: bytes = b"null"

    @property
    def automation_policy(self):
        return json.loads(self._encoded_policy)


def registry_binding(register, length):
    """Bind all registry metadata and a fixed ordered prefix, allowing future appends."""
    from ._apply_registry import validate_registry_shape

    try:
        validate_registry_shape(register)
    except (ValueError, TypeError) as error:
        raise CatalogError("Invalid numbering register") from error
    if (register["format_version"] != 2 or type(length) is not int
            or not 0 < length <= len(register["test_ids"])):
        raise CatalogError("Invalid register prefix")
    prefix = dict(register, test_ids=register["test_ids"][:length])
    return {"length": length, "sha256": sha256(json_bytes(prefix))}


def _numbered_prefix(directory, binding, spec):
    from plan_location import specification_file

    if type(binding) is not dict or set(binding) != {"length", "sha256"}:
        raise CatalogError("Missing or invalid register binding")
    if sha256(specification_file(directory.parent).read_bytes()) != spec:
        raise CatalogError("Stale catalog specification binding")
    register, _ = read_object(directory / "apply_test_numbers.json")
    length = binding["length"]
    if registry_binding(register, length) != binding:
        raise CatalogError("Wrong register identity or order")
    return register["test_ids"][:length]


def _expand_case(value, spec, prefix):
    if (type(value.get("test_case_format_version")) is not int
            or value["test_case_format_version"] != 2
            or "test_ids" in value or "specification_sha256" in value):
        raise CatalogError("Conflicting compact manifest fields")
    numbers = value.get("test_numbers")
    if (type(numbers) is not list
            or any(type(i) is not int or not 0 <= i < len(prefix) for i in numbers)
            or len(set(numbers)) != len(numbers)):
        raise CatalogError("Invalid stable test numbers")
    result = dict(value)
    result.pop("test_numbers")
    result.update(test_case_format_version=1, specification_sha256=spec,
                  test_ids=[prefix[i] for i in numbers])
    return result


def expanded_bytes(value):
    """Encode the effective manifest for review and v2 evidence."""
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2,
                       allow_nan=False) + "\n").encode("utf-8")


def load_catalog(directory):
    directory = Path(directory)
    if not stat.S_ISDIR(directory.lstat().st_mode):
        raise CatalogError("Catalog root must be a real directory")
    index, index_hash = read_object(directory / "catalog.json")
    version = index.get("catalog_format_version")
    if type(version) is not int or version not in (1, 2):
        raise CatalogError("Unsupported catalog version")
    if version == 1 and "test_registry" in index:
        raise CatalogError("Register binding requires catalog v2")
    spec = index.get("specification_sha256")
    ids = index.get("test_case_ids")
    if not _hash(spec) or not _strings(ids, nonempty=True) or type(index.get("complete")) is not bool:
        raise CatalogError("Invalid catalog identity or scope")
    prefix = _numbered_prefix(directory, index.get("test_registry"), spec) if version == 2 else None
    required_ids = index.get("required_test_case_ids", ids)
    if not _strings(required_ids, nonempty=True) or any(
        not re.fullmatch(r"SR-TC-[0-9]{4}", name) for name in required_ids
    ):
        raise CatalogError("Invalid required case inventory")
    if not set(ids) <= set(required_ids) or (index["complete"] and set(ids) != set(required_ids)):
        raise CatalogError("A complete catalog must contain every required primary case")
    fixtures, fixture_hash = read_object(directory / "fixtures.json")
    fixture_ids = fixtures.get("fixture_ids")
    if type(fixtures.get("fixture_format_version")) is not int or fixtures["fixture_format_version"] != 1 or not _strings(fixture_ids, nonempty=True):
        raise CatalogError("Invalid fixture registry")
    available_fixtures = set(fixture_ids)
    cases = []
    hashes = {"catalog.json": index_hash, "fixtures.json": fixture_hash}
    case_root = directory / "requirements"
    if not stat.S_ISDIR(case_root.lstat().st_mode):
        raise CatalogError("Requirement directory must not be linked")
    with os.scandir(case_root) as entries:
        actual_names = {entry.name for entry in entries}
    if actual_names != {case_id + ".json" for case_id in ids}:
        raise CatalogError("Requirement directory differs from the declared catalog")
    for case_id in ids:
        if not re.fullmatch(r"SR-TC-[0-9]{4}", case_id):
            raise CatalogError("Unsafe catalog entry")
        value, file_hash = read_object(case_root / (case_id + ".json"))
        case = Case(value, file_hash, specification_sha256=spec, registry_prefix=prefix)
        if case.test_case_id != case_id or not available_fixtures.issuperset(value["fixture_ids"]):
            raise CatalogError("Manifest identity or fixture registry mismatch")
        cases.append(case)
        hashes["requirements/" + case_id + ".json"] = file_hash
    return Catalog(tuple(cases), spec, sha256(json_bytes(hashes)), index["complete"],
                   fixture_hash, json_bytes(index.get("automation_policy")))


