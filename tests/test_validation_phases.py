"""Small independent comparisons against the serial validation and approval paths."""
from contextlib import contextmanager
from hashlib import sha256
import json
from subprocess import CompletedProcess
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from specroad.graph import plan_sources
from specroad.model.canonical import canonical_json_bytes as encode
from specroad.model.errors import ModelError
from specroad.qualification._inputs import ProjectInputs
from specroad.qualification.services import QualificationServices, RequirementReviewInputs
from specroad.qualification.specialists import approval_checks
from specroad.storage.plan_markdown import parse_plan
from specroad.validation import (ApprovalContext, HumanRequirementReview, ModelDocument,
                                 assess_validation, assess_requirement_approval)
from specroad.validation import (_document_jobs as documents, _formal_batch as formal,
                                 _inventory, _lint_jobs, _local_checks as local,
                                 _phase_jobs as phases, _plan_jobs, production)
from specroad.validation.approval_values import APPROVAL_VERSION, _ApprovalSources
from support.approval import QUALITY_FIELDS, prerequisites, quality_records, review_data, verifier
from support.core_lint import requirement_graph
from support.model_validation import artifact, edge
from support.plan_sources import small_source, token
from support.production_validation import target_model
from support.profile_composition import lint, relation
from support.read_only import inventory, no_write_attempts
from support.reference_project import records, write
from test_document_reference_pass import invoke
from test_production_validation_right import data_for, report, stage
from test_validation_jobs import two_workers


@contextmanager
def _small():
    with (patch.object(phases, '_cpu_count', return_value=2),
          patch.object(formal, '_MIN_CANDIDATES', 1),
          patch.object(_lint_jobs, '_MIN_RULE_SUBJECTS', 1),
          patch.object(_plan_jobs, '_MIN_PLAN_BYTES', 1)):
        yield


def _respond(command, *, input_bytes, **options):
    return CompletedProcess(command, 0, phases._inspect(input_bytes), b'')


def _artifacts(command, *, input_bytes, **options):
    return CompletedProcess(command, 0, documents._inspect(input_bytes), b'')


@pytest.mark.parametrize('selected', [False, True], ids=['full', 'selected'])
def test_cli_formal_same_complete_output_and_exit(tmp_path, selected):
    values = records(0, requirements=2)
    for requirement in values[-2:]:
        requirement.update(maturity='in_review', rationale='Offline operation')
    write(tmp_path, values)
    before = inventory(tmp_path)
    args = ['validate', '--project', str(tmp_path), '--format', 'json', '--strict']
    if selected:
        args.insert(1, values[-1]['id'])
    with no_write_attempts(), patch.object(formal, 'prepare', return_value=None):
        baseline = invoke(args)
    assert baseline[0] != 0 and b'SRV031' in baseline[1]
    with (no_write_attempts(), _small(), patch.object(phases, 'run_child', side_effect=_respond) as jobs):
        assert invoke([*args, '--jobs', '2']) == baseline
    assert sum(json.loads(c.kwargs['input_bytes'])[0] == 'formal' for c in jobs.call_args_list) == 2
    assert inventory(tmp_path) == before


def _mixed_model():
    requirement, goal, verification = requirement_graph()
    candidate = artifact('requirement', 1, maturity='in_review', rationale='Second review',
                         language='de', statement='TODO describe the observable response.')
    old = artifact('requirement', 2, language='und', maturity='rejected', rationale='Historical')
    incoming = lint('local:incoming', severity='error')
    incoming['artifact_types'] = ['goal']
    incoming['program']['expression'] = {'op': 'eq', 'args': [
        {'op': 'field', 'context': 'relations', 'pointer': '/0/target'},
        {'op': 'literal', 'value': requirement['id']}]}
    rule = relation('local:minimum', maturities=['approved'], severity='error')
    return data_for([candidate, goal, old, requirement, verification],
        rules=[incoming, lint('local:reject', value=False), lint('local:type', value=1)],
        local_profile={'relation_rules': [rule]},
        language_policy={'allowed_ranges': ['*'], 'mixed_languages': {'project': 'error'}})


