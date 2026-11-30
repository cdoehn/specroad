"""21.s.R: complete carriers under corruption, stale sources and read-only use."""
from copy import deepcopy
import pytest
from specroad.bundles import prepare_project_bundle, prepare_partial_bundle, verify_bundle
from specroad.bundles.extraction import extract_bundle
from specroad.bundles.container import encode_bundle
from specroad.bundles.errors import BundleError
from specroad.bundles._partial_read import partial_read_snapshot
from specroad.model.errors import ModelError
from specroad.model.paths import artifact_path
from specroad.storage.plan_markdown import parse_plan
from support.plan_bundles import project, selection
from support.plan_sources import PLAN, ENTRY
from support.read_only import inventory


@pytest.mark.parametrize('fault',['missing','changed','wrong-path','json-shadow','extra','malformed'])
def test_rehashed_partial_context_never_replaces_original_native_plan_proof(tmp_path,fault):
    root=tmp_path/'origin';model=project(root,partial=True,reviewed=True)
    bundle=prepare_partial_bundle(root,selection());files=bundle.files
    path=next(p for p in files if p.startswith('bundle-context/plan-sources/'))
    raw=files[path]
    if fault=='missing':del files[path]
    elif fault=='changed':
        head,tail=raw.split(b'## [ ] ',1)
        files[path]=head+b'## [ ] '+tail.replace(b'] ',b'] Foreign ',1)
    elif fault=='wrong-path':files[path.replace('.md','0.md')]=files.pop(path)
    elif fault=='json-shadow':
        files['bundle-context/boundary-targets/'+ENTRY+'.json']=b'{}';del files[path]
    elif fault=='extra':files['bundle-context/plan-sources/'+PLAN+'.md']=files[artifact_path('implementation_plan',PLAN,'SR')]
    else:files[path]=raw.replace(b'\n',b'\r\n')
    metadata={k:v for k,v in bundle.manifest.items() if k!='entries'}
    before=inventory(root)
    with pytest.raises((BundleError,ModelError)):
        verify_bundle(encode_bundle(metadata,files))
    assert inventory(root)==before


def test_partial_reader_binds_exact_carrier_bytes_and_never_invents_full_validation(tmp_path):
    root=tmp_path/'origin';project(root,partial=True)
    bundle=prepare_partial_bundle(root,selection());dest=tmp_path/'partial'
    extract_bundle(bundle.source_bytes,dest,expected_sha256=bundle.sha256)
    observation=partial_read_snapshot(dest)
    from specroad.documents._read_model import PartialDocumentModel
    from specroad.validation import validate_model
    model=PartialDocumentModel(observation)
    assert len(model.plan_sources)==1
    report=validate_model(model.documents,profile=model.profile,partial=observation,plan_sources=model.plan_sources)
    assert {PLAN,ENTRY} <= set(report.data['checked_ids'])
    assert not report.data['write_authorized'] and not report.data['approval_granted']
    before=inventory(dest)
    # Missing members are rejected by the existing native bundle binding.
    with pytest.raises(BundleError) as omitted:
        validate_model(model.documents,profile=model.profile,partial=observation)
    assert omitted.value.as_dict()=={'reason':'partial_sources_mismatch','code':'SRV002','exit_code':3}
    source=model.plan_sources[0]
    changed=parse_plan(source.source_bytes+b'\n',path=source.path)
    assert tuple(p.data for p in changed.projections)!=tuple(p.data for p in source.projections)
    with pytest.raises(BundleError) as different:
        validate_model(model.documents,profile=model.profile,partial=observation,plan_sources=[changed])
    assert different.value.as_dict()=={'reason':'partial_sources_mismatch','code':'SRV002','exit_code':3}
    # JSON whitespace changes carrier bytes without changing any projection.
    raw=source.source_bytes.replace(b'"artifact_type":',b'"artifact_type" :',1)
    byte_only=parse_plan(raw,path=source.path)
    assert byte_only.source_bytes!=source.source_bytes and byte_only.file_sha256!=source.file_sha256
    assert tuple(p.data for p in byte_only.projections)==tuple(p.data for p in source.projections)
    with pytest.raises(ModelError) as unbound:
        validate_model(model.documents,profile=model.profile,partial=observation,plan_sources=[byte_only])
    assert unbound.value.reason=='partial_plan_sources_mismatch'
    assert inventory(dest)==before


@pytest.mark.parametrize('change',['bytes','new-source','removed','link'])
def test_retained_bundle_observation_rejects_plan_inventory_changes(tmp_path,change):
    from specroad.bundles.project import _prepare
    from specroad.security import SafetyViolation
    root=tmp_path/'origin';model=project(root)
    _,_,verify=_prepare(root)
    source=model.plan_sources[0];path=root/source.path
    if change=='bytes':path.write_bytes(source.source_bytes+b'\n')
    elif change=='removed':path.unlink()
    elif change=='link':
        target=tmp_path/'original.md';path.rename(target);path.symlink_to(target)
    else:(path.parent/'foreign.txt').write_bytes(b'not a native carrier')
    with pytest.raises((ModelError,BundleError,SafetyViolation,OSError)):verify()
