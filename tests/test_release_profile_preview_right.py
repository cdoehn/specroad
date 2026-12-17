"""One bound decision per assessment. Original evidence never substitutes for live authority."""
from dataclasses import replace
from hashlib import sha256

import pytest

from specroad.model.errors import ModelError
from specroad.planning import assess_release_readiness, resume_release_readiness_context
from specroad.planning.release_profiles import ProfileReview
from specroad.validation import ReviewVerifier
from support.read_only import no_write_attempts
from test_release_readiness import NOW, context, release_case, services, findings, native_bindings
from test_release_profile_preview import authenticate, claim, profiled_case, profile_source


def test_missing_native_evidence_is_never_repaired_by_the_review_policy():
    ctx = profiled_case('solo', profile_source('solo', 'self_review'))
    supplied = [g for g in services(ctx) if g.gate_id != 'evidence_currentness']
    with no_write_attempts():
        report = assess_release_readiness(ctx, gates=supplied, preview_profile='regulated')
    assert 'validation_required_gate_unavailable' in findings(report)
    preview = report.data['profile_preview']
    assert preview['input_sha256'] == report.data['input_sha256']
    assert not preview['activated'] and not preview['active']['review_open']
    for decision in (preview['active'], preview['candidate']):
        assert not decision['technical_passed'] and not decision['eligible']
        assert 'validation_required_gate_unavailable' in decision['blocking_reasons']


def test_a_current_ai_review_cannot_restore_revoked_requirement_approval():
    from test_task_implementation import verifier

    ctx = profiled_case('ai-assisted', profile_source('ai-assisted', 'ai_review'))
    gates = services(ctx, approval_verifier=verifier(current=False))
    result = assess_release_readiness(ctx, gates=gates, preview_profile='regulated')
    reason = 'approval_review_not_authenticated_or_current'
    assert not result.data['ready'] and reason in findings(result)
    choice = result.data['profile_preview']
    assert not choice['activated']
    assert not choice['active']['review_open']
    for side in ('active', 'candidate'):
        assert not choice[side]['eligible']
        assert reason in choice[side]['blocking_reasons']


def test_one_inventory_is_compared_without_promoting_an_ai_actor_to_a_human():
    def provide(target):
        approvals = [claim(target, 'activation', profile=key, review_id='activation:' + key)
                     for key in ('solo', 'ai-assisted', 'regulated')]
        return [*approvals, claim(target, 'ai_review')], ReviewVerifier('profile-host', '1', authenticate)

    ctx = profiled_case('ai-assisted', provide)
    native = services(ctx)
    base = assess_release_readiness(ctx, gates=native).data
    policies = set()
    for profile in ('solo', 'ai-assisted', 'regulated'):
        data = assess_release_readiness(ctx, gates=native, preview_profile=profile).data
        preview = data.pop('profile_preview')
        assert data == base
        candidate = preview['candidate']
        assert candidate['reviews'] == preview['active']['reviews']
        assert candidate['independent_confirmation_open']
        assert candidate['eligible'] == (profile == 'ai-assisted')
        assert candidate['technical_passed']
        policies.add(candidate['policy_sha256'])
    assert len(policies) == 3


def test_an_exception_for_another_version_cannot_cover_a_new_target():
    originals = []

    def provide(target):
        if not originals:
            originals.append(claim(target, 'exception', profile='solo', rule='release_review',
                                   expires_at='2026-10-25T00:00:00Z'))
        return [claim(target, 'activation', profile='solo'), *originals], ReviewVerifier('host', '1', authenticate)

    previous = profiled_case('solo', provide, version='2.3.0')
    before = assess_release_readiness(previous, gates=services(previous))
    assert before.data['ready'] and before.data['profile_decision']['exception_ids']
    upgrade = profiled_case('solo', provide, version='2.3.1')
    report = assess_release_readiness(upgrade, gates=services(upgrade))
    decision = report.data['profile_decision']
    assert not report.data['ready'] and not decision['exception_ids']
    assert decision['reviews'][1]['status'] == 'target_changed'
    assert before.data['profile_decision']['review_open']


def test_exception_stops_at_its_deadline_and_an_unbound_verifier_never_grants_activation():
    def verify(request, review):
        return replace(authenticate(request, review), input_sha256='0' * 64)

    ctx = profiled_case('solo', profile_source('solo', verify=verify, expires_at=NOW))
    result = assess_release_readiness(ctx, gates=services(ctx))
    decision = result.data['profile_decision']
    assert [r['status'] for r in decision['reviews']] == ['verification_unbound', 'expired_exception']
    assert not decision['eligible'] and not decision['exception_ids']


