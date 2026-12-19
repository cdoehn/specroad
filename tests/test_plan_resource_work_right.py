"""21.u.R: owned originals, partial metadata and relocation through real Work."""
from hashlib import sha256
import json
from pathlib import Path
import shutil

import pytest

from specroad.changes._lock_files import LockFiles
from specroad.cli.application import dispatch_result
from specroad.cli.commands import builtin_registry
from specroad.cli.results import thaw
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.storage.archive import ArchiveError
from specroad.storage.plan_markdown import parse_plan
from specroad.work.open_existing import open_existing_work
from specroad.work.packages import export_work_package, restore_work_package
from specroad.work.plan import checked
from support.read_only import inventory
from support.plan_sources import block, metadata, token
from support.plan_models import plan, entry
from test_plan_resource_work import data, start, tick, current, finish, payload, recorded


def until(path, cwd, predicate):
    store=open_existing_work(path,registry=builtin_registry())
    for _ in range(600):
        value=store.read()
        if predicate(checked(value)):return current(path)
        result=dispatch_result(['work','resume',str(path),'--step-wall-ms','1'],cwd=cwd,consumption=tick())
        assert result.exit_code==8 and result.result is None,result.as_dict()
    raise AssertionError('Finite input did not reach its declared checkpoint')


def context_fixture(tmp_path,*,large=False):
    root=tmp_path/'project';reqs,pairs=data(root,count=4,plans=2)
    if large:
        carrier=root/'spec/implementation-plans'/f"{pairs[0][0]['id']}.md"
        carrier.write_bytes(carrier.read_bytes()+('Stable literal context. '*7500+'\n').encode())
    request=tmp_path/'selection.json'
    selection=dict(format_version='plan-context-request-v1',requirement_ids=[r['id'] for r in reqs])
    request.write_bytes(jcs(selection))
    from specroad.query.plan_context import read_plan_context
    expected=payload(read_plan_context(root,selection,limit=0))
    first=start(root,tmp_path/'work','context',['--input',str(request),'--limit','0'])
    assert first.exit_code==8,first.as_dict()
    return root,request,expected


def test_zero_padded_preview_survives_file_selection_and_resume(tmp_path):
    root, work = tmp_path / 'project', tmp_path / 'work'
    reqs, _ = data(root, count=1, plans=1)
    selection = dict(format_version='plan-context-request-v1', requirement_ids=[reqs[0]['id']])
    request = tmp_path / 'selection.json'
    request.write_bytes(jcs(selection))
    first = start(root, work, 'context', ['--input', str(request), '--offset', '0' * 5000 + '1',
                                         '--limit', '1'])
    assert first.exit_code == 8 and first.result is None, first.as_dict()
    actual = payload(finish(work, tmp_path))['data']
    from specroad.query.plan_context import read_plan_context
    expected = payload(read_plan_context(root, selection, offset=1, limit=1))
    assert actual == expected and len(actual['page']['node_ids']) == 1


def test_metadata_itself_checkpoints_before_any_projection_and_keeps_all_original_bytes(tmp_path):
    root=tmp_path/'project';_,pairs=data(root,count=1,plans=1)
    p,e=pairs[0];path='spec/implementation-plans/'+p['id']+'.md'
    encoded=json.dumps(metadata(p),indent=2).replace('\n','\n'*10)
    raw=block('# ['+p['display_id']+'] Plan',p,encoded=encoded)+block('## [ ] ['+e['display_id']+'] Work',e)
    (root/path).write_bytes(raw)
    before=inventory(root)
    result=start(root,tmp_path/'work','progress',[p['id']]);assert result.exit_code==8
    checkpoint=until(tmp_path/'work',tmp_path,lambda c:any(t['phase']=='scan' and c[3][t['key']]['metadata'] is not None
        for t in c[1][:len(c[2])]))
    _,tasks,done,evidence=checked(checkpoint)
    state=evidence[tasks[len(done)-1]['key']]
    assert state['line']==128 and state['byte_offset']>0
    assert state['records']==[] and state['closed_records']==[] and not state['complete']
    assert not any(key.startswith('compile:') for key in evidence)
    final=finish(tmp_path/'work',tmp_path)
    assert final.exit_code==0 and payload(final)['data']['observation']['sources']
    assert inventory(root)==before and (root/path).read_bytes()==raw


