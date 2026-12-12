"""Byte parity with the original scope algorithm, through model and CLI entry points."""
import io
import json
from contextlib import nullcontext
from unittest.mock import patch

import pytest

from specroad.changes._target_checks import _empty_target_gates
from specroad.cli import main
from specroad.cli.results import serialize_result
from specroad.model.canonical import canonical_json_bytes
from specroad.model.errors import ModelError
from specroad.model.paths import artifact_path
from specroad.validation import (GateContext, GateDependencies, ModelGate, assess_validation,
                                 validate_model, validation_command_result)
from support.acceptance_cli import project
from support.domain import approved_value
from support.git_objects import GitFixture
from support.model_validation import artifact, doc, edge, profile
from support.reference_dependency_scope import reference_discovery


def compare(run):
    with reference_discovery():
        expected = run()
    actual = run()
    assert actual == expected
    return actual


def envelope(report):
    result = validation_command_result("fixture.validate", assess_validation(report, strict=True))
    return serialize_result(result).encode("utf-8"), result.exit_code


def records():
    values = [artifact(number=i) for i in range(4)]
    values[0] = approved_value("goal", id=values[0]["id"])
    values[1]["relations"] = [edge(values[2])]
    return values


def observe_hooks(name, declare, trace):
    def discover(context):
        trace.append((name, context.phase, context.subjects))
        return declare(context)

    def check(context):
        trace.append((name, context.phase, context.subjects))
        return context.result()
    return ModelGate(name, "1", discover, check)


@pytest.mark.parametrize("global_gate,indices,expected", [
    (True, None, (0, 1, 2, 3)), (True, (3,), (0, 1, 2, 3)), (True, (), ()),
    (False, None, (0, 1, 2, 3)), (False, (0, 1, 2, 3), (0, 1, 2, 3)),
    (False, (2,), (1, 2, 3)), (False, (0,), (0,)), (False, (0, 3), (0, 1, 2, 3)),
    (False, (), ()),
], ids=("global-full", "global-outside-subject", "global-empty", "sparse-full",
        "sparse-all-seeds", "sparse-transitive", "sparse-isolated", "sparse-multiple", "sparse-empty"))
def test_report_and_hook_subjects_for_full_partial_and_empty_seeds(global_gate, indices, expected):
    values = records()
    documents = tuple(map(doc, values))
    ids = [row["id"] for row in values]
    selected = None if indices is None else tuple(ids[i] for i in indices)
    settings = profile()

    def run():
        trace = []
        def individual(context):
            rows = {source: [] for source in context.subjects}
            rows[ids[3]] = [ids[1], ids[3]]
            return context.dependency_result(rows)
        gates = [observe_hooks("extension:individual", individual, trace)]
        if global_gate:
            gates.append(observe_hooks("lifecycle", lambda c: c.all_model_dependencies(), trace))
        report = validate_model(documents, profile=settings, selected_ids=selected, gates=gates,
                                allow_empty_selection=True)
        return envelope(report), report.data["checked_ids"], trace
    _, checked, trace = compare(run)
    assert checked == [ids[i] for i in expected]
    assert ("extension:individual", "dependencies", tuple(ids)) in trace
    if global_gate:
        assert ("lifecycle", "dependencies", (ids[0],)) in trace
    if checked:
        assert ("extension:individual", "check", tuple(checked)) in trace


@pytest.mark.parametrize("selection", ["all", "partial", "empty"])
def test_later_invalid_providers_keep_their_diagnostics_after_global_scope(selection):
    values = records()
    documents = tuple(map(doc, values))
    settings = profile()
    identity = values[-1]["id"]
    selected = {"all": None, "partial": (identity,), "empty": ()}[selection]

    def run():
        trace = []
        def wrong_binding(context):
            return GateContext._create(context.source_records, documents, settings, context.subjects,
                ModelGate(context.gate_id, context.version, lambda c: None, lambda c: None),
                context.phase, "1" * 64).all_model_dependencies()
        def raises(context):
            raise RuntimeError("unavailable provider")
        declarations = (
            ("a-global", lambda c: c.all_model_dependencies()),
            ("b-incomplete", lambda c: c.dependency_result({})),
            ("c-extra", lambda c: c.dependency_result({i: [] for i in (*c.subjects, "absent")})),
            ("d-unknown-target", lambda c: c.dependency_result({i: ["absent"] for i in c.subjects})),
            ("e-stale", wrong_binding), ("f-invalid-type", lambda c: {}),
            ("g-raises", raises), ("h-last", lambda c: c.all_model_dependencies()),
        )
        gates = [observe_hooks("extension:" + name, declare, trace) for name, declare in declarations]
        report = validate_model(documents, profile=settings, selected_ids=selected,
                                gates=gates, allow_empty_selection=True)
        scope = next(stage for stage in report.data["stages"] if stage["stage"] == "scope")
        return envelope(report), [d["reason"] for d in scope["diagnostics"]], trace
    (_, code), reasons, trace = compare(run)
    incomplete = "validation_gate_dependencies_unbound_or_incomplete"
    assert code == 4
    assert reasons == [incomplete, incomplete, "validation_gate_dependency_missing",
                       incomplete, incomplete, "validation_gate_discovery_failed"]
    assert len(trace) == 8 and all(phase == "dependencies" for _, phase, _ in trace)
    assert trace[-1][0] == "extension:h-last"


