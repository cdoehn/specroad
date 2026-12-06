"""21.u.W: real complete native Plan commands across durable budget windows."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

from specroad.cli.application import dispatch_result
from specroad.cli.commands import builtin_registry
from specroad.cli.results import thaw
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.query.plan_context import read_plan_context
from specroad.query.plan_progress import read_plan_progress
from specroad.query.plan_coverage import read_plan_coverage
from specroad.query.plan_impact import read_plan_impacts
from specroad.runtime.consumption import CounterSample, WorkConsumption
from specroad.work.open_existing import open_existing_work
from specroad.work.plan import checked
from support.plan_coverage import requirement, binding, pair, project
from support.domain import domain_value
from support.read_only import inventory
from test_analyzer_work import recorded


def work_project(root, pairs, requirements, *, compact=True):
    return project(root,pairs,requirements,bundled=False,
        artifacts=[domain_value('goal')],compact=compact)


def data(root, count=24, plans=6, *, compact=True):
    reqs=[requirement(n) for n in range(count)]
    pairs=[pair(10+n,reqs,[binding(r,100*n+i,full=True) for i,r in enumerate(reqs[n::plans])],
                implemented=n%2==0) for n in range(plans)]
    work_project(root,pairs,reqs,compact=compact)
    return reqs,pairs


def payload(result):
    assert result.exit_code==0,result.as_dict()
    if result.result_ref is not None:
        result.result_ref.verify()
        return json.loads(Path(result.result_ref.path).read_bytes())
    return thaw(result.result)


def tick():
    value=0
    def sample():
        nonlocal value
        value+=2000000
        return CounterSample(value,value,1)
    return WorkConsumption(sampler=sample)


def start(root, output, command, arguments=()):
    return dispatch_result(['plan',command,*arguments,'--project',str(root),
        '--work-dir',str(output),'--step-wall-ms','1'],cwd=root.parent,consumption=tick())


def current(path):
    return open_existing_work(Path(path),registry=builtin_registry()).read()


def finish(path,cwd,*,single_windows=False):
    store=open_existing_work(Path(path),registry=builtin_registry())
    previous=store.read().as_dict()['progress']['completed_units']
    # The fixture has a finite byte inventory and at most one unit per source line.
    for _ in range(4000):
        args=['work','resume',str(path)]
        if single_windows:args+=['--step-wall-ms','1']
        result=dispatch_result(args,cwd=cwd,consumption=tick() if single_windows else None)
        # Public resume reopens the store itself. Keep our additional observer
        # within this test, then independently reopen once at final delivery.
        state=(current(path) if result.exit_code!=8 else store.read()).as_dict()
        assert state['progress']['completed_units']>=previous
        if result.exit_code!=8:return result
        assert state['progress']['completed_units']>previous
        assert result.result is None and not result.complete
        previous=state['progress']['completed_units']
    raise AssertionError('Finite Plan input did not complete its declared work')


@pytest.mark.parametrize('command',['progress','coverage','impact','context'])
def test_complete_native_result_matches_uninterrupted_read_and_preserves_every_source(tmp_path,command):
    root=tmp_path/'project';reqs,pairs=data(root,count=6,plans=2);before=inventory(root)
    target=pairs[0][0]['id'];args=[target]
    if command=='context':
        selection=dict(format_version='plan-context-request-v1',requirement_ids=[r['id'] for r in reqs])
        request=tmp_path/'selection.json';request.write_bytes(jcs(selection))
        args=['--input',str(request),'--limit','0']
        expected=payload(read_plan_context(root,selection,limit=0))
    else:
        reader={'progress':read_plan_progress,'coverage':read_plan_coverage,'impact':read_plan_impacts}[command]
        expected=reader(root,[target] if command=='coverage' else target)
    first=start(root,tmp_path/'work',command,args)
    assert first.exit_code==8,first.as_dict()
    assert first.continuation.claim.completed_units>0 and first.result is None
    result=finish(tmp_path/'work',tmp_path,single_windows=True)
    actual=payload(result)['data']
    assert (actual if command=='context' else actual['observation'])==expected
    if command=='context':
        assert len(actual['context']['selected_requirement_ids'])==6
        assert len(actual['context']['plan_carriers'])==2
        assert actual['page']['node_ids']==[] and len(actual['context']['nodes'])==10
    assert inventory(root)==before
    saved=inventory(tmp_path/'work')
    assert payload(dispatch_result(['work','resume',str(tmp_path/'work')],cwd=tmp_path))==payload(result)
    assert inventory(tmp_path/'work')==saved


def test_source_change_during_partial_capture_is_an_explicit_conflict(tmp_path):
    root=tmp_path/'project';_,pairs=data(root)
    first=start(root,tmp_path/'work','progress',[pairs[0][0]['id']]);assert first.exit_code==8
    carrier=root/'spec/implementation-plans'/f"{pairs[0][0]['id']}.md"
    carrier.write_bytes(carrier.read_bytes()+b'changed source\n')
    before=inventory(root)
    result=finish(tmp_path/'work',tmp_path)
    assert result.exit_code==6 and result.result is None
    assert inventory(root)==before and current(tmp_path/'work').as_dict()['state']=='running'


def test_native_plan_graph_frontier_survives_multiple_windows_without_empty_result(tmp_path):
    # Keep the large native parser/graph reference without hundreds of unrelated
    # durable capture generations. Checkpoint continuation is exercised below.
    large=tmp_path/'large';large_reqs,large_pairs=data(large,count=160,plans=16)
    large_before=inventory(large)
    large_selection=dict(format_version='plan-context-request-v1',
        requirement_ids=[r['id'] for r in large_reqs])
    large_context=payload(read_plan_context(large,large_selection))['context']
    large_ids={r['id'] for r in large_reqs}|{v['id'] for values in large_pairs for v in values}
    assert len(large_context['selected_requirement_ids'])==160 and len(large_context['nodes'])==192
    assert {n['id'] for n in large_context['nodes']}==large_ids
    assert set(large_context['context_ids'])==large_ids
    assert len(large_context['relations'])==176 and len(large_context['plan_carriers'])==16
    assert inventory(large)==large_before

    # 21 nodes + 2 * 56 edges = 133 steps: cross the real 128-step boundary
    # using only 13 requirement files and four complete native plan carriers.
    root=tmp_path/'project';reqs=[requirement(n) for n in range(13)]
    pairs=[pair(10+n,reqs,[binding(r,100*n+i,full=True) for i,r in enumerate(reqs)],
                implemented=n%2==0) for n in range(4)]
    work_project(root,pairs,reqs);before=inventory(root)
    selection=dict(format_version='plan-context-request-v1',requirement_ids=[r['id'] for r in reqs])
    expected=payload(read_plan_context(root,selection))
    request=tmp_path/'selection.json'
    request.write_bytes(jcs(selection))
    result=start(root,tmp_path/'work','context',['--input',str(request)])
    assert result.exit_code==8 and result.result is None and not result.complete
    result=finish(tmp_path/'work',tmp_path)
    actual=payload(result)['data'];assert actual==expected
    context=actual['context']
    assert len(context['selected_requirement_ids'])==13 and len(context['nodes'])==21
    assert len(context['relations'])==56 and len(context['plan_carriers'])==4
    _,tasks,done,evidence=checked(current(tmp_path/'work'))
    windows=[evidence[t['key']] for t in tasks if t['phase']=='context_walk']
    assert len(windows)>1 and not windows[-1]['pending'] and windows[-1]['current'] is None
    assert all(w['pending'] or w['current'] is not None for w in windows[:-1])
    assert set(windows[-1]['included'])==set(context['context_ids'])
    assert all(t['unit_id']==e['unit_id'] for t,e in zip(tasks,done))
    assert inventory(root)==before


def test_scan_checkpoint_contains_incomplete_original_carrier_without_admitting_projection(tmp_path):
    root=tmp_path/'project';_,pairs=data(root,count=1,plans=1,compact=False)
    carrier=root/'spec/implementation-plans'/f"{pairs[0][0]['id']}.md"
    # Keep both real boundaries in this dedicated case: multiline scan state
    # and a source crossing the native 64 KiB capture/validation block.
    raw=carrier.read_bytes()+b'Original description line.\n'*256
    assert len(raw)<65536
    raw+=b'x'*(65536-len(raw))+b'\n'
    assert len(raw)==65537
    carrier.write_bytes(raw);before=inventory(root)
    result=start(root,tmp_path/'work','progress',[pairs[0][0]['id']]);assert result.exit_code==8
    store=open_existing_work(tmp_path/'work',registry=builtin_registry())
    for _ in range(500):
        manifest=store.read();control,tasks,done,evidence=checked(manifest)
        partial=[evidence[t['key']] for t in tasks[:len(done)] if t['phase']=='scan' and not evidence[t['key']]['complete']]
        if partial:break
        result=dispatch_result(['work','resume',str(tmp_path/'work'),'--step-wall-ms','1'],cwd=tmp_path,consumption=tick())
        assert result.exit_code==8,result.as_dict()
    else:raise AssertionError('Large carrier never exposed a native scan checkpoint')
    assert not any(key.startswith('compile:') for key in evidence)
    assert result.result is None and manifest.as_dict()['state']=='running'
    source_index=next(i for i,row in enumerate(control['files'])
        if row['path']==carrier.relative_to(root).as_posix())
    for phase in ('capture','validate'):
        chunks=[t['range'] for t in tasks[:len(done)]
            if t['phase']==phase and t['range']['file']==source_index]
        assert [(part['offset'],part['length']) for part in chunks]==[(0,65536),(65536,1)]
    final=finish(tmp_path/'work',tmp_path)
    assert final.exit_code==0 and payload(final)['data']['observation']==read_plan_progress(root,pairs[0][0]['id'])
    assert inventory(root)==before


def test_read_only_plan_work_rejects_work_root_inside_project(tmp_path):
    root=tmp_path/'project';_,pairs=data(root);before=inventory(root)
    result=start(root,root/'scratch','coverage',[pairs[0][0]['id']])
    assert result.exit_code==7 and result.result is None
    assert inventory(root)==before


def test_large_native_merge_uses_the_same_full_plan_parser_across_checkpoint_windows(tmp_path):
    from support.plan_merge import versions,child,bind,PLAN,ENTRY,PATH
    from support.merge_preparation import store_for,finish as finish_merge
    from support.merge_resolution import PLAN_ID
    from specroad.merge.preparation import prepare_merge
    from specroad.storage.plan_markdown import parse_plan
    versions_data=versions()
    for values in versions_data:
        for number in range(10,34):
            value=child(number);values[value['id']]=value;values[PLAN]['children'].append(value['id'])
    versions_data[1][ENTRY]['title']='Independent left title'
    versions_data[2][ENTRY]['implemented']=True
    (tmp_path/'inputs').mkdir()
    sources,history,_=bind(tmp_path/'inputs',versions_data)
    assert len(parse_plan(sources.ours.files[PATH],path=PATH).projections)==26
    before=inventory(tmp_path/'inputs')
    expected=prepare_merge(sources,plan_id=PLAN_ID,history=history)
    store=store_for(tmp_path/'merge-work',sources,history)
    actual,code=finish_merge(store,1)
    assert code==0 and actual==expected and not actual['write_authorized']
    assert inventory(tmp_path/'inputs')==before


def test_analyzer_plan_request_preserves_long_native_description_through_work(tmp_path):
    from support.plan_language import project as language_project,PLAN,ENTRY
    from test_analyzer_work import early,finish as finish_analysis
    from test_analyzer_cli import BUILTIN
    root=tmp_path/'project'
    description=('The complete original plan remains available across every native checkpoint.\n'*3000)
    language_project(root,plan_changes={'description':description})
    before=inventory(root)
    first=early(['request','--project',str(root),'--analyzer',BUILTIN,'--subject',PLAN,
        '--subject',ENTRY,'--work-dir',str(tmp_path/'analyzer-work')],tmp_path)
    assert first.exit_code==8
    actual=payload(finish_analysis(tmp_path/'analyzer-work',tmp_path))['data']
    subjects=[r for r in actual['subjects'] if r['artifact_id']==PLAN and r['field_pointer']=='/description']
    assert len(subjects)==1 and subjects[0]['value']==description
    assert inventory(root)==before


def test_compact_progress_keeps_selection_and_snapshot_across_resume(tmp_path):
    from specroad.work.plan import outcome
    root, work = tmp_path / 'project', tmp_path / 'work'
    _, pairs = data(root, count=1, plans=1)
    target = pairs[0][0]['id']
    before = inventory(root)
    expected = read_plan_progress(root, target, summary_only=True)
    first = start(root, work, 'progress', [target, '--summary'])
    assert first.exit_code == 8 and first.result is None
    assert current(work).as_dict()['normalized_arguments']['options'] == {'--summary': True}
    finished = finish(work, tmp_path)
    assert payload(finished)['data']['observation'] == expected
    assert expected['completed_required'] == expected['total_required'] == 1
    assert expected['blockers'] == [] and 'sources' not in expected
    recorded_document, code = outcome(current(work))
    assert code == 0
    original = recorded_document['summary']['input_snapshot']
    proof = thaw(finished.details['input_snapshot'])
    assert proof == dict(format_version='plan-work-snapshot-summary-v1',
        snapshot_sha256=sha256(jcs({'files': original['files']})).hexdigest(),
        file_count=len(original['files']), live_project_revalidated=False, project_writes_performed=False)
    assert inventory(root) == before
