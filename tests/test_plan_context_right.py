"""21.k.R: boundaries, retained capture, rejected changed sources and full delivery."""
from pathlib import Path
import json
import pytest
from specroad.query.plan_context import read_plan_context
from specroad.query.read_work import ReadCommandWork
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from support.plan_impact import native
from support.plan_coverage import requirement,project,binding,pair
from support.plan_graph import aid,edge,put_value
from support.records import record_value
from support.srx import expression_document,binary,field,literal
from support.native_plan_authoring import files
from specroad.cli.results import thaw


def select(req,**extra):
    return dict(format_version='plan-context-request-v1',requirement_ids=[req],**extra)


def value(outcome):
    assert outcome.exit_code==0,outcome.as_dict()
    if outcome.result_ref is not None:
        outcome.result_ref.verify();return json.loads(Path(outcome.result_ref.path).read_bytes())
    return thaw(outcome.result)


def evaluated(work):
    while work.state['phase']!='evaluated':
        assert not work.advance(1)


def finish(work):
    while not work.advance(1):pass
    return work.result


def test_variant_exclusion_retains_boundary_relation_and_original_binding(tmp_path):
    req=requirement(1);outside=requirement(2);cfg=record_value('configuration')
    req['relations']=[edge(9410,'depends_on',outside['id'])]
    outside['applicability']=expression_document(binary('eq',field('/effective_values/platform','configuration'),literal('windows')))
    root=project(tmp_path/'project',[],[req,outside,cfg]);before=files(root)
    context=value(read_plan_context(root,select(req['id'],configuration_id=cfg['id'])))['context']
    assert context['selected_requirement_ids']==[req['id']]
    assert outside['id'] not in context['context_ids']
    assert len(context['boundary_references'])==1
    boundary=context['boundary_references'][0]
    assert boundary['target_id']==outside['id'] and boundary['applicability']['status']=='excluded'
    assert boundary['artifact_type']=='requirement'
    assert boundary['edge']['relation_id']==req['relations'][0]['relation_id']
    assert len(boundary['source_sha256'])==64 and files(root)==before


def test_excluded_plan_entry_is_still_transported_only_as_original_carrier_context(tmp_path):
    req=requirement(1);cfg=record_value('configuration');p,e=pair(20,[req],[binding(req,20)])
    e['applicability']=expression_document(binary('eq',field('/effective_values/platform','configuration'),literal('windows')))
    # An explicitly requested plan transports its full physical Markdown unchanged.
    root=project(tmp_path/'project',[(p,e)],[req,cfg]);before=files(root)
    c=value(read_plan_context(root,select(req['id'],configuration_id=cfg['id'],context_ids=[p['id']])))['context']
    assert c['selected_requirement_ids']==[req['id']]
    node=next(n for n in c['nodes'] if n['id']==e['id'])
    assert node['role']=='carrier_context' and e['id'] not in c['context_ids']
    assert c['plan_carriers'][0]['source'].encode()==before[c['plan_carriers'][0]['path']]
    assert files(root)==before


@pytest.mark.parametrize('mutation',['new','remove','configuration','same_revision'])
def test_every_inventory_change_after_evaluation_prevents_delivery(tmp_path,mutation):
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    with ReadCommandWork('plan.context',root,request=select(req['id'])) as work:
        evaluated(work)
        if mutation=='new':put_value(root,requirement(999))
        elif mutation=='remove':(root/artifact_path('requirement',req['id'],'SR')).unlink()
        elif mutation=='configuration':
            p=root/'specroad.json';p.write_bytes(p.read_bytes()+b'\n')
        else:
            req['statement']='Changed without bumping revision';put_value(root,req)
        outcome=finish(work)
        assert outcome.exit_code==6 and outcome.result is None and outcome.result_ref is None


def test_snapshot_capture_change_is_detected_before_graph_evaluation(tmp_path,monkeypatch):
    from specroad.work.snapshot import InputSnapshotTask
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    path=artifact_path('requirement',req['id'],'SR');original=InputSnapshotTask.advance_units;changed=[]
    def advance(self,units):
        original(self,units)
        if not changed and any(e['path']==path and e['complete'] for e in self.state['inputs']):
            assert not self.complete
            req['statement']='Changed after capture';put_value(root,req);changed.append(True)
    monkeypatch.setattr(InputSnapshotTask,'advance_units',advance)
    outcome=read_plan_context(root,select(req['id']))
    assert changed and outcome.exit_code==6 and outcome.result is None


