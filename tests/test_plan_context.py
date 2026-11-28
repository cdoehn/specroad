"""21.k.W: independent complete context, original-byte and native CLI oracles."""
from hashlib import sha256
import json
import pytest
from specroad.cli.results import thaw
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.query.plan_context import read_plan_context
from specroad.query.read_work import ReadCommandWork
from specroad.model.paths import artifact_path
from support.plan_impact import native
from support.plan_coverage import requirement, project
from support.plan_graph import aid,edge,put_value
from support.native_plan_authoring import files
from support.domain import domain_value
from support.records import record_value


def selection(*requirements,**extra):
    return dict(format_version='plan-context-request-v1',requirement_ids=list(requirements),**extra)


def result(outcome):
    assert outcome.exit_code==0, outcome.as_dict()
    if outcome.result_ref is not None:
        outcome.result_ref.verify()
        from pathlib import Path
        return json.loads(Path(outcome.result_ref.path).read_bytes())
    return thaw(outcome.result)


def test_complete_two_plan_task_context_preserves_originals_and_stored_states(tmp_path):
    root,data,_=native(tmp_path/'project',stale=False);req,t,u,p,a,q,b=data
    before=files(root);value=result(read_plan_context(root,selection(req['id'])))
    context=value['context'];assert context['selected_requirement_ids']==[req['id']]
    assert {n['id'] for n in context['nodes']}=={v['id'] for v in data}
    assert {c['plan_id'] for c in context['plan_carriers']}=={p['id'],q['id']}
    for carrier in context['plan_carriers']:
        raw=before[carrier['path']];assert carrier['source'].encode()==raw
        assert sha256(raw).hexdigest()==carrier['sha256']
    byid={n['id']:n['artifact'] for n in context['nodes']}
    assert byid[a['id']]['implemented'] is True and byid[b['id']]['implemented'] is False
    assert byid[t['id']]['implementation_status']=='not_started'
    assert not context['approval_granted'] and not context['write_authorized']
    assert files(root)==before


def test_equivalent_semantic_selection_and_all_pages_keep_full_hash_and_data(tmp_path):
    one,two=requirement(1),requirement(2);root=project(tmp_path/'project',[],[one,two])
    first=result(read_plan_context(root,selection(one['id'],two['id']),limit=1))
    second=result(read_plan_context(root,selection(two['id'],one['id'],one['id']),offset=999,limit=0))
    assert first['context']==second['context'] and first['context_sha256']==second['context_sha256']
    assert first['page']['total']==second['page']['total']==2
    assert first['page']['node_ids'] and second['page']['node_ids']==[]
    assert len(second['context']['requirements'])==2


def test_release_and_milestone_seed_requirements_before_context_closure(tmp_path):
    release=domain_value('release',id=aid('REL',20))
    milestone=domain_value('milestone',id=aid('MS',21),relations=[edge(9200,'part_of',release['id'])])
    selected=requirement(1);other=requirement(2)
    selected['relations']=[edge(9201,'scheduled_for',milestone['id'])]
    root=project(tmp_path/'project',[],[release,milestone,selected,other])
    c=result(read_plan_context(root,selection(release_id=release['id'])))['context']
    assert c['selected_requirement_ids']==[selected['id']]
    assert {n['id'] for n in c['nodes']}=={release['id'],milestone['id'],selected['id']}


def test_code_test_evidence_and_requested_extra_context_are_retained(tmp_path):
    req=requirement(1);code=record_value('code_ref');test=record_value('test');evidence=record_value('evidence')
    evidence['subjects'][0]['artifact_id']=req['id']
    req['relations']=[edge(9300,'implemented_by',code['id']),edge(9301,'verified_by',test['id'])]
    test['relations']=[edge(9302,'produces',evidence['id'])]
    extra=domain_value('goal');root=project(tmp_path/'project',[],[req,code,test,evidence,extra])
    before=files(root)
    c=result(read_plan_context(root,selection(req['id'],context_ids=[extra['id']])))['context']
    assert c['selected_requirement_ids']==[req['id']]
    assert {n['id'] for n in c['nodes']}=={req['id'],code['id'],test['id'],evidence['id'],extra['id']}
    stored={n['id']:n['artifact'] for n in c['nodes']}
    assert stored[code['id']]['path']=='src/example.py' and not (root/'src/example.py').exists()
    assert stored[evidence['id']]['result']=='failed' and files(root)==before


