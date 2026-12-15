"""Small native models compare the indexed paths with the previous scans."""
from contextlib import contextmanager
import json
from unittest.mock import patch

import pytest

from specroad.authoring.project_sources import AuthoringSources, InspectionChanged
from specroad.graph.relations import Relation, SourceRelations
from specroad.migration import model_inputs
from specroad.model.canonical import canonical_json_bytes
from specroad.model.errors import ModelError
from specroad.model.identity_values import artifact_identity
from specroad.model.paths import artifact_path
from specroad.model.relation_identity import relation_identity
from specroad.qualification import project
from specroad.storage.json_syntax import parse_json_object
from specroad.storage.language_packages import load_bundled_package
from specroad.validation import GateContext, ModelGate, core, production, validate_model
from support.acceptance_cli import project as write_project
from support.core_lint import requirement_graph
from support.git_objects import GitFixture
from support.model import put
from support.model_validation import artifact, doc, edge, no_dependencies, profile, title_gate
from support.native_plan_authoring import setup as plan_project
from support.read_only import no_write_attempts
from support.reference_project import records, write
from support.relations import edge as relation
from test_document_reference_pass import invoke
from test_evidence_jobs import _sample
from test_production_validation_right import data_for, report, stage
from test_validation_dependency_scope import envelope


class _ScannedProject:
    """Read each specialist's inputs independently, in native source order."""
    def __init__(self, model):
        self.model = model

    @property
    def records(self):
        return model_inputs.records(self.model)

    @property
    def state(self):
        return {v['id']: v for v in self.model.artifacts}

    @property
    def documents(self):
        return {parse_json_object(d.content)['id']: d for d in self.model.documents}

    @property
    def native(self):
        return {key: d for key, d in self.documents.items() if not model_inputs.is_original(self.model, d)}

    def native_documents(self, kind):
        return (d for d in self.native.values() if parse_json_object(d.content)['artifact_type'] == kind)


def _scan_artifact(context, identity):
    for key, raw in context._records:
        if key == identity:
            return parse_json_object(raw)
    raise ModelError('validation_context_artifact_missing')


def _scan_subjects(sources, names, applies):
    class Subjects:
        def __getitem__(self, name):
            return tuple(r.identity.id for r in sources.records if applies(name, r.data))
    return Subjects()


def _scan_requirements(sources, checked):
    for r in sources:
        value = r.data
        if (r.identity.id in checked and value['artifact_type'] == 'requirement'
                and value['maturity'] in ('in_review', 'approved')):
            yield r, value


@contextmanager
def _scans():
    with (patch.object(project, 'ProjectInputs', _ScannedProject),
          patch.object(GateContext, 'artifact', _scan_artifact),
          patch.object(core, '_gate_subjects', _scan_subjects),
          patch.object(production, '_formal_candidates', _scan_requirements)):
        yield


def _compare(call):
    with _scans():
        expected = call()
    actual = call()
    assert actual == expected
    return actual


@pytest.mark.parametrize('selected', [False, True], ids=['complete', 'outside_dependencies'])
def test_cli_native_reports_and_exit_codes(tmp_path, selected):
    values = records(1) if selected else [*records(0)[:2], *_sample()]
    if selected:
        values[-1]['language'] = 'qzz'
    write(tmp_path, values)
    args = ['validate', '--project', str(tmp_path), '--strict', '--format', 'json']
    if selected:
        args.insert(1, values[-1]['id'])
    with no_write_attempts():
        status, out, err = _compare(lambda: invoke(args))
    assert json.loads(out)['result']['checked_ids'] == sorted(v['id'] for v in values)
    if selected:
        assert status != 0 and b'unverified_registry' in out
    else:
        assert status == 0 and not err


def test_cli_git_empty_and_changed_scope(tmp_path):
    root = tmp_path / 'project'
    git = GitFixture(root)
    model = write_project(root)
    commit = git.commit(dict(model.source_files))
    args = ['validate', '--project', str(root), '--changed-only', '--against', commit, '--format', 'json']
    goal = next(a for a in model.artifacts if a['artifact_type'] == 'goal')
    for expected in ([], [goal['id']]):
        if expected:
            goal['statement'] = 'Read the updated goal.'
            (root / artifact_path('goal', goal['id'], 'SR')).write_bytes(canonical_json_bytes(goal))
        status, out, err = _compare(lambda: invoke(args))
        assert status == 0 and not err
        assert json.loads(out)['summary']['changed_selection']['changed_ids'] == expected