def test_cancelled_retained_capture_releases_its_own_guard_without_project_writes(tmp_path):
    from specroad.changes._lock_files import LockFiles
    root,data,_=native(tmp_path/'project',stale=False);before=files(root)
    work=ReadCommandWork('plan.context',root,request=select(data[0]['id']))
    for _ in range(9):assert not work.advance(1)
    work.close()
    with LockFiles(root) as guard:guard.acquire();guard.require_held()
    assert work.state['phase']=='cancelled' and files(root)==before
    with pytest.raises(ValueError):work.advance(1)


def test_whitespace_only_original_change_rebinds_context_despite_equal_semantics(tmp_path):
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    first=value(read_plan_context(root,select(req['id'])))
    path=root/artifact_path('requirement',req['id'],'SR');path.write_bytes(path.read_bytes()+b'\n')
    second=value(read_plan_context(root,select(req['id'])))
    assert first['context_sha256']!=second['context_sha256']
    assert first['context']['requirements']==second['context']['requirements']
    assert first['context']['selected_requirement_ids']==second['context']['selected_requirement_ids']


def test_large_output_in_project_or_symlinked_scratch_is_refused(tmp_path,monkeypatch):
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    req['statement']='Context. '*40000;put_value(root,req);before=files(root)
    monkeypatch.setenv('TMPDIR',str(root))
    outcome=read_plan_context(root,select(req['id']))
    assert outcome.exit_code==7 and outcome.result_ref is None and files(root)==before
    scratch=tmp_path/'scratch';scratch.mkdir();linked=tmp_path/'linked';linked.symlink_to(scratch,target_is_directory=True)
    monkeypatch.setenv('TMPDIR',str(linked))
    outcome=read_plan_context(root,select(req['id']))
    assert outcome.exit_code==7 and outcome.result_ref is None and list(scratch.iterdir())==[]


def test_delivery_failure_keeps_source_and_never_substitutes_a_truncated_success(tmp_path,monkeypatch):
    from specroad.query import _plan_context_delivery as delivery
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    req['statement']='Context. '*40000;put_value(root,req);before=files(root)
    def fail(*args):raise OSError('synthetic exhausted output storage')
    monkeypatch.setattr(delivery,'publish_context',fail)
    outcome=read_plan_context(root,select(req['id']))
    assert outcome.exit_code==5 and outcome.result is None and outcome.result_ref is None
    assert files(root)==before


def test_input_change_during_external_publication_prevents_result_handoff(tmp_path,monkeypatch):
    from specroad.cli.application import execute_request
    from specroad.query import _plan_context_delivery as delivery
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    req['statement']='Context. '*40000;put_value(root,req)
    request=tmp_path/'selection.json';request.write_bytes(jcs(select(req['id'])))
    scratch=tmp_path/'scratch';scratch.mkdir();monkeypatch.setenv('TMPDIR',str(scratch));original=delivery.publish_context
    def publish(*args):
        reference=original(*args);request.write_bytes(request.read_bytes()+b'\n');return reference
    monkeypatch.setattr(delivery,'publish_context',publish)
    outcome=execute_request({'command_id':'plan.context','options':{'--project':str(root),'--input':str(request)}},cwd=root).result
    assert outcome.exit_code==6 and outcome.result is None and outcome.result_ref is None
    assert list(scratch.rglob('context.json')) # Preserve real output; never claim its handoff succeeded.


def test_invalid_declared_relation_cannot_look_like_complete_empty_context(tmp_path):
    root,data,_=native(tmp_path/'project',stale=False);req=data[0]
    req['relations'].append(edge(9600,'depends_on',aid('REQ',999999)));put_value(root,req);before=files(root)
    outcome=read_plan_context(root,select(req['id']))
    assert outcome.exit_code==3 and outcome.result is None and files(root)==before


def test_original_plan_text_changes_are_detected_and_checkbox_is_not_inferred(tmp_path):
    root,data,_=native(tmp_path/'project',stale=False);req=data[0];p=data[3]
    with ReadCommandWork('plan.context',root,request=select(req['id'])) as work:
        evaluated(work)
        path=root/artifact_path('implementation_plan',p['id'],'SR');path.write_bytes(path.read_bytes()+b'\nOriginal manual prose.\n')
        outcome=finish(work)
        assert outcome.exit_code==6 and outcome.result is None
