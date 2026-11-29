"""21.o.W: independent text, projection and original-byte oracles."""
from hashlib import sha256

from specroad.analyzers.subjects import request_from_project
from specroad.analyzers.requests import AnalyzerRequest
from specroad.analyzers.packages import create_package
from specroad.analyzers.evaluation import evaluate_reports
from specroad.analyzers._values import encoded
from specroad.profiles import ProfileResource, check_profile_fields
from specroad.lint import Glossary, LiteralPolicy, lint_literals
from support.plan_language import project, PLAN, ENTRY, PATH
from support.read_only import inventory, no_write_attempts
from support.profiles import profile_data, selector
from support.literal_lint import term, policy_data
from support.srx import run, binary, field, literal
from test_analyzer_subjects import options, checksum
from test_analyzer_evaluation import current_inputs, observations


def expected_subject(value, pointer):
    binding = dict(artifact_id=value['id'], artifact_revision=value['revision'],
        artifact_sha256=checksum(value), field_pointer=pointer)
    result = dict(**binding, subject_key=checksum(binding), value=value[pointer[1:]],
        value_sha256=checksum(value[pointer[1:]]), declared_language=value['language'])
    if 'normative_force' in value: result['normative_force'] = value['normative_force']
    return result


def test_native_mixed_defaults_bind_separate_full_subjects_and_original_carrier(tmp_path):
    p,e,r,raw = project(tmp_path)
    before = inventory(tmp_path)
    with no_write_attempts():
        request = request_from_project(tmp_path, **options(subject_ids=[r['id'],ENTRY,PLAN]))
    expected = [expected_subject(v, f) for v in (p,e,r)
        for f in (('/description','/title') if v is not r else ('/statement',))]
    assert request.data['subjects'] == expected
    value = dict(format_version='plan-source-context-v1', plan_id=PLAN, path=PATH,
        size=len(raw), byte_sha256=sha256(raw).hexdigest(), artifact_ids=[PLAN,ENTRY])
    assert request.data['context'] == dict(resources=[dict(resource_id='plan-source:' + PLAN,
        value=value, sha256=checksum(value))], subject_keys=sorted(s['subject_key'] for s in expected))
    assert AnalyzerRequest(request.canonical_bytes).canonical_bytes == request.canonical_bytes
    assert inventory(tmp_path) == before
    assert b'UNSELECTED PRIVATE SOURCE' not in request.canonical_bytes
    assert b'Nicht automatisch exportieren' not in request.canonical_bytes
    assert str(tmp_path).encode() not in request.canonical_bytes


def test_entry_selection_binds_one_whole_carrier_without_exporting_parent_subject(tmp_path):
    _,e,_,raw = project(tmp_path)
    request = request_from_project(tmp_path, **options(subject_ids=[ENTRY]))
    assert request.data['subjects'] == [expected_subject(e,f) for f in ('/description','/title')]
    source = request.data['context']['resources'][0]['value']
    assert source['artifact_ids'] == [ENTRY] and source['size'] == len(raw)
    assert source['byte_sha256'] == sha256(raw).hexdigest()


def test_requirement_default_membership_stays_unchanged_with_plan_present(tmp_path):
    _,_,r,_ = project(tmp_path)
    request = request_from_project(tmp_path, **options())
    assert request.data['subjects'] == [expected_subject(r,'/statement')]
    assert request.data['context']['resources'] == []


def test_explicit_fields_replace_defaults_for_every_selected_type(tmp_path):
    p,e,r,_ = project(tmp_path)
    request = request_from_project(tmp_path, **options(subject_ids=[ENTRY,r['id'],PLAN], field_pointers=['/title']))
    assert request.data['subjects'] == [expected_subject(v,'/title') for v in (p,e,r)]


def test_native_context_and_independent_context_are_both_current(tmp_path):
    project(tmp_path); supplied=current_inputs()
    # Sorting the union must not depend on native IDs preceding caller IDs.
    supplied['context'][0]['resource_id'] = 'z-caller-context'
    request=request_from_project(tmp_path, **supplied, subject_ids=[PLAN,ENTRY], analysis_id='plan-current')
    package=create_package(request, observations(request))
    before=inventory(tmp_path)
    with no_write_attempts():
        result=evaluate_reports([package.original_bytes], project=tmp_path, current_inputs=supplied)
    assert result.data['all_reports_current']
    assert all(row['currentness']=='current' and row['changed_inputs']==[] for row in result.data['reports'])
    assert inventory(tmp_path)==before and result.originals==(package.original_bytes,)


def test_native_plan_fields_reuse_existing_profile_glossary_and_srx_rules(tmp_path):
    project(tmp_path, plan_changes={'language':'de-DE'},
        entry_changes={'language':'de-DE', 'description':'Magic box retains all fields.\n'})
    from specroad.storage.project import ProjectSource
    records=ProjectSource(tmp_path).read_plan(PATH).projections
    profile=ProfileResource(encoded(profile_data(required_fields=[selector(
        artifact_types=['implementation_plan','plan_entry'], fields=['/title','/description','/language'])])))
    glossary=Glossary([term()])
    policy=LiteralPolicy.from_value(policy_data(fields=['/description']))
    before=inventory(tmp_path)
    with no_write_attempts():
        for record in records:
            value=record.data
            checks=check_profile_fields(profile,value)
            assert checks['checked_fields']==3 and checks['field_checks_passed']
            assert checks['approval_granted'] is False
            assert run(binary('eq',field('/description'),literal(value['description'])),artifact=value) is True
        report=lint_literals(records[1].data,glossary=glossary,policy=policy,path=PATH)
    assert [(d['artifact_id'],d['pointer'],d['reason'],d['start'],d['end']) for d in report['diagnostics']]==[
        (ENTRY,'/description','forbidden_synonym',0,9)]
    assert inventory(tmp_path)==before
