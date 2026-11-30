"""21.s.R: authentic native packages keep original binding and recovery limits."""
from pathlib import Path
import pytest
from support.plan_transport import returned
from support.plan_bundles import snapshot
from support.transport_outbound import tree
from support.transport_receive import receive, diagnostic
from test_plan_transport import distribution


@pytest.mark.parametrize('route',[0,1],ids=['module','pyz'])
def test_relocated_sandbox_and_real_receipt_replay_keep_exact_plan_originals(tmp_path,distribution,route):
    handoff,package,proposal,_=returned(tmp_path,distribution,route=route,subproject=True,relocate=True)
    before=snapshot(handoff['origin']).source_files
    first=receive(handoff,package,distribution[route]);assert first['status']=='proposal_received' and first['patchharbor']['success'],diagnostic(first)
    current=tree(handoff['repository'])
    again=receive(handoff,package,distribution[1-route],name='replay',prior_result=first['patchharbor']['result_path'])
    assert again['status']=='proposal_received' and again['replayed'] and not again['applied'],diagnostic(again)
    assert tree(handoff['repository'])==current
    for path,raw in before.items():assert (handoff['origin']/path).read_bytes()==raw


@pytest.mark.parametrize('fault',['stale-plan','data','entrypoint','normative-payload','denied','interrupted'])
def test_real_plan_return_refuses_unauthorized_or_changed_inputs_without_fachwrites(tmp_path,distribution,fault):
    from test_transport_receive_right import repack
    from zipfile import ZipFile
    handoff,package,proposal,_=returned(tmp_path,distribution)
    root=handoff['origin']
    if fault=='stale-plan':
        source=snapshot(root).plan_sources[0];(root/source.path).write_bytes(source.source_bytes+b'\n')
    if fault in ('data','entrypoint'):
        suffix='/receive.sh' if fault=='entrypoint' else '/data/'
        repack(package,lambda entry,raw: b'foreign' if suffix in entry.filename else raw)
    if fault=='normative-payload':
        with ZipFile(package,'a') as archive:archive.writestr('spec/implementation-plans/foreign.md',b'foreign')
    before=snapshot(root).source_files
    script=''
    if fault=='interrupted':
        script="""
import specroad.transport.return_receive as receiving
def abort(*args,**kwargs):raise OSError('Synthetic interruption before draft write')
receiving.publish=abort
"""
    result=receive(handoff,package,distribution[1],transport_allow=fault!='denied',before=script)
    assert result['status'] in ('failed','refused'),diagnostic(result)
    assert snapshot(root).source_files==before and not (root/proposal.original.path).exists()
    if fault=='interrupted':
        again=receive(handoff,package,distribution[0],name='unknown-retry')
        assert again['status']=='refused' and again['reason']=='return_stage_without_complete_receipt',again
        assert snapshot(root).source_files==before
