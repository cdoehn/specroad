"""Tiny real projects exercise the native writer, proposal route and section selection."""
import json
from hashlib import sha256

from specroad.cli.application import execute
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from support.linked_authoring import linked_project
from support.model import put
from support.native_plan_authoring import ALLOW, files, proposal_input
from support.plan_coverage import requirement
from support.records import record_value
from support.scenario_authoring import run_as_author

PATH = 'sources/input.md'
RAW = b'# Scope\r\n[A] One\r\n[B] Two\r\nLimit 4\r\n'
COMMAND = ['change', 'batch', '--input', 'batch.json', '--source-map', 'map.json']


def sample(root):
    source = record_value('source', locator=PATH, extensions={'other.owner': 1})
    req = requirement(1)
    linked_project(root, [source, req])
    mapping = dict(format_version='specroad-source-map-v1', source_id=source['id'], path=PATH,
                   method=dict(name='reader', version='1'),
                   regions={'scope': {'start': '# '}, 'a': {'start': '[A]'}, 'limit': {'start': 'Limit '}},
                   entries={'entry-a': dict(target=req['id'], region='a', parents=['scope'], dependencies=['limit'])})
    put(root, PATH, RAW)
    put(root, 'map.json', jcs(mapping))
    update(root, req['id'], 1)
    return mapping, req['id']


def update(root, target, revision, patch=()):
    put(root, 'batch.json', jcs({'operations': [dict(command_id='artifact.update', target=target,
                                                     expected_revision=revision, patch=list(patch))]}))


def record(root, kind, identity):
    return root / artifact_path(kind, identity, 'SR')


def outcome(root, *args):
    response = run_as_author(root, [*COMMAND, *args])
    assert response.exit_code == 0, response.as_dict()
    from specroad.cli.result_schemas import validate_result_document
    from specroad.cli.results import thaw
    validate_result_document('native-authoring-command-v1', thaw(response.result))
    return response.result['outcome']


def test_import_replay_and_unrelated_edits_preserve_the_original_snapshot(tmp_path):
    root = tmp_path / 'p'
    mapping, target = sample(root)
    req = record(root, 'requirement', target)
    source = record(root, 'source', mapping['source_id'])
    before = files(root)
    preview = outcome(root, '--dry-run')
    assert preview['source_map']['entries'][0]['status'] == 'provenance_only'
    assert files(root) == before
    assert outcome(root, '--request-id', 'first')['write_state'] == 'committed'
    assert outcome(root, '--jobs', '2', '--request-id', 'first')['replayed']
    captured = req.read_bytes()
    proof = json.loads(captured)['provenance'][-1]
    assert proof['content_sha256'] == sha256(b'[A] One\r\n').hexdigest()
    data = proof['extensions']['specroad.section']
    assert data['snapshot'] == 0 and data['entry'] == 'entry-a'
    assert data['parents'][0]['sha256'] == sha256(b'# Scope\r\n').hexdigest()
    assert data['dependencies'][0]['sha256'] == sha256(b'Limit 4\r\n').hexdigest()
    assert sha256(RAW).hexdigest().encode() not in captured
    assert run_as_author(root, COMMAND).exit_code != 0  # old revision, even on a no-op
    update(root, target, 2)
    stable = files(root)
    repeat = outcome(root)
    assert repeat['no_change'] and not repeat['audit']['operations'] and files(root) == stable
    moved = b'\n' + RAW.replace(b'Two', b'Three')
    put(root, PATH, moved)
    assert run_as_author(root, [*COMMAND, '--request-id', 'first']).exit_code == 6
    result = outcome(root, '--summary')
    entry, = result['source_map']['entries']
    assert entry['status'] == 'unchanged' and entry['start_line'] == entry['end_line'] == 3
    assert result['operation_count'] == 1 and req.read_bytes() == captured
    ext = json.loads(source.read_bytes())['extensions']
    assert ext['other.owner'] == 1
    assert ext['specroad.source-inventory']['states'] == [sha256(v).hexdigest() for v in (RAW, moved)]


def test_preview_separates_content_from_provenance_and_reports_ambiguous_targets(tmp_path):
    root = tmp_path / 'p'
    mapping, target = sample(root)
    update(root, target, 1, [dict(op='replace', path='/title', value='Changed')])
    preview = outcome(root, '--dry-run', '--summary')
    assert preview['source_map']['entries'][0]['status'] == 'content_changed'
    put(root, PATH, RAW + b'[A] Duplicate')
    before = files(root)
    response = run_as_author(root, COMMAND)
    assert response.exit_code == 6, response.as_dict()
    entry, = response.details['diagnostic']['source_map']['entries']
    assert (entry['target'], entry['status'], entry['reason']) == (target, 'needs_review', 'ambiguous_anchor')
    assert files(root) == before


def test_named_create_in_an_ai_proposal_binds_the_allocated_id_without_a_direct_write(tmp_path):
    root = tmp_path / 'p'
    mapping, _ = sample(root)
    mapping['entries']['entry-a']['target'] = '@first'
    put(root, 'map.json', jcs(mapping))
    put(root, 'batch.json', jcs({'operations': [{'command_id': 'artifact.create', 'as': 'first',
        'artifact_type': 'goal', 'fields': dict(title='Offline', statement='Read offline', owner='team')}]}))
    put(root, 'why.json', jcs(proposal_input()))
    host = InvocationContextBuilder(publication_authority=ALLOW)
    args = [*COMMAND, '--actor-type', 'ai', '--actor-id', 'writer', '--request-id', 'first', '--summary', '--format', 'json']
    before = files(root)
    assert execute(args, cwd=root, context_builder=host).result.exit_code == 7
    assert files(root) == before
    args += ['--as-proposal', '--proposal-input', 'why.json']
    response = execute(args, cwd=root, context_builder=host).result
    assert response.exit_code == 0, response.as_dict()
    summary = response.result['outcome']
    identity = summary['aliases']['first']
    assert summary['source_map']['entries'][0]['target'] == identity
    assert summary['proposal_id'] and not summary['approval_granted']
    assert not record(root, 'goal', identity).exists()
    source = record(root, 'source', mapping['source_id'])
    assert source.read_bytes() == before[source.relative_to(root).as_posix()]
