"""A small Markdown carrier exercises both current and obsolete bindings."""
from hashlib import sha256
import json

from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.query.plan_impact import read_plan_impacts
from support.model import put
from support.native_plan_authoring import call, files
from support.plan_coverage import binding, pair, project
from support.records import record_value
from test_source_batch import PATH, RAW, sample, update, outcome, record


def test_repeated_import_preserves_carrier_and_only_real_change_needs_rebinding(tmp_path):
    seed = tmp_path / 'seed'
    mapping, target = sample(seed)
    original = record(seed, 'requirement', target)
    legacy = dict(locator=PATH + '#L2-L2', content_sha256=sha256(RAW).hexdigest(),
                  captured_at='2026-01-01T00:00:00Z')
    original.write_bytes(jcs(dict(json.loads(original.read_bytes()), provenance=[legacy])))
    put(seed, 'map.json', jcs(dict(mapping, migration='file-sha256-v1')))
    migrated = outcome(seed)
    assert migrated['source_map']['migration']['attach'] == 1
    assert migrated['source_map']['entries'][0]['status'] == 'provenance_only'
    requirement = json.loads(record(seed, 'requirement', target).read_bytes())
    source = json.loads(record(seed, 'source', mapping['source_id']).read_bytes())
    plan, entry = pair(3, [requirement], [binding(requirement, 3)])
    root = project(tmp_path / 'working', [(plan, entry)], [requirement],
                   artifacts=[record_value('document'), source])
    put(root, 'map.json', jcs(mapping))
    put(root, PATH, RAW)
    update(root, target, requirement['revision'])
    carrier = record(root, 'implementation_plan', plan['id'])
    before = files(root)
    for _ in range(2):
        repeat = outcome(root)
        assert repeat['no_change'] and not repeat['audit']['operations']
        assert repeat['source_map']['entries'][0]['status'] == 'unchanged'
        assert files(root) == before
    put(root, PATH, b'\n' + RAW)
    result = outcome(root)
    assert result['source_map']['entries'][0]['status'] == 'unchanged'
    assert len(result['audit']['operations']) == 1
    current = read_plan_impacts(root, target)
    assert current['plan_impact']['complete'] and current['plan_impacts'] == []
    req = record(root, 'requirement', target)
    assert req.read_bytes() == before[req.relative_to(root).as_posix()]
    put(root, PATH, RAW.replace(b'One', b'New'))
    update(root, target, requirement['revision'], [{'op': 'replace', 'path': '/title', 'value': 'New'}])
    result = outcome(root)
    assert result['source_map']['entries'][0]['status'] == 'content_changed'
    assert len(result['audit']['operations']) == 2
    impacts = read_plan_impacts(root, target)['plan_impacts']
    assert {r['entry_id'] for r in impacts} == {None, entry['id']}
    assert all(r['review_needed'] and 'requirement_binding_stale' in r['reasons'] for r in impacts)
    assert carrier.read_bytes() == before[carrier.relative_to(root).as_posix()]
    fields = dict(binding_ids=[entry['requirement_bindings'][0]['relation_id']],
                  reason='Reviewed changed section and title')
    assert call(root, 'plan.rebind', target=entry['id'], fields=fields)['write_state'] == 'committed'
    rebound = read_plan_impacts(root, target)
    assert rebound['plan_impact']['complete'] and rebound['plan_impacts'] == []
