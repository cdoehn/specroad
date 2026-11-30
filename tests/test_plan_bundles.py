"""21.s.W: exact Markdown carriers, native closure and separate proof roles."""
import pytest
from specroad.bundles import prepare_project_bundle, prepare_partial_bundle, verify_bundle
from specroad.bundles.extraction import extract_bundle
from specroad.bundles._partial_read import partial_read_snapshot
from specroad.bundles._partial_graph import PartialGraph
from specroad.model.canonical import canonical_json_sha256
from support.plan_bundles import project, snapshot, selection
from support.plan_sources import PLAN, ENTRY
from support.read_only import inventory, no_write_attempts


def test_full_bundle_preserves_every_original_carrier_and_native_root(tmp_path):
    root=tmp_path/'origin';model=project(root);before=inventory(root)
    with no_write_attempts():
        bundle=prepare_project_bundle(root)
        proof=verify_bundle(bundle.source_bytes,expected_sha256=bundle.sha256)
    assert inventory(root)==before
    for source in model.plan_sources:
        assert bundle.files[source.path]==source.source_bytes
        row=next(r for r in bundle.manifest['entries'] if r['path']==source.path)
        assert row['sha256']==source.file_sha256 and row['media_type']=='application/octet-stream'
    assert not any(p.endswith('.json') for p in bundle.files if 'implementation-plans' in p)
    assert proof['model_root_verified'] and proof['closure_verified']
    assert not proof['write_authorized'] and not proof['approval_granted']
    extract_bundle(bundle.source_bytes,tmp_path/'copy',expected_sha256=bundle.sha256)
    assert snapshot(tmp_path/'copy').source_files==model.source_files


@pytest.mark.parametrize('reviewed',[False,True])
def test_partial_bundle_retains_whole_selected_plan_without_promoting_proof_context(tmp_path,reviewed):
    root=tmp_path/'origin';model=project(root,partial=True,reviewed=reviewed)
    with no_write_attempts():
        bundle=prepare_partial_bundle(root,selection())
        proof=verify_bundle(bundle.source_bytes)
    selected=next(s for s in model.plan_sources if s.projections[0].data['id']==PLAN)
    outside=next(s for s in model.plan_sources if s is not selected)
    assert bundle.files[selected.path]==selected.source_bytes
    assert outside.path not in bundle.files
    context='bundle-context/plan-sources/'+outside.projections[0].data['id']+'.md'
    assert (context in bundle.files)==reviewed
    if reviewed:
        assert bundle.files[context]==outside.source_bytes
        assert outside.path not in {r['path'] for r in bundle.manifest['excluded_contents']}
        boundary=next(b for b in bundle.manifest['boundary_references'] if b['source_id']==ENTRY)
        assert boundary['origin_target_sha256']==canonical_json_sha256(outside.projections[1].data)
    assert proof['validation_scope']=='partial_payload_model' and proof['closure_verified']
    assert not proof['write_authorized'] and not proof['approval_granted']
    extract_bundle(bundle.source_bytes,tmp_path/'partial',expected_sha256=bundle.sha256)
    read=partial_read_snapshot(tmp_path/'partial')
    members={r.identity.id for r in read.records}
    assert {PLAN,ENTRY} <= members
    assert not members.intersection({p.data['id'] for p in outside.projections})
    graph=PartialGraph(read)
    assert any(v.target.id==ENTRY and v.type=='contains' for v in graph.for_artifact(PLAN,direction='outgoing'))
    assert read.details['read_only'] and not read.details['project_complete']
    from specroad.bundles import BundleError
    with pytest.raises(BundleError):prepare_project_bundle(tmp_path/'partial')
