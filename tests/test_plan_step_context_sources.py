"""Observe real files, including changes during step evaluation and delivery."""
from hashlib import sha256
import json
from pathlib import Path

from specroad.authoring.code_qualification import project_code_services
from specroad.cli.application import execute
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.model.canonical import canonical_json_bytes, canonical_json_sha256
from specroad.model.paths import artifact_path
from support.model import put
from support.native_plan_authoring import files
from support.plan_coverage import binding, pair, project, requirement
from support.plan_graph import aid, edge, put_value
from support.records import record_value
from test_plan_context import result


def _fixture(tmp_path, *links, large=False):
    req = requirement(1)
    if large:
        # Cross the native threshold with one field, without a large inventory.
        req['statement'] = 'x' * 262145
    req['relations'] = [edge(510 + i, 'implemented_by', item['id'])
                        for i, item in enumerate(links)]
    plan, entry = pair(2, [req], [binding(req, 2)])
    root = project(tmp_path / 'model', [(plan, entry)], [req, *links],
                   bundled=False, artifacts=[])
    return root, req, plan, entry


def _read(root, entry, *args, host=None):
    return execute(['plan', 'context', '--step', entry['id'], '--format', 'json', *args],
                   context_builder=host, cwd=root).result


def _failed(outcome, code):
    assert outcome.exit_code == code and outcome.diagnostics, outcome.as_dict()
    assert outcome.result is None and outcome.result_ref is None


def test_file_status_and_relocation_never_read_a_fallback_or_rewrite_sources(tmp_path):
    original = b'keep\n'
    digest = sha256(original).hexdigest()
    missing, changed, moved = [
        record_value('code_ref', id=aid('CODE', i), path=f'src/{i}.py', file_sha256=digest)
        for i in (1, 2, 3)]
    moved.update(reference_kind='line_range', start_line=1, end_line=1,
                 encoding='utf-8', selection_sha256=digest)
    root, _, _, entry = _fixture(tmp_path, missing, changed, moved)
    checkout = tmp_path / 'checkout'
    put(root, missing['path'], original)
    put(checkout, changed['path'], b'private source marker\n')
    new = b'first\nkeep\n'
    put(checkout, moved['path'], new)
    before = files(tmp_path)

    unbound = result(_read(root, entry))['context']
    assert 'code_ref' not in unbound['missing_links']
    assert len(unbound['code_references']) == 3
    assert {c['state'] for c in unbound['code_references']} == {'unknown'}
    payload = result(_read(root, entry, '--code-root', str(checkout)))
    raw = canonical_json_bytes(payload)
    assert b'private source marker' not in raw and str(checkout).encode() not in raw
    context = payload['context']
    assert context['model_sha256'] == unbound['model_sha256']
    checks = {c['id']: c for c in context['code_references']}
    absent, stale, relocated = [checks[c['id']] for c in (missing, changed, moved)]
    assert (absent['state'], absent['reason'], absent['file_sha256']) == ('missing', 'target_missing', None)
    assert (stale['state'], stale['reason']) == ('stale', 'file_changed')
    assert relocated['state'] == 'relocated' and relocated['file_sha256'] == sha256(new).hexdigest()
    assert relocated['new_position'] == dict(start_line=2, end_line=2)
    assert not context['progress']['stored_completed'] and files(tmp_path) == before


def test_invalid_code_record_and_link_escape_are_errors_not_freshness_states(tmp_path):
    code = record_value('code_ref')
    root, _, _, entry = _fixture(tmp_path, code)
    checkout = tmp_path / 'source'
    path = checkout / code['path']
    path.parent.mkdir(parents=True)
    target = put(tmp_path, 'outside', b'private\n')
    path.symlink_to(target)
    before = files(root)
    _failed(_read(root, entry, '--code-root', str(checkout)), 7)
    assert path.is_symlink() and target.read_bytes() == b'private\n' and files(root) == before
    put_value(root, dict(code, file_sha256='broken'))
    _failed(_read(root, entry), 3)