def test_rule_and_formal_real_workers_preserve_graph_bindings_and_failure_order():
    data = _mixed_model()
    model = target_model(data)
    with patch.object(formal, 'prepare', return_value=None):
        expected = report(data)
    observations = {}

    def observe(phase, *args):
        observations[phase] = phases.observe(phase, *args)
        return observations[phase]

    with (no_write_attempts(allow_subprocess=True), _small(), local.local_checks(2, model),
          patch.object(phases, 'run_child', wraps=phases.run_child) as children,
          patch.object(formal, 'observe', side_effect=observe),
          patch.object(_lint_jobs, 'observe', side_effect=observe),
          patch.object(formal, 'formal_requirement_findings', wraps=formal.formal_requirement_findings) as slow,
          patch.object(production, 'profile_lint_findings', wraps=production.profile_lint_findings) as replay):
        actual = report(data)
    assert actual._encoded == expected._encoded
    assert assess_validation(actual).exit_code == assess_validation(expected).exit_code != 0
    assert not slow.called and set(observations['formal'].values()) == {'repeat', 'clean'}
    assert observations['lint']['local:incoming'] == 'clean'
    assert observations['lint']['local:type'] == 'repeat'
    assert sorted(json.loads(c.kwargs['input_bytes'])[0] for c in children.call_args_list) == [
        'formal', 'formal', 'lint', 'lint']
    assert all(c.args[0][1:4] == ('-I', '-S', '-B') for c in children.call_args_list)
    assert 'local:incoming' not in [r['rule_id'] for r in replay.call_args.args[2]['merge']['lint_rules']]
    assert {'SRV031', 'SRV033', 'SRV110', 'SRV180'} <= {d.get('code') for d in actual.diagnostics}
    assert any(d.get('reason') == 'local:minimum' for d in actual.diagnostics)
    assert not actual.data['approval_granted']


def test_language_membership_and_comparison_are_reconciled_across_workers():
    values = [artifact('requirement', n, language=tag) for n, tag in enumerate(('de', 'en', 'de', 'und'))]
    values[-1].update(maturity='rejected', rationale='Historical')
    data = data_for(values, language_policy={'allowed_ranges': ['*'], 'mixed_languages': {'project': 'error'}})
    model = target_model(data)
    selected = [values[0]['id']]
    expected = report(data, selected_ids=selected)
    with (two_workers(), patch.object(documents, 'run_child', side_effect=_artifacts),
          local.local_checks(2, model), patch.object(production, 'evaluate_project_languages',
          wraps=production.evaluate_project_languages) as mixed):
        actual = report(data, selected_ids=selected)
    assert actual._encoded == expected._encoded
    members = sorted(v['id'] for v in values[:-1])
    assert sorted(mixed.call_args.kwargs['declarations']) == members
    finding, = (d for d in actual.diagnostics if d.get('code') == 'SRV180')
    assert finding['tags'] == ['de', 'en'] and finding['related_ids'] == members


def test_language_rejects_resealed_changed_comparison():
    data = data_for([artifact('requirement', n, language=tag) for n, tag in enumerate(('de', 'en'))])
    model = target_model(data)

    def damage(command, *, input_bytes, **options):
        _, rows = json.loads(documents._inspect(input_bytes))
        rows[0][documents._Observation._fields.index('declaration')][2] = 'altered'
        return CompletedProcess(command, 0, documents._receipt(input_bytes, rows), b'')

    with (two_workers(), patch.object(documents, 'run_child', side_effect=damage),
          local.local_checks(2, model)):
        assert not _inventory.current_inventory().checked_paths
        assert local.matching(data.documents, data.profile, data.resources) is None


def _plans():
    originals = []
    for n in range(2):
        raw, plan, entry = small_source(plan_id='SR-IPLAN-' + token(3*n), title='Plan 日本語')
        raw = raw.replace(entry['id'].encode(), ('SR-PENTRY-' + token(3*n+1)).encode())
        raw = raw.replace(entry['parent_relation_id'].encode(), ('REL-' + token(3*n+2)).encode())
        originals.append(parse_plan(raw, path='spec/implementation-plans/' + plan['id'] + '.md'))
    return SimpleNamespace(legacy_manifest=None, documents=(), plan_sources=tuple(originals),
                           configuration=SimpleNamespace(id_prefix='SR'))


def test_plan_workers_preserve_all_offsets_and_never_own_a_changed_file():
    model = _plans()
    first, second = model.plan_sources
    expected = plan_sources.records(model.plan_sources)
    with (no_write_attempts(allow_subprocess=True), _small(), local.local_checks(2, model)):
        assert set(_inventory.current_inventory().plans) == {first.path, second.path}
        assert plan_sources.records(model.plan_sources) == expected
        reread = plan_sources.own_sources(model.plan_sources)
        assert reread == model.plan_sources and reread[0] is not first
        changed = second.source_bytes.replace(b'Build feature', b'Build another feature')
        assert _inventory.read_plan(changed, path=second.path) == parse_plan(changed, path=second.path)
    assert _inventory.current_inventory() is None