def test_configuration_only_selection_uses_existing_applicability(tmp_path):
    from support.srx import expression_document,binary,field,literal
    req=requirement(1);other=requirement(2)
    req['applicability']=expression_document(binary('eq',field('/effective_values/platform','configuration'),literal('windows')))
    cfg=record_value('configuration');root=project(tmp_path/'project',[],[req,other,cfg])
    c=result(read_plan_context(root,selection(configuration_id=cfg['id'])))['context']
    assert c['selected_requirement_ids']==[other['id']]
    assert [v['id'] for v in c['excluded_candidates']]==[req['id']]
    assert c['configuration']['configuration_id']==cfg['id']


@pytest.mark.parametrize('selection_data',[{},selection(),selection('missing'),
    selection('missing',release_id='missing'),dict(format_version='plan-context-request-v1',requirement_ids='not-a-list'),
    dict(format_version='plan-context-request-v1',requirement_ids=[],path='/outside')])
def test_invalid_selection_never_returns_positive_empty_context(tmp_path,selection_data):
    root,_,_=native(tmp_path/'project');before=files(root)
    outcome=read_plan_context(root,selection_data)
    assert outcome.exit_code!=0 and outcome.result is None and outcome.result_ref is None
    assert files(root)==before


def test_actual_cli_uses_closed_input_and_complete_context(tmp_path):
    from specroad.cli.application import execute_request
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    request=tmp_path/'selection.json';request.write_bytes(jcs(selection(req['id'])))
    before=files(root)
    outcome=execute_request({'command_id':'plan.context','options':{'--project':str(root),
        '--input':str(request),'--limit':'0','--format':'json'}},cwd=root).result
    value=result(outcome);assert value['context']['selected_requirement_ids']==[req['id']]
    assert value['page']['node_ids']==[] and len(value['context']['nodes'])==len(data)
    assert files(root)==before


def test_retained_snapshot_work_owns_request_and_yields_no_early_result(tmp_path):
    root,data,_=native(tmp_path/'project',stale=False);request=selection(data[0]['id']);before=files(root)
    with ReadCommandWork('plan.context',root,request=request) as work:
        request['requirement_ids'].clear()
        assert not work.advance(1)
        with pytest.raises(ValueError): _=work.result
        while not work.advance(3):pass
        value=result(work.result)
        assert value['context']['selected_requirement_ids']==[data[0]['id']]
        assert work.state['durable_checkpoint'] is False
    assert files(root)==before


def test_original_change_after_evaluation_is_a_conflict_not_a_cached_context(tmp_path):
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    with ReadCommandWork('plan.context',root,request=selection(req['id'])) as work:
        while work.state['phase']!='evaluated':assert not work.advance(1)
        req['title']='External same revision';put_value(root,req)
        while not work.advance(1):pass
        assert work.result.exit_code==6 and work.result.result is None


def test_large_complete_result_is_bound_external_json_without_project_writes(tmp_path,monkeypatch):
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    req['statement']='Long legitimate context. '*16000;put_value(root,req)
    scratch=tmp_path/'scratch';scratch.mkdir();monkeypatch.setenv('TMPDIR',str(scratch));before=files(root)
    outcome=read_plan_context(root,selection(req['id']),limit=0)
    assert outcome.exit_code==0 and outcome.result is None and outcome.result_ref is not None
    raw=__import__('pathlib').Path(outcome.result_ref.path).read_bytes()
    assert len(raw)==outcome.result_ref.size and sha256(raw).hexdigest()==outcome.result_ref.sha256
    payload=json.loads(raw);node=next(n for n in payload['context']['nodes'] if n['id']==req['id'])
    assert node['artifact']['statement']==req['statement']
    assert payload['page']['node_ids']==[] and files(root)==before