def test_package_paths_keep_plan_carrier_separate_and_recheck_original_bytes(tmp_path):
    root = plan_project(tmp_path / 'project', bundled=False)
    for code in ('en', 'de'):
        put(root, 'profiles/language-data/packages/' + code + '.json',
            load_bundled_package(code + '@1.0.0').source_bytes)
    sources = AuthoringSources(root)
    expected = tuple(p for p in sources.snapshot.raw if p not in sources.model.source_files)
    assert sources.packages == expected and len(expected) == 2
    assert all(p.startswith('profiles/language-data/packages/') for p in expected)
    path = root / expected[0]
    path.write_bytes(path.read_bytes() + b'\n')
    with pytest.raises(InspectionChanged, match='inspection_source_changed'):
        sources.verify_current()


@pytest.mark.parametrize('seeds', [None, (1,), ()], ids=['full', 'incoming', 'empty'])
def test_scope_and_detached_reads_include_outside_sources(seeds):
    values = [artifact(number=i) for i in range(3)]
    values[0]['title'] = 'forbidden'
    values[0]['relations'] = [edge(values[1])]
    docs = tuple(map(doc, reversed(values)))
    ids = tuple(v['id'] for v in values)
    selection = None if seeds is None else tuple(ids[i] for i in seeds)
    settings = profile()

    def run():
        events = []

        def observe(context):
            events.append((context.phase, context.subjects, context.all_ids, context.input_sha256))
            copy = context.artifact(ids[2])
            copy['title'] = 'mutated'
            assert context.artifact(ids[2]) == values[2]
            for missing in ('missing', []):
                with pytest.raises(ModelError, match='validation_context_artifact_missing'):
                    context.artifact(missing)
            return no_dependencies(context) if context.phase == 'dependencies' else context.result()

        gates = (ModelGate('extension:reads', '1', observe, observe), title_gate())
        result = validate_model(docs, profile=settings, selected_ids=selection,
                                allow_empty_selection=True, gates=gates)
        return envelope(result), events, result.data['checked_ids']

    _, events, checked = _compare(run)
    assert events[0][:3] == ('dependencies', ids, ids)
    assert checked == list(ids if seeds is None else ids[:2] if seeds else ())
    if checked:
        assert events[1][:3] == ('check', tuple(checked), ids)
    else:
        assert len(events) == 1


def test_formal_diagnostics_and_missing_services_match_original_filters():
    requirement, goal, verification = requirement_graph()
    requirement['statement'] = 'TODO define the response.'
    data = data_for([verification, requirement, goal])
    with _scans():
        expected = envelope(report(data))
    result = report(data)
    assert envelope(result) == expected
    assert stage(result, 'approval_formal')['checked_ids'] == [requirement['id']]
    assert stage(result, 'approval_formal')['status'] == 'failed'
    assert stage(result, 'lifecycle')['status'] == 'unavailable'


@pytest.mark.parametrize('incoming', [True, False], ids=['incoming', 'outgoing'])
def test_lifecycle_requires_an_incoming_successor(tmp_path, incoming):
    old, new = artifact(maturity='superseded'), artifact(number=1)
    source, target = (new, old) if incoming else (old, new)
    source['relations'] = [edge(target)]
    inputs = write_project(tmp_path, artifacts=[old, new])
    _, _, observed = project.project_validation_report(inputs.source_files)
    lifecycle = stage(observed, 'lifecycle')
    assert lifecycle['status'] == ('passed' if incoming else 'failed')
    if not incoming:
        assert lifecycle['diagnostics'][0]['reason'] == 'successor_required_in_final_model'


def test_subject_selection_reads_each_source_once_and_only_reopens_selected_requirements():
    rows = [*requirement_graph(), artifact('requirement', 1)]
    inputs = core._GateSources(tuple(SourceRelations(doc(value).content) for value in rows))
    names = ('lifecycle', 'language_policy', 'review_currentness', 'evidence_currentness', 'extension:all')
    expected = _scan_subjects(inputs, names, core._applies)
    reads = []
    original = SourceRelations.data.fget

    def observe(record):
        reads.append(record.identity.id)
        return original(record)

    with patch.object(SourceRelations, 'data', property(observe)):
        grouped = core._gate_subjects(inputs, names, core._applies)
        assert tuple(reads) == inputs.ids
        reads.clear()
        selected = inputs.ids[:3]
        candidates = list(production._formal_candidates(inputs.records, selected))
        assert reads == [rows[0]['id']]
    assert grouped == {name: expected[name] for name in names}
    assert candidates == list(_scan_requirements(inputs.records, selected))


def test_relation_metadata_matches_owned_json_after_mutation():
    source = artifact_identity(artifact('requirement'))
    value = relation(extensions={'test.data': {'items': [1]}})
    edge_value = Relation(source, value)
    expected = edge_value.data
    value.clear()
    edge_value.data['extensions']['test.data']['items'].clear()
    assert edge_value.data == expected
    assert edge_value.identity == relation_identity(expected)
    assert (edge_value.type, edge_value.target) == (expected['type'], expected['target'])
    assert edge_value.key == (source.id, expected['relation_id'], expected['id_scheme'],
                              expected['type'], expected['target'])