def test_plan_bad_signature_discards_both_groups_and_reparses_in_order():
    model = _plans()

    def corrupt(command, *, input_bytes, **options):
        _, _, items = json.loads(input_bytes)
        rows = [phases.confirmation(item, '0' * 64) for item in items]
        return CompletedProcess(command, 0, documents._receipt(input_bytes, rows), b'')

    with (_small(), patch.object(phases, 'run_child', side_effect=corrupt), local.local_checks(2, model),
          patch('specroad.storage.plan_markdown.parse_plan', wraps=parse_plan) as read):
        assert not _inventory.current_inventory().plans
        assert plan_sources.own_sources(model.plan_sources) == model.plan_sources
        assert [c.kwargs['path'] for c in read.call_args_list] == [s.path for s in model.plan_sources]


def test_plan_projections_do_not_enter_native_approval_bindings_or_minima():
    candidates = [artifact('requirement', n, maturity='in_review', rationale='Review', language='en')
                  for n in range(2)]
    data = data_for(candidates, schema_version='0.3.0')
    sources = _plans().plan_sources
    context = ApprovalContext(candidates[0]['id'], data.documents, profile=data.profile,
                              configuration=data.configuration)
    options = dict(approval_contexts=[context], plan_sources=sources)
    with patch.object(formal, 'prepare', return_value=None):
        baseline = report(data, **options)
    with (patch.object(formal, 'validate_hierarchies', wraps=formal.validate_hierarchies) as graph,
          patch.object(formal, 'formal_requirement_findings', wraps=formal.formal_requirement_findings) as slow):
        actual = report(data, **options)
    assert actual._encoded == baseline._encoded and not slow.called
    assert graph.call_count == 1
    assert [s.id for s in graph.call_args.args[0].sources] == [v['id'] for v in candidates]
    assert len(stage(actual, 'approval_formal')['checked_ids']) == 2


def test_rule_and_formal_small_phases_and_serial_mode_never_spawn():
    data = data_for([artifact('requirement', n, maturity='in_review', rationale='Ready', language='en')
                     for n in range(2)], rules=[lint('local:first'), lint('local:second')])
    model = target_model(data)
    expected = report(data)
    with patch.object(phases, 'run_child') as child:
        with local.local_checks(8, model):
            assert report(data)._encoded == expected._encoded
        with _small(), local.local_checks(1, model):
            assert report(data)._encoded == expected._encoded
    assert not child.called


@pytest.mark.parametrize('fault', ['truncated', 'switched', 'status', 'failed', 'launch'])
def test_rule_and_formal_faults_discard_all_worker_observations(fault):
    data = data_for([artifact('requirement', n, maturity='in_review', rationale='Review', language='en')
                     for n in range(2)], rules=[lint('local:true'), lint('local:false', value=False)])
    model = target_model(data)
    with patch.object(formal, 'prepare', return_value=None):
        baseline = report(data)

    def damage(command, *, input_bytes, **options):
        if fault == 'launch':
            raise OSError('worker unavailable')
        if fault == 'failed':
            return CompletedProcess(command, 1, b'', b'')
        _, rows = json.loads(phases._inspect(input_bytes))
        if fault == 'truncated':
            rows.pop()
        elif fault == 'switched':
            rows[0][0] = 'other-id'
        else:
            rows[0][2] = 'repeat' if rows[0][2] == 'clean' else 'clean'
        return CompletedProcess(command, 0, documents._receipt(input_bytes, rows), b'')

    with (_small(), local.local_checks(2, model), patch.object(phases, 'run_child', side_effect=damage),
          patch.object(formal, 'observe', wraps=phases.observe) as candidates,
          patch.object(_lint_jobs, 'observe', wraps=phases.observe) as rules,
          patch.object(production, 'profile_lint_findings', wraps=production.profile_lint_findings) as replay):
        actual = report(data)
    assert candidates.called and rules.called
    assert replay.call_args.args[2]['merge']['lint_rules'] == data.profile.data['merge']['lint_rules']
    assert actual._encoded == baseline._encoded


def test_formal_keeps_valid_and_invalid_hypothetical_maturities_separate():
    requirement, goal, verification = requirement_graph()
    verification['subjects'] = [goal['id']]
    invalid = artifact('requirement', 1, maturity='in_review', language='en')
    valid = artifact('requirement', 2, maturity='in_review', language='en', rationale='Bound to the goal',
                     relations=[edge(goal, 'addresses', 3)])
    data = data_for([invalid, valid, goal, requirement, verification])
    with patch.object(formal, 'prepare', return_value=None):
        baseline = report(data)
    with (patch.object(formal, 'formal_requirement_findings',
                       wraps=formal.formal_requirement_findings) as slow,
          patch.object(formal, 'validate_hierarchies', wraps=formal.validate_hierarchies) as graph,
          patch.object(formal, 'validate_domain_fields', wraps=formal.validate_domain_fields) as fields):
        actual = report(data)
    assert actual._encoded == baseline._encoded
    assert not slow.called
    assert fields.call_count == 2 and not graph.called
    assert any(d.get('code') == 'SRV002' and d['artifact_id'] == invalid['id']
               for d in stage(actual, 'approval_formal')['diagnostics'])
    assert any(d.get('reason') == 'approval_verification_subject_mismatch' for d in actual.diagnostics)
    assert any(d.get('code') == 'SRV032' and d['artifact_id'] == valid['id'] for d in actual.diagnostics)
    assert json.loads(data.documents[1].content)['maturity'] == 'in_review'