def test_new_rejection_keeps_the_review_open_despite_a_valid_exception():
    def provide(target):
        reviews, checker = profile_source('solo', 'self_review', expires_at='2026-10-25T00:00:00Z')(target)
        revised = dict(reviews[1].data, decision='rejected', review_id='withdrawn')
        return [*reviews, ProfileReview(revised)], checker

    ctx = profiled_case('solo', provide)
    result = assess_release_readiness(ctx, gates=services(ctx))
    current = result.data['profile_decision']
    assert current['review_open'] and not current['exception_ids']
    assert 'profile_review_rejected' in current['blocking_reasons']
    assert result.data['status'] == 'blocked'


def test_foreign_build_and_wrong_exception_authority_are_independently_rejected():
    def provide(target):
        altered = 'f' * 64
        assert target['build_sha256'] != altered
        foreign = claim(dict(target, build_sha256=altered), 'self_review')
        local, _ = profile_source('solo', expires_at='2026-10-25T00:00:00Z')(target)
        return [foreign, *local], ReviewVerifier('profile-host', '1', verify)

    def verify(request, review):
        return replace(authenticate(request, review), authorized=review.data['kind'] == 'activation')

    ctx = profiled_case('solo', provide)
    result = assess_release_readiness(ctx, gates=services(ctx))
    decision = result.data['profile_decision']
    assert [row['status'] for row in decision['reviews']] == [
        'confirmed', 'role_not_authorized', 'target_changed']
    assert decision['technical_passed'] and result.exit_code == 3
    assert decision['review_open'] and not decision['exception_ids']


def test_stricter_stored_policy_requires_fresh_activation_and_forbids_an_exception():
    original = []

    def provide(target):
        selected = target['stored_profile']
        if selected == 'solo':
            original.append(claim(target, 'activation', profile=selected))
        exception = claim(target, 'exception', profile=selected, rule='release_review',
                          expires_at='2026-10-25T00:00:00Z')
        return [*original, exception], ReviewVerifier('host', '1', authenticate)

    first = profiled_case('solo', provide)
    before = assess_release_readiness(first, gates=services(first))
    assert before.exit_code == 0
    second = profiled_case('regulated', provide)
    after = assess_release_readiness(second, gates=services(second))
    old, new = (r.data['profile_decision'] for r in (before, after))
    assert old['policy_sha256'] != new['policy_sha256'] and old['target_sha256'] != new['target_sha256']
    assert old['build_sha256'] == new['build_sha256'] and old['evidence_ids'] == new['evidence_ids']
    assert new['reviews'][0]['status'] == 'target_changed'
    assert after.exit_code == 3 and not new['exception_ids']
    assert set(new['blocking_reasons']) == {'profile_activation_missing',
        'profile_independent_review_missing', 'profile_exception_forbidden'}


def test_rule_revision_invalidates_both_live_and_preserved_work_inputs(monkeypatch):
    from specroad.planning import release_profiles
    from specroad.verification.read_input import VerificationReadBindingConflict
    from test_verification_evaluation import INPUTS

    provider = profile_source('solo', expires_at='2026-10-25T00:00:00Z')
    ctx = profiled_case('solo', provider)
    saved = ctx.work_input
    options = dict(expected_sha256=sha256(saved).hexdigest(),
        scope_bindings=native_bindings(ctx._model), inputs=dict(INPUTS),
        input_roles={path: 'input' for path in INPUTS}, profile_provider=provider)
    restored = resume_release_readiness_context(ctx._model, saved, **options)
    assert restored.input_sha256 == ctx.input_sha256
    assert assess_release_readiness(restored, gates=services(restored)).exit_code == 0

    revised = release_profiles.rules()
    revised['solo']['exception_allowed'] = False
    monkeypatch.setattr(release_profiles, 'rules', lambda: revised)
    with pytest.raises(ModelError, match='release_profile_rules_changed'):
        assess_release_readiness(restored)
    with pytest.raises(VerificationReadBindingConflict, match='readiness_work_observation_changed'):
        resume_release_readiness_context(ctx._model, saved, **options)
    fresh = profiled_case('solo', provider)
    assert fresh.input_sha256 != ctx.input_sha256
    result = assess_release_readiness(fresh, gates=services(fresh))
    assert result.exit_code == 3 and 'profile_exception_forbidden' in findings(result)


def test_authority_is_rechecked_before_release_baseline_admission():
    from specroad.archive import assess_release_baseline_readiness

    authorized = True

    def verify(request, review):
        return replace(authenticate(request, review), authorized=authorized)

    ctx = profiled_case('regulated', profile_source('regulated', 'independent_review', verify=verify))
    with no_write_attempts():
        observation = assess_release_baseline_readiness(ctx._model,
            release_id=ctx.data['binding']['release_id'], readiness_context=ctx, gates=services(ctx))
        assert observation.data['ready'] and not observation.data['release_authorized']
        authorized = False
        with pytest.raises(ModelError, match='release_baseline_readiness_required'):
            observation.require_ready()
    assert observation.data['ready']


