"""A preview can disagree with the active profile without changing release authority."""
from specroad.planning import assess_release_readiness
from specroad.validation import ReviewVerifier
from test_release_readiness import services
from test_release_profile_preview import authenticate, claim, profiled_case, profile_source


PROFILES = ('solo', 'ai-assisted', 'regulated')


def inventory(target):
    activations = [claim(target, 'activation', profile=role, review_id='activation:' + role)
                   for role in PROFILES]
    exception = claim(target, 'exception', profile='solo', rule='release_review',
                      expires_at='2026-10-25T00:00:00Z')
    return [*activations, exception, claim(target, 'ai_review')], ReviewVerifier(
        'profile-host', '1', authenticate)


def test_identical_rules_share_all_reasons_and_evidence_without_a_second_host_call():
    requests = []

    def source(target):
        requests.append(target)
        return profile_source('regulated', 'independent_review')(target)

    ctx = profiled_case('regulated', source)
    result = assess_release_readiness(ctx, gates=services(ctx), preview_profile='regulated')
    assert result.exit_code == 0 and result.data['ready'] and not result.data['approval_granted']
    assert len(requests) == 1
    comparison = result.data['profile_preview']
    stored, preview = comparison['active'], comparison['candidate']
    assert stored.pop('origin') == 'stored'
    assert preview.pop('origin') == 'preview'
    assert stored.pop('policy_sha256') != preview.pop('policy_sha256')
    assert stored == preview
    assert not stored['review_open'] and not stored['independent_confirmation_open']
    assert 'profile_independent_review_confirmed' in stored['allowing_reasons']
    assert stored['blocking_reasons'] == []


def test_all_profiles_keep_the_same_evidence_and_explain_their_different_effects():
    ctx = profiled_case('solo', inventory)
    native = services(ctx)
    results = [assess_release_readiness(ctx, gates=native, preview_profile=role) for role in PROFILES]
    assert all(result.exit_code == 0 for result in results)
    reports = [result.data for result in results]
    assert len({report['input_sha256'] for report in reports}) == 1
    decisions = [report['profile_preview']['candidate'] for report in reports]
    solo, assisted, regulated = decisions
    shared = ['scope_passed', 'approval_passed', 'implementation_passed', 'verification_passed',
              'coverage_passed', 'risks_not_applicable', 'issues_not_applicable', 'relations_passed',
              'profile_activation_authorized']
    for role, report, decision in zip(PROFILES, reports, decisions):
        assert report['ready'] and not report['approval_granted']
        assert not report['write_authorized'] and not report['release_baseline_authorized']
        assert not report['profile_preview']['activated']
        assert report['profile_preview']['active'] == report['profile_decision']
        assert decision['profile'] == role
        assert decision['technical_passed'] and decision['independent_confirmation_open']
        assert decision['reviews'] == solo['reviews'] == report['profile_decision']['reviews']
        assert len(decision['reviews']) == 5 and all(r['status'] == 'confirmed' for r in decision['reviews'])
        assert decision['evidence_ids'] == solo['evidence_ids'] and len(solo['evidence_ids']) == 3
        assert decision['gate_statuses'] == solo['gate_statuses']
        assert decision['target_sha256'] == report['binding']['profile_review_inputs']['target_sha256']
    assert solo['eligible'] and solo['review_open'] and not solo['blocking_reasons']
    assert solo['exception_ids'] == ['exception:2.3.0']
    assert solo['allowing_reasons'] == shared + ['profile_exception_authorized']
    assert assisted['eligible'] and not assisted['review_open'] and not assisted['exception_ids']
    assert assisted['allowing_reasons'] == shared + ['profile_ai_review_confirmed']
    assert not assisted['blocking_reasons']
    assert not regulated['eligible'] and not regulated['exception_ids'] and regulated['review_open']
    assert regulated['allowing_reasons'] == shared
    assert regulated['blocking_reasons'] == ['profile_independent_review_missing']


def test_eligible_preview_neither_inherits_nor_clears_the_active_approval_blocker():
    ctx = profiled_case('regulated', inventory)
    native = services(ctx)
    original = assess_release_readiness(ctx, gates=native)
    result = assess_release_readiness(ctx, gates=native, preview_profile='ai-assisted')
    assert result.exit_code == original.exit_code == 3
    report = result.data
    comparison = report.pop('profile_preview')
    assert report == original.data and not report['ready']
    assert not comparison['activated'] and not report['approval_granted']
    approval = next(g for g in report['gates'] if g['gate_id'] == 'approval')
    assert approval['status'] == 'incomplete'
    active, preview = comparison['active'], comparison['candidate']
    assert active['blocking_reasons'] == ['profile_independent_review_missing']
    assert preview['eligible'] and not preview['blocking_reasons']
    assert preview['gate_statuses']['approval'] == active['gate_statuses']['approval'] == 'passed'
    assert preview['reviews'] == active['reviews'] and preview['evidence_ids'] == active['evidence_ids']