@pytest.mark.parametrize('kind', ['quality', 'interface'])
def test_formal_projection_and_bound_input_match_individual_evaluation(kind):
    candidate = quality_records()[0] if kind == 'quality' else artifact(
        'requirement', maturity='in_review', rationale='Boundary', requirement_kind='interface',
        scope={'boundary': 'No component at this address'})
    candidate.update(relations=[], language='en')
    second = artifact('requirement', 1, maturity='in_review', rationale='Unrelated', language='en')
    data = data_for([candidate, second])
    fields = {'quality_fields': QUALITY_FIELDS} if kind == 'quality' else {'interface_fields': ['/scope/boundary']}
    context = ApprovalContext(candidate['id'], data.documents, profile=data.profile,
                              configuration=data.configuration, **fields)
    with patch.object(formal, 'prepare', return_value=None):
        expected = report(data, approval_contexts=[context])
    with (_small(), local.local_checks(2, target_model(data)),
          patch.object(phases, 'run_child', side_effect=_respond) as workers):
        actual = report(data, approval_contexts=[context])
    assert workers.called and actual._encoded == expected._encoded
    reasons = {d.get('reason') for d in actual.diagnostics}
    assert 'approval_quality_projection_missing' not in reasons
    assert ('approval_interface_reference_invalid' in reasons) == (kind == 'interface')
    stale = ApprovalContext(candidate['id'], data.documents, profile=data.profile, configuration={})
    with pytest.raises(ModelError) as failure:
        report(data, approval_contexts=[stale])
    assert failure.value.reason == 'approval_context_binding_mismatch'


def test_approval_source_order_and_canonical_bytes_across_candidates():
    rows = (ModelDocument('ä.json', b'{}\n'), ModelDocument('a.json', b'{ }'))
    sources = _ApprovalSources(rows)
    configuration = {'project': {'name': 'Ü'}, 'selected': {'flag': True}}
    manifest = [{'path': d.path, 'sha256': sha256(d.content).hexdigest()} for d in reversed(rows)]
    for mode in ('stored', 'transition'):
        expected = encode({'configuration': configuration, 'requirement_id': mode, 'mode': mode,
                           'profile': None, 'quality_fields': [list(QUALITY_FIELDS[0])],
                           'interface_fields': [], 'sources': manifest, 'version': APPROVAL_VERSION})
        context = sources.context(mode, profile=None, mode=mode, configuration=configuration,
                                  quality_fields=QUALITY_FIELDS)
        assert context._encoded == expected and context._sources is sources.encoded
        assert context.input_sha256 == sha256(expected).hexdigest()
        assert context.data['sources'] == manifest
        assert context == ApprovalContext(mode, rows, mode=mode, configuration=configuration,
                                          quality_fields=QUALITY_FIELDS)


def test_approval_specialist_rechecks_services_and_never_grants_a_transition():
    requirement, goal, verification = requirement_graph()
    data = data_for([requirement, goal, verification])
    model = target_model(data)
    context = ApprovalContext(requirement['id'], data.documents, profile=model.profile,
                              configuration=data.configuration, mode='stored')
    review = HumanRequirementReview(review_data(context))
    expected = assess_requirement_approval(context, review=review, verifier=verifier(),
                                          prerequisites=prerequisites(context))
    calls = []

    def provide(snapshot, identity):
        calls.append(identity)
        return RequirementReviewInputs(context, review, verifier(current=len(calls) == 1),
                                       prerequisites(context))

    services = QualificationServices(requirement_review=provide)
    project = ProjectInputs(model)
    with local.local_checks(1, model):
        bound, assessment = approval_checks(project, services)[requirement['id']]
        assert bound == context and assessment.data == expected.data
        assert not assessment.data['approval_granted'] and not assessment.eligible_for_human_approval
        with pytest.raises(ModelError) as failure:
            approval_checks(project, services)
    assert calls == [requirement['id']] * 2
    assert failure.value.reason == 'approval_review_not_authenticated_or_current'