def test_invalid_exception_claims_cannot_redefine_scope_role_or_reason():
    def provide(target):
        exception = claim(target, 'exception', profile='solo', rule='release_review',
                          expires_at='2026-10-23T00:00:00Z')
        for invalid in (dict(rule='verification'), dict(profile='unknown'), dict(reason=' '),
                        dict(expires_at=None), dict(target_sha256=''), dict(authorized=True)):
            with pytest.raises(ModelError):
                ProfileReview({**exception.data, **invalid})
        forged = ProfileReview(dict(exception.data, reviewer={'actor_type': 'ai', 'actor_id': 'bot'}))
        return [claim(target, 'activation', profile='solo'), forged], ReviewVerifier('h', '1', authenticate)

    ctx = profiled_case('solo', provide)
    result = assess_release_readiness(ctx, gates=services(ctx))
    decision = result.data['profile_decision']
    assert result.exit_code == 3 and not decision['exception_ids']
    assert decision['reviews'][1]['status'] == 'wrong_actor_type'


def test_unavailable_or_ambiguous_inventory_cannot_be_replaced_by_an_empty_one():
    def unavailable(target):
        raise RuntimeError('private host failure')

    def duplicate(target):
        item = claim(target, 'activation', profile='solo')
        return [item, item], ReviewVerifier('h', '1', authenticate)

    for provider, reason in ((unavailable, 'release_profile_inputs_unavailable'),
                             (duplicate, 'release_profile_review_duplicate')):
        ctx = profiled_case('solo', provider)
        with pytest.raises(ModelError, match=reason) as caught:
            assess_release_readiness(ctx)
        assert 'private host failure' not in str(caught.value)


def test_failed_authentication_and_mismatched_review_never_enable_an_exception():
    def verify(request, review):
        if review.data['kind'] == 'exception':
            raise RuntimeError('no authority response')
        return replace(authenticate(request, review), review_sha256='0' * 64)

    ctx = profiled_case('solo', profile_source('solo', verify=verify, expires_at='2026-10-23T00:00:00Z'))
    result = assess_release_readiness(ctx, gates=services(ctx))
    decision = result.data['profile_decision']
    assert result.exit_code == 3 and not decision['exception_ids']
    assert [row['status'] for row in decision['reviews']] == ['verification_unbound', 'verification_failed']


def test_exception_result_requires_a_profile_rule_and_deadline():
    from specroad.cli.result_schemas import validate_result_document

    ctx = profiled_case('solo', profile_source('solo', expires_at='2026-10-25T00:00:00Z'))
    result = assess_release_readiness(ctx, gates=services(ctx), preview_profile='regulated')
    assert result.exit_code == 0
    validate_result_document('release-readiness-v1', result.data)
    for field in ('profile', 'rule', 'expires_at'):
        malformed = result.data
        del malformed['profile_decision']['reviews'][1][field]
        with pytest.raises(ModelError):
            validate_result_document('release-readiness-v1', malformed)


def test_rules_changing_during_authentication_cannot_issue_a_mixed_decision(monkeypatch):
    from specroad.planning import release_profiles

    revised = release_profiles.rules()
    revised['solo']['exception_allowed'] = False

    def verify(request, review):
        monkeypatch.setattr(release_profiles, 'rules', lambda: revised)
        return authenticate(request, review)

    ctx = profiled_case('solo', profile_source('solo', 'self_review', verify=verify))
    with pytest.raises(ModelError, match='release_profile_rules_changed'):
        assess_release_readiness(ctx, gates=services(ctx), preview_profile='regulated')


def test_native_callbacks_cannot_swap_the_verifier_after_binding():
    def deny(request, review):
        return replace(authenticate(request, review), authorized=False)

    host = ReviewVerifier('profile-host', '1', deny)

    def provide(target):
        return [claim(target, 'activation', profile='solo'), claim(target, 'self_review')], host

    ctx = profiled_case('solo', provide)
    first, *rest = services(ctx)

    def check(target):
        object.__setattr__(host, 'check', authenticate)
        return first.check(target)

    result = assess_release_readiness(ctx, gates=[replace(first, check=check), *rest])
    assert host.check is authenticate
    assert result.exit_code == 3 and not result.data['profile_decision']['confirmed']
    assert [r['status'] for r in result.data['profile_decision']['reviews']] == [
        'role_not_authorized', 'role_not_authorized']
