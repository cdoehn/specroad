"""A preview observes the active decision on the exact same inputs."""
from datetime import datetime, timezone

from specroad.cli import verification_reads
from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.result_schemas import validate_result_document
from specroad.model.canonical import canonical_json_bytes, canonical_json_sha256
from specroad.planning import assess_release_readiness
from specroad.planning.release_profiles import ProfileReview, ProfileVerification
from specroad.validation import ReviewVerifier
from test_release_readiness import NOW, context, release_case, services
from test_release_readiness_right import refresh_reviews
from support.acceptance_cli import example
from support.read_only import inventory, no_write_attempts


def test_preview_preserves_the_original_decision_and_every_native_gate(tmp_path, monkeypatch):
    class FixedClock(datetime):
        @classmethod
        def now(cls, tz=None):
            assert tz == timezone.utc
            return cls(2026, 12, 17, tzinfo=tz)

    monkeypatch.setattr(verification_reads, 'datetime', FixedClock)
    root = tmp_path / 'project'
    command = builtin_registry().resolve('release.readiness')
    request = example(root, command)
    before = inventory(root)
    with no_write_attempts():
        active = execute_request(request, cwd=root).result
        viewed = execute(['release', 'readiness', request['arguments']['id'],
                          '--project', str(root), '--preview-profile', 'ai-assisted',
                          '--format', 'json'], cwd=root).result
    assert inventory(root) == before
    assert active.exit_code == viewed.exit_code == 3
    payload = viewed.as_dict()['result']
    validate_result_document(command.protocol.result_schema, payload)
    comparison = payload.pop('profile_preview')
    assert canonical_json_bytes(payload) == canonical_json_bytes(active.as_dict()['result'])
    assert len(payload['gates']) == 8 and not payload['ready']
    assert comparison['input_sha256'] == payload['input_sha256']
    assert comparison['candidate']['profile'] == 'ai-assisted'
    assert not comparison['candidate']['eligible']
    assert not comparison['activated'] and not payload['approval_granted']
    assert not payload['write_authorized'] and not payload['release_baseline_authorized']


def test_unknown_profile_cannot_silently_select_a_different_policy(tmp_path):
    root = tmp_path / 'project'
    request = example(root, builtin_registry().resolve('release.readiness'))
    request['options']['--preview-profile'] = 'undefined-profile'
    before = inventory(root)
    with no_write_attempts():
        response = execute_request(request, cwd=root).result
    assert response.exit_code == 2 and not response.complete
    assert inventory(root) == before


def test_preview_is_an_optional_read_only_argument_of_readiness_alone():
    from specroad.cli.self_description import describe_command

    registry = builtin_registry()
    flag = '--preview-profile'
    consumers = [cmd.command_id for cmd in registry.commands
                 if any(option.flag == flag for option in cmd.options)]
    assert consumers == ['release.readiness']
    surface = describe_command(registry, consumers[0])
    assert surface['command_class'] == 'read_only'
    assert not surface['write_effects']['required_write_paths']
    assert not surface['write_effects']['external_work']
    [option] = [opt for opt in surface['options'] if opt['flag'] == flag]
    assert not option['required'] and not option['repeatable']
    assert option['datatype'] == 'string'
    assert set(option['choices']) == {'solo', 'ai-assisted', 'regulated'}
    options = surface['request_schema']['properties']['options']
    assert flag not in options.get('required', [])
    assert options['properties'][flag]['enum'] == option['choices']
    assert 'default' not in options['properties'][flag]
    assert flag not in surface['examples'][0].get('options', {})


def profiled_case(profile, provider=None, *, version='2.3.0'):
    values, _ = release_case()
    values[0]['readiness_policy'].update(format_version='1.2.0',
        review_profile=dict(profile=profile, version='1.0.0', release_version=version))
    return context(refresh_reviews(values), profile_provider=provider)