def test_sealed_context_survives_export_restore_and_total_loss_of_original_paths(tmp_path):
    root,request,expected=context_fixture(tmp_path)
    checkpoint=until(tmp_path/'work',tmp_path,lambda c:'seal' in c[3])
    saved=inventory(root)
    store=open_existing_work(tmp_path/'work',registry=builtin_registry())
    raw=export_work_package(store)
    assert inventory(root)==saved
    original_id=checkpoint.as_dict()['work_id']
    shutil.rmtree(root);shutil.rmtree(tmp_path/'work');request.unlink()
    restored=restore_work_package(raw,expected_sha256=sha256(raw).hexdigest(),
        registry=builtin_registry(),protected_roots=(),directory=tmp_path/'relocated')
    assert restored.read().as_dict()['work_id']==original_id
    result=finish(tmp_path/'relocated',tmp_path)
    assert payload(result)['data']==expected and not root.exists()
    assert result.details['input_snapshot']['live_project_revalidated'] is False
    assert result.details['input_snapshot']['project_writes_performed'] is False


def test_unsealed_work_cannot_be_exported_as_a_self_contained_package(tmp_path):
    root=tmp_path/'project';_,pairs=data(root,count=1,plans=1)
    result=start(root,tmp_path/'work','progress',[pairs[0][0]['id']]);assert result.exit_code==8
    store=open_existing_work(tmp_path/'work',registry=builtin_registry());before=inventory(tmp_path)
    with LockFiles(root) as held:
        held.acquire()
        busy = dispatch_result(['work', 'resume', str(tmp_path/'work')], cwd=tmp_path)
        assert busy.exit_code == 6 and busy.details['preflight']['reason'] == 'project_in_use'
        assert inventory(tmp_path) == before
    with pytest.raises(ArchiveError,match='plan_work_snapshot_incomplete'):
        export_work_package(store)
    assert inventory(tmp_path)==before
    result=dispatch_result(['work','export',str(tmp_path/'work'),'--output',str(tmp_path/'forbidden.zip')],cwd=tmp_path)
    assert result.exit_code==6 and not (tmp_path/'forbidden.zip').exists()


def test_after_seal_live_edits_do_not_relabel_the_owned_snapshot(tmp_path):
    root,request,expected=context_fixture(tmp_path)
    until(tmp_path/'work',tmp_path,lambda c:'seal' in c[3])
    carrier=next((root/'spec/implementation-plans').glob('*.md'))
    carrier.write_bytes(carrier.read_bytes()+b'new independent project prose\n')
    request.write_bytes(b'changed later request')
    before=inventory(root)
    with LockFiles(root) as held:
        held.acquire()
        result=finish(tmp_path/'work',tmp_path)
    assert payload(result)['data']==expected and inventory(root)==before
    evidence=thaw(result.details['input_snapshot'])
    bound=next(row for row in evidence['files'] if row['path']==carrier.relative_to(root).as_posix())
    assert bound['sha256']!=sha256(carrier.read_bytes()).hexdigest()
    assert evidence['snapshot_sha256']==sha256(jcs({'files':list(evidence['files'])})).hexdigest()


@pytest.mark.parametrize('change',['missing_root','invalid_configuration','removed_configuration','removed_carrier'])
def test_needed_source_change_before_sealing_is_a_conflict_not_a_partial_plan(tmp_path,change):
    root=tmp_path/'project';_,pairs=data(root,count=1,plans=1)
    result=start(root,tmp_path/'work','progress',[pairs[0][0]['id']]);assert result.exit_code==8
    if change=='missing_root':shutil.rmtree(root)
    elif change=='invalid_configuration':(root/'specroad.json').write_bytes(b'not JSON')
    elif change=='removed_configuration':(root/'specroad.json').unlink()
    else:next((root/'spec/implementation-plans').glob('*.md')).unlink()
    result=finish(tmp_path/'work',tmp_path)
    assert result.exit_code==6 and result.result is None,result.as_dict()
    assert current(tmp_path/'work').as_dict()['state']=='running'


