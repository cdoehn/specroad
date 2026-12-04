"""One authored original must survive preview, publication, restart, export and replay."""
import json

from specroad.bundles import BundleContainer, prepare_project_bundle, verify_bundle
from specroad.cli.application import dispatch_result
from specroad.model.paths import artifact_path
from support.native_plan_authoring import files, setup
from support.plan_coverage import requirement
from support.records import record_value
from test_native_authoring_cli import run


def test_preview_edit_reopen_bundle_and_retry_share_the_same_requirement(tmp_path):
    original = requirement(1)
    root = setup(tmp_path/'project', with_plan=False,
                 artifacts=[record_value('document'), original])
    path = artifact_path('requirement', original['id'], 'SR')
    edit = ['artifact', 'update', original['id'], '--expected-revision', '1',
            '--set', '/title="Published title"', '--request-id', 'scenario-edit']
    before = files(root)
    preview = run(root, [*edit, '--dry-run'])
    assert preview.exit_code == 0 and files(root) == before
    published = run(root, edit)
    assert published.exit_code == 0, published.as_dict()
    after = files(root)
    stored = json.loads(after[path])
    assert stored['id'] == original['id'] and stored['revision'] == 2
    assert stored['title'] == 'Published title' and stored['statement'] == original['statement']
    shown = dispatch_result(['artifact', 'show', original['id'], '--project', str(root)], cwd=tmp_path)
    assert shown.exit_code == 0 and shown.as_dict()['result']['artifact'] == stored
    bundle = prepare_project_bundle(root, exclude_operational_receipts=True)
    checked = verify_bundle(bundle.source_bytes, expected_sha256=bundle.sha256)
    assert checked['model_root_verified'] and not checked['approval_granted']
    assert BundleContainer(bundle.source_bytes).files[path] == after[path]
    replay = run(root, edit)
    assert replay.exit_code == 0 and replay.result['outcome']['replayed']
    assert files(root) == after


def test_denied_and_stale_edits_preserve_the_last_published_revision(tmp_path):
    original = requirement(1)
    root = setup(tmp_path/'project', with_plan=False,
                 artifacts=[record_value('document'), original])
    edit = ['artifact', 'update', original['id'], '--expected-revision', '1',
            '--set', '/title="Published title"']
    before = files(root)
    denied = run(root, edit, authority=None)
    assert denied.exit_code == 7 and files(root) == before
    published = run(root, [*edit, '--request-id', 'scenario-edit'])
    assert published.exit_code == 0, published.as_dict()
    after = files(root)
    stale = run(root, [*edit[:-1], '/title="Obsolete title"', '--request-id', 'scenario-stale'])
    assert stale.exit_code == 3, stale.as_dict()
    stored = json.loads(after[artifact_path('requirement', original['id'], 'SR')])
    assert stored['title'] == 'Published title' and stored['revision'] == 2
    assert files(root) == after


def test_local_and_transferred_project_allocate_independent_artifacts(tmp_path):
    from specroad.model.canonical import canonical_json_bytes
    from support.analyzer_roundtrip import install_owned_files
    from support.domain import domain_value

    local = setup(tmp_path/'origin', with_plan=False, artifacts=[record_value('document')])
    archive = prepare_project_bundle(local, exclude_operational_receipts=True)
    assert verify_bundle(archive.source_bytes, expected_sha256=archive.sha256)['model_root_verified']
    remote = tmp_path/'recipient'
    install_owned_files(remote, BundleContainer(archive.source_bytes).files)
    source = domain_value('goal')
    generated = {'schema_version', 'id', 'id_scheme', 'artifact_type', 'revision', 'maturity',
                 'created_at', 'created_by', 'updated_at', 'updated_by'}
    fields = canonical_json_bytes({k: v for k, v in source.items() if k not in generated})
    ids = []
    for project, request_id in ((local, 'local-create'), (remote, 'offline-create')):
        (project/'input.json').write_bytes(fields)
        command = ['artifact', 'create', 'goal', '--input', 'input.json', '--request-id', request_id]
        write = run(project, command)
        assert write.exit_code == 0, write.as_dict()
        identity, = write.result['outcome']['audit']['created_ids']
        ids.append(identity)
        saved = files(project)
        goal = json.loads(saved[artifact_path('goal', identity, 'SR')])
        assert goal['id_scheme'] == 'random128-v1' and goal['statement'] == source['statement']
        replay = run(project, command)
        assert replay.exit_code == 0 and replay.result['outcome']['replayed']
        assert files(project) == saved
    assert ids[0] != ids[1]
    assert not (local/artifact_path('goal', ids[1], 'SR')).exists()
    assert not (remote/artifact_path('goal', ids[0], 'SR')).exists()