def claim(target, kind, **changes):
    selected = target['release_version']
    reviewer = dict(actor_type='ai' if kind == 'ai_review' else 'human', actor_id=kind + ':reviewer')
    fields = dict(kind=kind, review_id=kind + ':' + selected, decision='confirmed',
        target_sha256=canonical_json_sha256(target), reviewer=reviewer,
        reviewed_at=NOW, reason='Reviewed the exact release input.')
    return ProfileReview({**fields, **changes})


def authenticate(request, review):
    return ProfileVerification(request.input_sha256, review.sha256,
        **review.data['reviewer'], current=True, authorized=True)


def profile_source(profile, *roles, verify=authenticate, **exception):
    def provide(target):
        claims = [claim(target, 'activation', profile=profile)]
        claims.extend(claim(target, role) for role in roles)
        if exception:
            claims.append(claim(target, 'exception', rule='release_review', profile=profile, **exception))
        return claims, ReviewVerifier('profile-host', '1', verify)
    return provide


def test_ai_review_is_bound_once_and_the_hypothetical_human_requirement_remains_open():
    checked = []

    def verify(request, review):
        checked.append((request.input_sha256, review.data['kind']))
        assert request.target_sha256 == canonical_json_sha256(request.target)
        assert request.target['release_version'] == '2.3.0'
        return authenticate(request, review)

    ctx = profiled_case('ai-assisted', profile_source('ai-assisted', 'ai_review', verify=verify))
    native = services(ctx)
    with no_write_attempts():
        result = assess_release_readiness(ctx, gates=native, preview_profile='regulated')
    data = result.data
    validate_result_document('release-readiness-v2', data)
    assert result.exit_code == 0 and data['ready'] and not data['approval_granted']
    assert checked == [(data['input_sha256'], role) for role in ('activation', 'ai_review')]
    assert canonical_json_sha256(data['binding']) == data['input_sha256']
    active = data['profile_decision']
    assert active == data['profile_preview']['active']
    assert active['eligible'] and active['technical_passed'] and len(active['evidence_ids']) == 3
    assert active['confirmed']['ai_review'] == ['ai_review:2.3.0']
    assert active['independent_confirmation_open'] and not active['review_open']
    candidate = data['profile_preview']['candidate']
    assert not candidate['eligible'] and candidate['technical_passed']
    assert candidate['reviews'] == active['reviews']
    assert 'profile_independent_review_missing' in candidate['blocking_reasons']
    assert candidate['policy_sha256'] != active['policy_sha256']


def test_a_stored_policy_cannot_supply_its_own_authority():
    ctx = profiled_case('solo')
    result = assess_release_readiness(ctx, gates=services(ctx))
    data = result.data
    decision = data['profile_decision']
    assert result.exit_code == 3 and not data['ready']
    assert decision['technical_passed'] and not decision['eligible']
    assert not decision['reviews'] and decision['review_open']
    assert set(decision['blocking_reasons']) == {'profile_activation_missing', 'profile_self_review_missing'}
    approval = next(row for row in data['gates'] if row['gate_id'] == 'approval')
    assert approval['status'] == 'incomplete'
    assert {row['reason'] for row in approval['findings']} == set(decision['blocking_reasons'])


def test_an_authorized_exception_leaves_the_self_review_open():
    ctx = profiled_case('solo', profile_source('solo', expires_at='2026-10-23T00:00:00Z'))
    result = assess_release_readiness(ctx, gates=services(ctx))
    data = result.data
    validate_result_document('release-readiness-v2', data)
    decision = data['profile_decision']
    assert result.exit_code == 0 and decision['eligible']
    assert decision['exception_ids'] == ['exception:2.3.0']
    assert 'profile_exception_authorized' in decision['allowing_reasons']
    assert decision['review_open'] and decision['independent_confirmation_open']
    assert 'self_review' not in decision['confirmed']
    assert not data['approval_granted'] and not data['release_baseline_authorized']


def test_active_human_review_requires_authority_for_its_assigned_role():
    def verify(request, review):
        from dataclasses import replace
        return replace(authenticate(request, review), authorized=review.data['kind'] == 'activation')

    source = profile_source('regulated', 'independent_review', verify=verify)
    ctx = profiled_case('regulated', source)
    result = assess_release_readiness(ctx, gates=services(ctx), preview_profile='solo')
    decision = result.data['profile_decision']
    assert result.exit_code == 3 and decision['independent_confirmation_open']
    assert decision['reviews'][1]['status'] == 'role_not_authorized'
    assert 'profile_independent_review_missing' in decision['blocking_reasons']
    assert 'profile_activation_authorized' in decision['allowing_reasons']