def test_late_unclosed_metadata_never_returns_a_valid_empty_or_prefix_plan(tmp_path):
    root=tmp_path/'project';_,pairs=data(root,count=1,plans=1)
    p,e=pairs[0];carrier=root/'spec/implementation-plans'/f"{p['id']}.md"
    carrier.write_bytes(carrier.read_bytes()+b'\n## [ ] [BROKEN] Missing end\n```specroad-entry-v1\n'+b'\n'*300+b'{')
    before=inventory(root)
    first=start(root,tmp_path/'work','progress',[p['id']]);assert first.exit_code==8
    result=finish(tmp_path/'work',tmp_path)
    assert result.exit_code==3 and result.result is None
    assert 'plan_unclosed_metadata' in json.dumps(result.as_dict())
    assert inventory(root)==before


def test_deep_native_lists_keep_all_ancestors_and_original_spans(tmp_path):
    root=tmp_path/'project';_,pairs=data(root,count=1,plans=1)
    p,_=pairs[0];chunks=[block('# ['+p['display_id']+'] Plan',p)]
    for n in range(160):
        e=entry();e.update(id='SR-PENTRY-'+token(n+1000),parent_relation_id='REL-'+token(n+1000))
        chunks.append(block('  '*n+'- [ ] [D'+str(n)+'] Native entry',e,indent=2*n+2,
            encoded=json.dumps(metadata(e),separators=(',',':'))))
    raw=b''.join(chunks);path='spec/implementation-plans/'+p['id']+'.md';(root/path).write_bytes(raw)
    first=start(root,tmp_path/'work','progress',[p['id']]);assert first.exit_code==8
    result=finish(tmp_path/'work',tmp_path)
    assert result.exit_code==0,result.as_dict()
    source=parse_plan(raw,path=path)
    assert len(source.projections)==161
    assert source.projections[-1].data['parent_id']=='SR-PENTRY-'+token(1158)
    _,_,_,evidence=checked(current(tmp_path/'work'))
    values=next(value['projections'] for key,value in evidence.items() if key.startswith('compile:'))
    assert len(values)==161 and values[-1]['parent_id']=='SR-PENTRY-'+token(1158)
    assert (root/path).read_bytes()==raw


def test_large_complete_context_is_spooled_and_verified_without_sampling(tmp_path):
    root,_,expected=context_fixture(tmp_path,large=True)
    result=finish(tmp_path/'work',tmp_path)
    assert result.exit_code==0 and result.result is None and result.result_ref is not None,result.as_dict()
    result.result_ref.verify()
    assert payload(result)['data']==expected
    assert len(expected['context']['selected_requirement_ids'])==4
    assert len(expected['context']['plan_carriers'])==2
    assert Path(result.result_ref.path).is_relative_to(root) is False


def test_nanosecond_source_change_with_unchanged_bytes_is_not_rounded_away(tmp_path):
    import os
    root=tmp_path/'project';_,pairs=data(root,count=1,plans=1)
    carrier=root/'spec/implementation-plans'/f"{pairs[0][0]['id']}.md"
    stamp=1700000000000000001
    os.utime(carrier,ns=(stamp,stamp))
    assert carrier.stat().st_mtime_ns==stamp
    before=inventory(root)
    first=start(root,tmp_path/'work','progress',[pairs[0][0]['id']])
    assert first.exit_code==8,first.as_dict()
    assert inventory(root)==before
    # Both values round to the same binary64 number; original bytes do not change.
    os.utime(carrier,ns=(stamp,stamp+1))
    assert carrier.stat().st_mtime_ns==stamp+1
    result=finish(tmp_path/'work',tmp_path)
    assert result.exit_code==6 and result.result is None,result.as_dict()
    assert inventory(root)==before
    assert current(tmp_path/'work').as_dict()['state']=='running'
