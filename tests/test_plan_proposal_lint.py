"""Native shared-carrier lint and diff inputs retain every plan projection."""
from copy import deepcopy
from hashlib import sha256

import pytest

from specroad.graph.comparison_values import ComparisonInputs
from specroad.graph.plan_sources import records
from specroad.graph.relations import SourceRelations
from specroad.lint import lint_core
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.errors import ModelError
from specroad.model.paths import artifact_path
from specroad.query.semantic_diff import compare_semantic
from specroad.storage.plan_markdown import parse_plan
from support.plan_coverage import binding, pair, requirement
from support.plan_sources import block


def inputs(number=836):
    req = requirement(number)
    plan, entry = pair(number, [req], [binding(req, number)])
    path = artifact_path('implementation_plan', plan['id'], 'SR')
    raw = block('# [' + plan['display_id'] + '] Plan', plan)
    raw += block('## [ ] [' + entry['display_id'] + '] Work', entry)
    owners = records((parse_plan(raw, path=path),))
    ordinary = SourceRelations(jcs(req), path=artifact_path('requirement', req['id'], 'SR'))
    return (*owners, ordinary), req, plan, entry


def test_lint_checks_all_owners_of_one_carrier_without_approving_them():
    sources, req, plan, entry = inputs()
    report = lint_core(sources)
    assert report['core_checks_passed'] and report['checks_complete']
    assert report['diagnostics'] == []
    assert set(report['checked_ids']) == {req['id'], plan['id'], entry['id']}
    assert not report['approval_granted'] and not report['write_authorized']
    assert not report['project_complete'] and not report['review_status_checked']
    expected = {s.identity.id: (s.path, sha256(s.source_bytes).hexdigest()) for s in sources}
    assert {r['artifact_id']: (r['path'], r['sha256']) for r in report['source_bindings']} == expected


def test_lint_retains_derived_requirement_edges_when_rebuilding_sources():
    sources, _, _, _ = inputs()
    # The binding is stored in Markdown, not in the generic relations array.
    assert all(not s.data['relations'] for s in sources)
    with pytest.raises(ModelError, match='missing_relation_target'):
        lint_core(sources[:-1])


@pytest.mark.parametrize('collision', ['ordinary', 'different_plan', 'different_hash'])
def test_shared_path_requires_the_same_native_carrier_and_plan(collision):
    sources, req, _, _ = inputs()
    first, second, ordinary = sources
    if collision == 'ordinary':
        ordinary = SourceRelations(jcs(req), path=first.path)
    elif collision == 'different_plan':
        other, _, _, _ = inputs(837)
        second = other[0]
        object.__setattr__(second, 'path', first.path)
        object.__setattr__(second, 'carrier_sha256', first.carrier_sha256)
    else:
        object.__setattr__(second, 'carrier_sha256', '0' * 64)
    with pytest.raises(ModelError, match='core_lint_duplicate_source_path'):
        lint_core((first, second, ordinary))


def test_duplicate_owner_is_rejected_even_with_identical_carrier_binding():
    sources, _, _, _ = inputs()
    with pytest.raises(ModelError):
        lint_core((*sources, sources[0]))


def test_semantic_diff_validates_plan_fields_and_retains_exact_inventory():
    sources, _, _, entry = inputs()
    changed = []
    for source in sources:
        value = deepcopy(source.data)
        if value['id'] == entry['id']:
            value['title'] = 'Explicitly edited entry'
        changed.append(SourceRelations(jcs(value), path=source.path))
    before = ComparisonInputs('synthetic-plan-check', sources)
    after = ComparisonInputs('synthetic-plan-check', changed)
    result = compare_semantic(before, after).data
    assert result['changed'] and not result['full_semantic_validation']
    assert not result['approval_granted'] and not result['write_authorized']
    assert result['inventory_delta']['added_ids'] == result['inventory_delta']['removed_ids'] == []
    assert [row['artifact_id'] for row in result['changes']] == [entry['id']]
    assert [field['pointer'] for field in result['changes'][0]['fields']] == ['/title']


@pytest.mark.parametrize('kind', ['implementation_plan', 'plan_entry'])
def test_semantic_diff_does_not_accept_invalid_plan_fields(kind):
    sources, _, _, _ = inputs()
    invalid = []
    for source in sources:
        value = source.data
        if value['artifact_type'] == kind:
            value['children'] = 'not an ordered child inventory'
        invalid.append(SourceRelations(jcs(value), path=source.path))
    before = ComparisonInputs('synthetic-plan-check', sources)
    with pytest.raises(ModelError):
        compare_semantic(before, ComparisonInputs('synthetic-plan-check', invalid))