def test_review_profile_selection_is_a_closed_versioned_change_intention():
    import pytest
    from specroad.model.errors import ModelError
    from specroad.planning import prepare_readiness_policy_update
    from specroad.storage.domain_artifact import DomainArtifact
    from support.domain import domain_value

    old = dict(format_version='1.0.0', blocker_decisions=[])
    original = canonical_json_bytes(domain_value('release', readiness_policy=old))
    release = DomainArtifact(original)
    selected = dict(profile='solo', release_version='2.3.0', version='1.0.0')
    updated = dict(old, format_version='1.2.0', review_profile=selected)
    plan = prepare_readiness_policy_update(release, updated).data
    assert release.source_bytes == original
    assert plan['patch'][0]['value'] == updated
    assert plan['expected_revision'] == release.data['revision']
    for invalid in (dict(old, review_profile=selected), dict(old, format_version='1.2.0'),
                    dict(updated, review_profile=dict(selected, approved=True)),
                    dict(updated, review_profile=dict(selected, version='9.0.0')),
                    dict(updated, review_profile=dict(selected, release_version=''))):
        with pytest.raises(ModelError):
            prepare_readiness_policy_update(release, invalid)


def test_a_nonhuman_activation_never_unlocks_an_otherwise_complete_self_review():
    def provide(target):
        forged = claim(target, 'activation', profile='solo',
                       reviewer={'actor_type': 'ai', 'actor_id': 'assistant'})
        return [forged, claim(target, 'self_review')], ReviewVerifier('profile-host', '1', authenticate)

    ctx = profiled_case('solo', provide)
    result = assess_release_readiness(ctx, gates=services(ctx))
    decision = result.data['profile_decision']
    assert result.exit_code == 3 and not decision['eligible']
    assert decision['confirmed'] == {'self_review': ['self_review:2.3.0']}
    assert decision['reviews'][0]['status'] == 'wrong_actor_type'
    assert decision['blocking_reasons'] == ['profile_activation_missing']


def test_profiled_cli_reads_the_host_inventory_once_and_never_waives_a_missing_build(tmp_path):
    from specroad.cli.invocation_context import InvocationContextBuilder
    from specroad.qualification.services import QualificationServices
    from support.acceptance_cli import project
    from support.domain import domain_value
    from support.targets import SCOPE

    release_id = 'SR-REL-' + '0' * 26
    descriptor = {**SCOPE, 'scope_kind': 'release', 'selector': {'release_id': release_id}}
    selection = dict(profile='solo', release_version='2.3.0', version='1.0.0')
    record = domain_value('release', id=release_id, scope_descriptor=descriptor,
        readiness_policy=dict(format_version='1.2.0', blocker_decisions=[], review_profile=selection))
    root = tmp_path / 'project'
    project(root, artifacts=[record])
    calls = []

    def provider(target):
        calls.append(target)
        return (), None

    builder = InvocationContextBuilder(restore_services=QualificationServices(release_profiles=provider))
    before = inventory(root)
    with no_write_attempts():
        result = execute_request(dict(command_id='release.readiness', arguments={'id': release_id},
            options={'--project': str(root), '--preview-profile': 'regulated', '--format': 'json'}),
            cwd=root, context_builder=builder).result
    assert inventory(root) == before
    assert result.exit_code == 3 and result.complete
    payload = result.as_dict()['result']
    assert calls == [payload['binding']['profile_review_inputs']['target']]
    assert calls[0]['build_sha256'] is None
    assert payload['profile_decision'] == payload['profile_preview']['active']
    for side in ('active', 'candidate'):
        decision = payload['profile_preview'][side]
        assert not decision['eligible'] and 'profile_stored_build_missing' in decision['blocking_reasons']