def test_invalid_and_empty_models_or_selections_keep_their_outcomes():
    settings = profile()
    documents = (doc(artifact()),)
    for docs, selected in (((), None), ((), ()), (documents, ("absent",))):
        compare(lambda: envelope(validate_model(docs, profile=settings, selected_ids=selected,
                                                 allow_empty_selection=True)))
    for mode in (reference_discovery, nullcontext):
        with mode(), pytest.raises(ModelError, match="empty_validation_selection"):
            validate_model(documents, profile=settings, selected_ids=())


def test_empty_target_runs_applicable_command_checks_and_rejects_spurious_sources():
    settings = profile()
    def run():
        trace = []
        gates = (observe_hooks("extension:empty", lambda c: c.all_model_dependencies(), trace),
                 observe_hooks("extension:extra", lambda c: c.dependency_result({"absent": []}), trace))
        report = validate_model((), profile=settings, gates=gates)
        result = _empty_target_gates(report, gates, settings)
        return envelope(result), [(s["stage"], s["status"], s["diagnostics"])
                for s in result.data["stages"] if s["stage"].startswith("extension:")], trace
    (_, code), stages, trace = compare(run)
    assert code != 0
    assert stages[0] == ("extension:empty", "passed", [])
    assert stages[1][2][0]["reason"] == "validation_gate_dependencies_unbound_or_incomplete"
    assert [row[1] for row in trace] == ["dependencies", "check", "dependencies"]


def test_compact_contract_preserves_detached_legacy_view_without_expansion_in_core():
    values = records()
    ids = tuple(row["id"] for row in values)
    declarations = []
    def capture(context):
        declared = context.all_model_dependencies()
        declarations.append(declared)
        return declared
    gate = ModelGate("lifecycle", "1", capture, lambda c: c.result())
    def forbidden(_):
        pytest.fail("the production consumer expanded the compact declaration")
    with patch.object(GateDependencies, "by_artifact", property(forbidden)):
        report = validate_model(tuple(map(doc, values)), profile=profile(), selected_ids=(ids[-1],), gates=(gate,))
    assert report.data["checked_ids"] == list(ids)
    observed, = declarations
    legacy = observed.by_artifact
    assert legacy == {ids[0]: list(ids)}
    legacy[ids[0]].clear()
    assert observed.by_artifact == {ids[0]: list(ids)}


@pytest.mark.parametrize("name", ["validate", "lint"])
def test_cli_json_and_exit_code_for_full_and_changed_selection(tmp_path, name):
    root = tmp_path / "project"
    git = GitFixture(root)
    model = project(root)
    commit = git.commit(dict(model.source_files))
    goal = next(a for a in model.artifacts if a["artifact_type"] == "goal")
    def check(options):
        def run():
            out, err = io.StringIO(), io.StringIO()
            status = main([name, "--project", str(root), "--format", "json", *options], stdout=out, stderr=err)
            return status, out.getvalue().encode("utf-8"), err.getvalue().encode("utf-8")
        status, stdout, stderr = compare(run)
        assert status == 0 and not stderr
        return json.loads(stdout)
    check([])
    options = ["--changed-only", "--against", commit]
    field = "summary" if name == "validate" else "result"
    assert check(options)[field]["changed_selection"]["changed_ids"] == []
    goal["statement"] = "Read the revised native statement."
    (root / artifact_path("goal", goal["id"], "SR")).write_bytes(canonical_json_bytes(goal))
    assert check(options)[field]["changed_selection"]["changed_ids"] == [goal["id"]]


def test_changed_lint_validates_declarations_for_empty_and_complete_seeds(tmp_path, monkeypatch):
    from specroad.cli.changed_selection import lint_dependency_scope
    from specroad.validation import production

    model = project(tmp_path / "model")
    ids = tuple(sorted(row["id"] for row in model.artifacts))
    monkeypatch.setattr(production, "profile_applies", lambda profile_data, row: True)
    def discover(context):
        return context.dependency_result({i: ["absent"] for i in context.subjects})
    gate = ModelGate("profile_lint", "1", discover, lambda c: c.result())
    monkeypatch.setattr(production, "production_gates", lambda resources, profile: (gate,))
    for selected in ((), ids[:1], ids):
        def run():
            with pytest.raises(ModelError) as error:
                lint_dependency_scope(model, selected)
            return error.value.reason
        assert compare(run) == "validation_gate_dependency_missing"


def test_whole_model_declarations_bind_the_exact_source_and_target_sets():
    from specroad.graph.relations import SourceRelations
    from specroad.validation.dependency_scope import DependencyScope

    docs = tuple(map(doc, records()))
    sources = tuple(SourceRelations(item.content, path=item.path) for item in docs)
    ids = tuple(row.identity.id for row in sources)
    gate = ModelGate("extension:binding", "1", lambda c: c.all_model_dependencies(), lambda c: c.result())
    def context(rows, subjects):
        return GateContext._create(rows, docs, None, subjects, gate, "dependencies", "a" * 64)
    valid = context(sources, ids[:1])
    declared = valid.all_model_dependencies()
    with pytest.raises(ModelError, match="unbound_or_incomplete"):
        context(sources, ids[:2]).dependency_targets(declared)
    with pytest.raises(ModelError, match="dependency_missing"):
        context(sources[:-1], ids[:1]).dependency_targets(declared)
    with pytest.raises(ModelError, match="unbound_or_incomplete"):
        valid.dependency_targets(context(sources[:-1], ids[:1]).all_model_dependencies())
    assert context(tuple(reversed(sources)), ids[:1]).dependency_targets(declared) is None
    empty_sources = context(sources, ())
    scope = DependencyScope(set(ids), ids[:1])
    scope.add_dependencies((), empty_sources.dependency_targets(empty_sources.all_model_dependencies()))
    assert scope.reached() == set(ids[:1])
