"""Source identity, explicit legacy import and late publication conflicts."""
from copy import deepcopy
from hashlib import sha256
import json

import pytest

from specroad.authoring.source_batch import SectionConflict, _known
from specroad.authoring.source_migration import migration_status
from specroad.authoring.source_sections import FORMAT, INVENTORY, SECTION, observe, resolve
from specroad.changes import PublicationAuthority
from specroad.cli.results import thaw
from specroad.model.canonical import canonical_json_bytes as jcs
from support.model import put
from support.native_plan_authoring import files
from support.scenario_authoring import run_as_author
from test_source_batch import COMMAND, PATH, RAW, sample, update, outcome, record


def test_byte_identity_excludes_relocation_and_distinguishes_context_and_method():
    mapping = dict(method={'name': 'extractor', 'version': '2'},
        regions={'parent': {'start': '# '}, 'one': {'start': '[1]', 'end': '[/1]'},
                 'two': {'start': '[2]', 'end': '[/2]'}, 'limit': {'start': 'Limit '}},
        entries={'k': dict(target='record', region='one', parents=['parent'], dependencies=['limit'])})
    body = b'# Scope\n[1]\nSame\n[/1]\n[2]\nSame\n[/2]\nLimit 4\n'

    def read(raw, spec=mapping):
        return observe(spec, resolve(raw, spec['regions']), 'k')

    info, old = read(body)
    assert (info['start_line'], info['end_line']) == (2, 4)
    shifted, binding = read(b'\n\n# Scope\n[2]\nSame\n[/2]\n[1]\nSame\n[/1]\nLimit 4\n')
    assert binding == old and shifted['start_line'] == 7
    assert old['region']['sha256'] == sha256(b'[1]\nSame\n[/1]\n').hexdigest()
    for before, after, key in [(b'Scope', b'Revised', 'parents'), (b'4', b'6', 'dependencies'),
                               (b'Same', b'Different', 'region')]:
        _, changed = read(body.replace(before, after, 1))
        assert {k for k in old if old[k] != changed[k]} == {key}
    other = deepcopy(mapping)
    other['method']['version'] = '3'
    assert read(body, other)[1] != old
    other = deepcopy(mapping)
    other['entries']['k']['region'] = 'two'
    assert read(body, other)[1] != old
    for raw, reason in [(body.replace(b'[1]', b'[0]'), 'missing_anchor'),
                        (body + b'Limit 9\n', 'ambiguous_anchor'),
                        (body.replace(b'[/1]\n', b'').replace(b'[1]', b'[/1]\n[1]'), 'reversed_range')]:
        observed, binding = read(raw)
        assert observed['status'] == 'needs_review' and observed['reason'] == reason and binding is None


def test_whole_file_migration_checks_original_locator_and_digest_before_any_write(tmp_path):
    root = tmp_path / 'p'
    mapping, target = sample(root)
    file = record(root, 'requirement', target)
    legacy = dict(locator=PATH + '#L2-L2', content_sha256=sha256(RAW).hexdigest(),
                  captured_at='2026-01-01T00:00:00Z')
    file.write_bytes(jcs(dict(json.loads(file.read_bytes()), provenance=[legacy])))
    mapping['migration'] = 'file-sha256-v1'
    put(root, 'map.json', jcs(mapping))
    put(root, PATH, RAW + b'\n')
    before = files(root)
    refused = run_as_author(root, COMMAND)
    assert refused.exit_code == 6 and files(root) == before
    assert refused.details['diagnostic']['source_map']['entries'][0]['reason'] == 'legacy_original_changed'
    put(root, PATH, RAW)
    before = files(root)
    preview = outcome(root, '--dry-run')['source_map']['migration']
    assert preview['attach'] == 1 and files(root) == before
    assert outcome(root, '--request-id', 'attach')['write_state'] == 'committed'
    assert outcome(root, '--request-id', 'attach')['replayed']
    old, proof = json.loads(file.read_bytes())['provenance']
    assert old == legacy and proof['content_sha256'] == sha256(b'[A] One\r\n').hexdigest()
    update(root, target, 2)
    before = files(root)
    repeat = outcome(root)
    assert repeat['source_map']['migration']['already_bound'] == 1
    assert repeat['no_change'] and files(root) == before


def test_saved_plan_refuses_original_changed_after_preview(tmp_path):
    root = tmp_path / 'p'
    sample(root)
    plan = outcome(root, '--dry-run', '--request-id', 'later')['plan']
    put(root, 'saved.json', jcs(thaw(plan)))
    command = ['change', 'apply', 'saved.json', '--request-id', 'later']
    before = files(root)
    valid = run_as_author(root, [*command, '--dry-run'])
    assert valid.exit_code == 0, valid.as_dict()
    forced = run_as_author(root, [*command, '--force', '--force-reason', 'synthetic attempt'])
    assert forced.exit_code == 7, forced.as_dict()
    assert files(root) == before
    put(root, PATH, RAW.replace(b'One', b'New'))
    before = files(root)
    result = run_as_author(root, command)
    assert result.exit_code == 6, result.as_dict()
    assert result.details['diagnostic']['reason'] == 'source_map_original_changed'
    assert files(root) == before


def test_legacy_migration_requires_one_exact_proof_and_never_rebinds():
    digest = sha256(RAW).hexdigest()
    locator = PATH + '#L2-L2'
    proof = dict(locator=locator, content_sha256=digest)
    mapping = dict(source_id='src', path=PATH)

    def problem(proofs, *, bound=False):
        observed = dict(start_line=2, end_line=2)
        return migration_status(dict(provenance=proofs), mapping, digest, observed, bound, True)

    assert problem([]) == problem([proof, proof]) == 'legacy_proof_missing_or_ambiguous'
    assert problem([dict(proof, locator=PATH + '#L3-L3')]) == 'legacy_location_changed'
    assert problem([dict(proof, source_id='another')]) == 'legacy_original_changed'
    assert problem([proof], bound=True) == 'migration_would_rebind'
    assert problem([dict(source_id='src', content_sha256=digest)]) is None


def test_conflicting_persisted_identities_name_every_affected_target():
    digest = sha256(RAW).hexdigest()
    source = dict(id='s', extensions={INVENTORY: dict(states=[digest])})
    binding = dict(entry='a', format_version=FORMAT, snapshot=0, region=dict(sha256=digest))
    proof = dict(source_id='s', content_sha256=digest, extensions={SECTION: binding})
    records = {k: dict(id=k, provenance=[proof]) for k in ('second', 'first', 'third')}
    with pytest.raises(SectionConflict) as error:
        _known(records, source, dict(entries=[]))
    rows = error.value.diagnostic()['source_map']['entries']
    assert [(row['entry'], row['target']) for row in rows] == [('a', k) for k in sorted(records)]
    assert all(row['status'] == 'needs_review' and row['reason'] == 'duplicate_binding' for row in rows)


def test_same_length_original_edit_during_authorization_prevents_publication(tmp_path):
    root = tmp_path / 'p'
    sample(root)
    before = files(root)
    changed = RAW.replace(b'One', b'New')

    def authorize(request):
        put(root, PATH, changed)
        return True

    authority = PublicationAuthority('source-test', '1', authorize)
    response = run_as_author(root, COMMAND, authority=authority)
    assert response.exit_code == 6, response.as_dict()
    assert files(root) == {**before, PATH: changed}