def test_same_size_model_edit_after_evaluation_rejects_the_step(tmp_path, monkeypatch):
    from specroad.graph import plan_step_context
    root, _, plan, entry = _fixture(tmp_path)
    path = root / artifact_path('implementation_plan', plan['id'], 'SR')
    before = path.read_bytes()
    after = before.replace(b' Work', b' Edit', 1)
    assert len(before) == len(after) and before != after
    compute = plan_step_context.step_context

    def change(*args, **kwargs):
        payload = compute(*args, **kwargs)
        path.write_bytes(after)
        return payload

    monkeypatch.setattr(plan_step_context, 'step_context', change)
    _failed(_read(root, entry), 6)
    assert path.read_bytes() == after


def test_large_step_is_complete_and_external_even_when_preview_is_empty(tmp_path, monkeypatch):
    root, req, plan, entry = _fixture(tmp_path, large=True)
    before = files(root)
    scratch = tmp_path / 'scratch'
    scratch.mkdir()
    monkeypatch.setenv('TMPDIR', str(scratch))
    outcome = _read(root, entry, '--limit', '0')
    assert outcome.exit_code == 0 and outcome.result is None
    ref = outcome.result_ref
    assert ref.result_schema == 'plan-step-context-v1' and ref.media_type == 'application/json'
    output = Path(ref.path)
    assert output.parent.parent == scratch and output.parent.stat().st_mode & 0o077 == 0
    raw = output.read_bytes()
    assert 262144 < len(raw) == ref.size and sha256(raw).hexdigest() == ref.sha256
    payload = json.loads(raw)
    assert raw == canonical_json_bytes(payload)
    assert payload['format_version'] == ref.result_schema
    context = payload['context']
    assert payload['context_sha256'] == canonical_json_sha256(context)
    assert context['model_sha256'] == canonical_json_sha256(context['sources'])
    assert payload['page'] == dict(offset=0, limit=0, total=3, node_ids=[])
    assert {n['id'] for n in context['nodes']} == {plan['id'], entry['id'], req['id']}
    assert next(n for n in context['nodes'] if n['id'] == req['id'])['artifact'] == req
    carrier, = context['plan_carriers']
    assert carrier['source'].encode() == before[carrier['path']] and files(root) == before


def test_private_result_directory_cannot_overlap_the_checkout(tmp_path, monkeypatch):
    root, _, _, entry = _fixture(tmp_path, large=True)
    checkout = tmp_path / 'checkout'
    checkout.mkdir()
    monkeypatch.setenv('TMPDIR', str(checkout))
    _failed(_read(root, entry, '--code-root', str(checkout)), 7)
    assert not list(checkout.iterdir())


def test_missing_code_appearing_during_publication_invalidates_host_binding(tmp_path, monkeypatch):
    from specroad.query import _plan_context_delivery
    code = record_value('code_ref')
    root, _, _, entry = _fixture(tmp_path, code, large=True)
    checkout = tmp_path / 'checkout'
    checkout.mkdir()
    services = project_code_services(checkout, None, explicit=True, model_root=root)
    host = InvocationContextBuilder(restore_services=services)
    scratch = tmp_path / 'scratch'
    scratch.mkdir()
    monkeypatch.setenv('TMPDIR', str(scratch))
    publish = _plan_context_delivery.publish_context

    def change(*args, **kwargs):
        reference = publish(*args, **kwargs)
        put(checkout, code['path'], b'arrived\n')
        return reference

    monkeypatch.setattr(_plan_context_delivery, 'publish_context', change)
    _failed(_read(root, entry, host=host), 6)
    assert (checkout / code['path']).read_bytes() == b'arrived\n'
    # Existing private files remain owned by the caller, even on failed handoff.
    assert len(list(scratch.rglob('context.json'))) == 1
