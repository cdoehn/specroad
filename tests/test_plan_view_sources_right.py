"""Plan comparison refusal, immutable pinned sources and saved input admission."""
import json
import pytest
from specroad.query.comparison_sources import ComparisonSourceSnapshot, compare_sources
from specroad.model.errors import ModelError
from specroad.model.canonical import canonical_json_bytes
from specroad.security import SafetyViolation
from specroad.storage.project import ProjectSource
from support.plan_views import supplied, PATH, PLAN, document_values
from support.git_objects import GitFixture
from support.model import put
from support.read_only import no_write_attempts, inventory
from support.records import ref
from test_plan_view_sources import put_files
from test_work_resume import recorded


@pytest.mark.parametrize('kind',['local','git'])
@pytest.mark.parametrize('change',['invalid','wrong_owner','foreign_prefix','unmigrated','link'])
def test_bad_original_carriers_never_disappear_from_comparison(tmp_path,kind,change):
    files = supplied().source_files; root=tmp_path/'source'
    if change=='invalid': files[PATH] = b'not a plan\n'
    elif change=='wrong_owner': files[PATH.replace(PLAN,PLAN[:-1]+'B')] = files.pop(PATH)
    elif change=='foreign_prefix':
        files[PATH.replace('SR-','OTHER-')] = files.pop(PATH).replace(b'SR-',b'OTHER-')
    elif change=='unmigrated':
        configuration=json.loads(files['specroad.json']);configuration['schema_version']='0.2.0'
        files['specroad.json']=canonical_json_bytes(configuration)
    if kind=='git':
        fixture=GitFixture(root)
        reference=fixture.commit({**files, **({PATH:('120000',b'../../foreign.md')} if change=='link' else {})})
    else:
        put_files(root,files);reference=None
        if change=='link':
            (tmp_path/'foreign.md').write_bytes(files[PATH]);(root/PATH).unlink();(root/PATH).symlink_to(tmp_path/'foreign.md')
    before=inventory(tmp_path)
    with no_write_attempts(allow_subprocess=kind == 'git'),pytest.raises((ModelError,SafetyViolation)):
        ComparisonSourceSnapshot(root,kind=kind,reference=reference)
    assert inventory(tmp_path)==before


def test_local_source_change_during_capture_is_rejected_without_writes(tmp_path,monkeypatch):
    put_files(tmp_path,supplied().source_files);before=inventory(tmp_path)
    original=ProjectSource.read_plan_bytes;seen=0
    def changing(self,path):
        nonlocal seen
        raw=original(self,path);seen+=1
        return raw if seen==1 else raw+b'\n'
    monkeypatch.setattr(ProjectSource,'read_plan_bytes',changing)
    with no_write_attempts(),pytest.raises(ModelError) as caught:ComparisonSourceSnapshot(tmp_path)
    assert caught.value.reason=='comparison_source_changed' and seen>=2
    assert inventory(tmp_path)==before


def test_git_source_keeps_pinned_plan_bytes_despite_unrelated_live_worktree(tmp_path):
    files=supplied().source_files;fixture=GitFixture(tmp_path/'git');commit=fixture.commit(files)
    put(fixture.root,PATH,b'not a Plan from the selected commit')
    before=inventory(tmp_path)
    with no_write_attempts(allow_subprocess=True):
        snapshot=ComparisonSourceSnapshot(fixture.root,kind='git',reference=commit)
        result=compare_sources(snapshot,snapshot).data
    assert not result['changed'] and result['plan_sources'][0]['plan_id']==PLAN
    assert dict(snapshot.resources)[PATH]==files[PATH] and inventory(tmp_path)==before


@pytest.mark.parametrize('change',['downgrade','empty','duplicate','misclassified','old_schema'])
def test_rehashed_saved_context_cannot_hide_or_reclassify_original_plan_inputs(recorded,change):
    from specroad.documents import _work_inputs
    from specroad.documents.work import _checked_plan, _sources, _REQUEST
    from specroad.work.manifest import create_work_manifest
    from specroad.work.resume import _runtime_build, WorkResumeError
    from specroad.work._data_contract import WorkManifestError
    from support.document_work import registry
    model,context,inputs=_work_inputs.capture(supplied(document_values()),ref('DOC'))
    if change=='downgrade': context['format_version']='document-work-inputs-v1'
    elif change=='empty':context['plan_sources']=[]
    elif change=='duplicate':context['plan_sources']*=2
    elif change=='misclassified':context['resources'].append(context['plan_sources'].pop())
    else:
        item=next(i for i in inputs if i['root_id']=='project' and i['path']=='specroad.json')
        config=json.loads(item['raw']);config['schema_version']='0.2.0';item['raw']=canonical_json_bytes(config)
    next(i for i in inputs if i['root_id']=='context')['raw']=canonical_json_bytes(context)
    candidate=create_work_manifest(registry(),_REQUEST,tool_build=_runtime_build(),
        source_bindings=_sources(context),inputs=inputs,units=_work_inputs.declarations(context,model.artifacts))
    with no_write_attempts(),pytest.raises((WorkResumeError,WorkManifestError,ModelError)):
        _checked_plan(candidate,registry(),_runtime_build())
