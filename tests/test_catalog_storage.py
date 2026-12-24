"""Behavior of the numbered development catalog and its evidence bindings."""
from hashlib import sha256
import json
from uuid import uuid4

import pytest

from plan_location import SPEC_PATH
from support.catalog_project import LEGACY_ID, NATIVE_IDS, effects, execute, make_catalog_project, manifest
from verification_support.acceptance_evidence import selected_run_status
from verification_support.catalog import load_catalog, registry_binding
from verification_support.catalog_contract import collection_contract
from verification_support.common import CatalogError
from verification_support.evidence import case_evidence, current_evidence_status
from verification_support.identity import source_identity


CASE = "requirements/SR-TC-0001.json"
REGISTER = "apply_test_numbers.json"


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def numbered(data, names):
    register = dict(format_version=2, anchor_commit="b" * 40, rotation_anchor_commit="c" * 40,
                    partition_count=3, test_ids=names)
    digest = sha256(json.dumps(register, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    index = dict(catalog_format_version=2, complete=True, test_case_ids=[data["test_case_id"]],
                 specification_sha256=data["specification_sha256"],
                 test_registry={"length": len(names), "sha256": digest})
    case = dict(data, test_case_format_version=2)
    del case["specification_sha256"]
    case["test_numbers"] = [names.index(name) for name in case.pop("test_ids")]
    return {"catalog.json": index, REGISTER: register, CASE: case,
            "fixtures.json": {"fixture_format_version": 1, "fixture_ids": ["temporary-v1"]}}


def store(directory, inputs):
    for name, value in inputs.items():
        path = directory / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encoded(value))


@pytest.fixture
def sample(tmp_path):
    spec = tmp_path / SPEC_PATH
    spec.parent.mkdir(parents=True)
    spec.write_bytes(b"fixture input")
    original = manifest(test_ids=[LEGACY_ID, NATIVE_IDS[1]])
    original.update(specification_sha256=sha256(spec.read_bytes()).hexdigest(),
                    extra={"origin": "Prüfung", "revision": 3})
    return tmp_path / "verification", original, numbered(original, [NATIVE_IDS[1], "retired", LEGACY_ID])


def test_expansion_preserves_order_case_identity_and_actual_collection_scope(sample):
    root, data, files = sample
    files["catalog.json"]["automation_policy"] = {"excluded": ["manual"]}
    store(root, files)
    catalog = load_catalog(root)
    catalog.automation_policy["excluded"].clear()
    assert catalog.automation_policy == {"excluded": ["manual"]}
    assert catalog.fixture_registry_sha256 == sha256((root / "fixtures.json").read_bytes()).hexdigest()
    case, = catalog.cases
    assert case.data == data
    exposed = case.data
    exposed["test_ids"].reverse()
    exposed["fixture_ids"].clear()
    assert case.data == data
    assert case.manifest_sha256 == sha256(encoded(data)).hexdigest()
    pairs = [("one", LEGACY_ID), ("two", NATIVE_IDS[1])]
    assert not collection_contract(catalog, pairs)["errors"]
    missing = collection_contract(catalog, pairs[:1])
    assert missing["missing_test_ids"] == {"SR-TC-0001": [NATIVE_IDS[1]]}

    # The raw storage binding must still change on a formatting-only edit.
    path = root / CASE
    path.write_bytes(path.read_bytes() + b" ")
    changed = load_catalog(root)
    assert changed.cases == catalog.cases and changed.catalog_sha256 != catalog.catalog_sha256

    # Legacy input retains its original byte digest without any register.
    index = dict(files["catalog.json"], catalog_format_version=1)
    del index["test_registry"]
    (root / REGISTER).unlink()
    store(root, {"catalog.json": index, CASE: data})
    legacy = load_catalog(root)
    assert legacy.cases == catalog.cases and legacy.catalog_sha256 != catalog.catalog_sha256
    path.write_bytes(encoded(data) + b" ")
    assert load_catalog(root).cases[0].manifest_sha256 == sha256(encoded(data) + b" ").hexdigest()


def test_only_bound_numbers_are_usable_after_an_append(sample):
    root, data, files = sample
    store(root, files)
    before = load_catalog(root)
    register = files[REGISTER]
    register["test_ids"].append(NATIVE_IDS[0])
    store(root, files)
    assert load_catalog(root) == before
    files[CASE]["test_numbers"] = [3]
    store(root, files)
    with pytest.raises(CatalogError):
        load_catalog(root)
    files["catalog.json"]["test_registry"] = registry_binding(register, 4)
    store(root, files)
    after = load_catalog(root)
    assert after.cases[0].data == dict(data, test_ids=[NATIVE_IDS[0]])
    assert after.cases[0].manifest_sha256 != before.cases[0].manifest_sha256


@pytest.mark.parametrize("numbers", [None, "0", [], [-1], [3], [0, 0], [False], [1.0], ["1"], [[]]])
def test_invalid_numbers_cannot_hide_or_select_a_test(sample, numbers):
    root, _, files = sample
    files[CASE]["test_numbers"] = numbers
    store(root, files)
    with pytest.raises(CatalogError):
        load_catalog(root)


@pytest.mark.parametrize("fault", [
    "reordered", "foreign", "rotation", "short", "duplicate_tail", "invalid_tail",
    "missing_binding", "bad_hash", "bad_length", "bool_length", "extra_key",
    "old_index", "old_case", "inline_names", "inline_digest", "inline_binding",
    "stale_spec", "bad_oracle", "unknown_fixture",
])
def test_unbound_or_mixed_inputs_are_rejected(sample, fault):
    root, data, files = sample
    register, case, index = files[REGISTER], files[CASE], files["catalog.json"]
    binding = index["test_registry"]
    if fault == "reordered":
        register["test_ids"].reverse()
    elif fault == "foreign":
        register["anchor_commit"] = "d" * 40
    elif fault == "rotation":
        register["rotation_anchor_commit"] = "d" * 40
    elif fault == "short":
        register["test_ids"].pop()
    elif fault == "duplicate_tail":
        register["test_ids"].append(LEGACY_ID)
    elif fault == "invalid_tail":
        register["test_ids"].append(None)
    elif fault == "missing_binding":
        del index["test_registry"]
    elif fault == "bad_hash":
        binding["sha256"] = "a" * 64
    elif fault == "bad_length":
        binding["length"] = 2
    elif fault == "bool_length":
        binding["length"] = True
    elif fault == "extra_key":
        binding["path"] = "other.json"
    elif fault == "old_index":
        index["catalog_format_version"] = 1
    elif fault == "old_case":
        files[CASE] = data
    elif fault == "inline_names":
        case["test_ids"] = data["test_ids"]
    elif fault == "inline_digest":
        case["specification_sha256"] = data["specification_sha256"]
    elif fault == "inline_binding":
        case["test_registry"] = binding
    elif fault == "stale_spec":
        index["specification_sha256"] = "d" * 64
    elif fault == "bad_oracle":
        case["oracle"] = {"kind": "pending"}
    elif fault == "unknown_fixture":
        case["fixture_ids"] = ["foreign"]
    store(root, files)
    with pytest.raises(CatalogError):
        load_catalog(root)


def test_missing_linked_and_duplicate_key_registers_are_invalid(sample):
    root, _, files = sample
    raw = encoded(files.pop(REGISTER))
    store(root, files)
    path, other = root / REGISTER, root / "other.json"
    with pytest.raises(FileNotFoundError):
        load_catalog(root)
    other.write_bytes(raw)
    path.symlink_to(other)
    with pytest.raises(CatalogError):
        load_catalog(root)
    path.unlink()
    path.write_bytes(b'{"test_ids":[],' + raw[1:])
    with pytest.raises(CatalogError):
        load_catalog(root)


@pytest.mark.parametrize("suffix", [[], ["different"]], ids=["truncated", "replaced"])
def test_unused_prefix_positions_are_still_bound(sample, suffix):
    root, data, _ = sample
    files = numbered(data, [*data["test_ids"], "retired"])
    store(root, files)
    assert load_catalog(root).cases[0].data == data
    # Every reference still resolves, but the committed prefix has changed.
    files[REGISTER]["test_ids"][2:] = suffix
    store(root, files)
    with pytest.raises(CatalogError):
        load_catalog(root)


@pytest.fixture
def binding():
    return dict(run_id=str(uuid4()), tool_build_sha256="b" * 64,
                platform_sha256="c" * 64, configuration_sha256="d" * 64)


@pytest.mark.parametrize("edit", ["order", "oracle", "specification"])
def test_valid_edits_retire_prior_case_evidence(sample, binding, edit):
    root, data, files = sample
    store(root, files)
    original, = load_catalog(root).cases
    evidence = case_evidence(original, binding, dict.fromkeys(data["test_ids"], "passed"))
    assert current_evidence_status(original, binding, evidence) == "passed"

    if edit == "order":
        files[CASE]["test_numbers"].reverse()
    elif edit == "oracle":
        files[CASE]["oracle"]["contract"] = "also preserve the original length"
    else:
        spec = root.parent / SPEC_PATH
        spec.write_bytes(b"revised specification")
        with pytest.raises(CatalogError):
            load_catalog(root)
        files["catalog.json"]["specification_sha256"] = sha256(spec.read_bytes()).hexdigest()
    store(root, files)
    revised, = load_catalog(root).cases
    assert set(revised.data["test_ids"]) == set(data["test_ids"])
    assert revised.manifest_sha256 != original.manifest_sha256
    assert current_evidence_status(revised, binding, evidence) == "stale"


def test_empty_manual_case_stays_open_alongside_an_automated_case(sample, binding):
    root, data, files = sample
    manual = dict(files[CASE], test_case_id="SR-TC-0002", requirement_id="SR-REQ-0002",
                  primary_verification_id="SR-VER-0002", test_numbers=[], implementation_status="open",
                  method="manual_presentation", oracle={"kind": "manual_presentation"},
                  open_items=["review required"], not_automated_by_user_policy="TD-001")
    files["requirements/SR-TC-0002.json"] = manual
    files["catalog.json"]["test_case_ids"].insert(0, manual["test_case_id"])
    store(root, files)
    catalog = load_catalog(root)
    review, automatic = catalog.cases
    assert review.data["test_ids"] == [] and review.data["not_automated_by_user_policy"] == "TD-001"
    assert automatic.data == data
    pairs = [("one", LEGACY_ID), ("two", NATIVE_IDS[1])]
    assert not collection_contract(catalog, pairs)["errors"]
    outcomes = dict.fromkeys(data["test_ids"], "passed")
    assert case_evidence(review, binding, outcomes)["status"] == "open"
    assert case_evidence(automatic, binding, outcomes)["status"] == "passed"
    manual["test_numbers"] = [0]
    store(root, files)
    with pytest.raises(CatalogError):
        load_catalog(root)


def test_review_and_native_run_use_the_same_expanded_case(tmp_path):
    root = make_catalog_project(tmp_path)
    directory = root / "verification"
    data = json.loads((directory / CASE).read_bytes())
    (directory / CASE).write_bytes(encoded(data))
    previous = load_catalog(directory)
    args = ["--case", data["test_case_id"]]
    legacy = execute(root, "index_repository.py", args)
    assert legacy.returncode == 0 and json.loads(legacy.stdout) == data
    assert legacy.stdout == (directory / CASE).read_bytes()

    files = numbered(data, [LEGACY_ID, *reversed(NATIVE_IDS)])
    store(directory, files)
    review = execute(root, "index_repository.py", args)
    assert review.returncode == 0 and review.stdout == legacy.stdout
    assert not effects(root)
    output = root / "build/evidence.json"
    run = execute(root, "run_tests.py", ["--workers", "2", "--evidence", str(output)])
    assert run.returncode == 0, run.stderr
    report = json.loads(output.read_bytes())
    assert report["suite_passed"] and report["tests_run"] == 4 and not report["release_approved"]
    case, = report["cases"]
    assert case["manifest_sha256"] == sha256(review.stdout).hexdigest()
    assert case["specification_sha256"] == data["specification_sha256"]
    assert case["test_outcomes"] == {name: "passed" for name in data["test_ids"]}
    assert case["status"] == "partial"

    current = load_catalog(directory)
    assert previous.cases == current.cases and previous.catalog_sha256 != current.catalog_sha256
    binding = {k: report[k] for k in ("run_id", "tool_build_sha256", "platform_sha256", "configuration_sha256")}
    source = source_identity(root)
    collection = {"nodeid_to_test_id": report["observation"]["nodeid_to_test_id"]}
    status, outcomes = selected_run_status(current, collection, source, binding, report)
    assert status == "current" and outcomes == {data["test_case_id"]: "partial"}
    # Isolate the catalog digest, then the source digest of an unbound append.
    assert selected_run_status(previous, collection, source, binding, report) == ("stale", {})
    files[REGISTER]["test_ids"].append("future")
    store(directory, files)
    assert load_catalog(directory) == current
    assert selected_run_status(current, collection, source_identity(root), binding, report) == ("stale", {})

    files[REGISTER]["test_ids"].reverse()
    store(directory, files)
    blocked = execute(root, "index_repository.py", args)
    assert blocked.returncode != 0 and not blocked.stdout
