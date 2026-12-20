"""Each report owns its profile decisions and output row dictionaries."""
from unittest.mock import patch

from specroad.authoring import relation_status
from specroad.graph import _relation_status_projection as projection
from specroad.model.canonical import canonical_json_bytes
from support.read_only import no_write_attempts
from support.reference_project import records
from support.targets import model


def test_shared_endpoints_and_selectors_match_independent_rows():
    supplied = model(records(3, requirements=1))
    policy = type(supplied.profile)
    severity = policy.relation_review_severity

    def individual(values, *context):
        return [projection.project_rows([value], *context)[0] for value in values]

    with no_write_attempts():
        with patch.object(relation_status, 'project_rows', individual):
            expected = relation_status.relation_status_report(supplied, strict=True)
        with patch.object(policy, 'relation_review_severity', autospec=True, side_effect=severity) as selectors, \
             patch.object(projection, '_endpoint', wraps=projection._endpoint) as endpoints:
            actual = relation_status.relation_status_report(supplied, strict=True)
    assert canonical_json_bytes(actual) == canonical_json_bytes(expected)
    rows = actual['relations']
    assert len(rows) > len(supplied.documents)
    assert selectors.call_count == len({(r['relation_type'], r['source_maturity'], r['status']) for r in rows})
    assert endpoints.call_count == len({r[side]['id'] for r in rows for side in ('current_source', 'current_target')})
    first, second, _ = [r for r in rows if r['relation_type'] == 'references']
    first['current_target'].clear()
    assert second['current_target']['id']


def test_status_policy_cannot_escape_its_profile_or_filtered_invocation():
    from test_relation_review_status import endpoints
    from test_relation_status_policy import bound, policy
    source, target = endpoints()
    for severity in ('info', 'error', 'warning'):
        supplied = bound([source, target], [policy(severity=severity)])
        with no_write_attempts():
            report = relation_status.relation_status_report(supplied, target['id'], strict=True)
        row, = report['relations']
        assert row['severity'] == report['diagnostics'][0]['severity'] == severity
        assert report['artifact_filter'] == target['id']
        assert report['exit_code'] == (0 if severity == 'info' else 1)
        assert report['profile'] == supplied.profile.binding()
