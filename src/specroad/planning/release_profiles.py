"""Supplemental Release reviews. Only the trusted host authenticates original inputs."""
from dataclasses import dataclass
import re

from ..model._release_profiles import PROFILE_NAMES, VERSION, rules
from ..model.audit import actor
from ..model.canonical import canonical_json_bytes, canonical_json_sha256
from ..model.errors import ModelError
from ..model.waiver_fields import waiver_time
from ..storage.json_syntax import parse_json_object
from ..validation import ReviewVerifier


def _text(value):
    return type(value) is str and bool(value.strip()) and value == value.strip() and '\0' not in value


def validate_profile(value):
    if (type(value) is not dict or set(value) != {'profile', 'version', 'release_version'}
            or value['profile'] not in PROFILE_NAMES or value['version'] != VERSION
            or not _text(value['release_version'])):
        raise ModelError('release_review_profile_invalid')


@dataclass(frozen=True, init=False)
class ProfileReview:
    """A claim, never a permission. Its hash includes the complete role and decision."""
    _encoded: bytes

    def __init__(self, value):
        raw = canonical_json_bytes(value)
        data = parse_json_object(raw)
        fields = {'kind', 'review_id', 'reviewer', 'reviewed_at', 'target_sha256', 'decision', 'reason'}
        kind = data.get('kind')
        if kind in ('activation', 'exception'):
            fields.add('profile')
            if data.get('profile') not in PROFILE_NAMES:
                raise ModelError('release_review_profile_invalid')
        if kind == 'exception':
            fields.update(('rule', 'expires_at'))
            if data.get('rule') != 'release_review':
                raise ModelError('release_exception_rule_invalid')
            waiver_time(data.get('expires_at'))
        if (set(data) != fields
                or kind not in ('activation', 'self_review', 'ai_review', 'independent_review', 'exception')
                or not _text(data['review_id']) or not _text(data['reason'])
                or data['decision'] not in ('confirmed', 'rejected')
                or type(data['target_sha256']) is not str
                or not re.fullmatch('[0-9a-f]{64}', data['target_sha256'])):
            raise ModelError('release_profile_review_invalid')
        actor(data['reviewer'])
        waiver_time(data['reviewed_at'])
        object.__setattr__(self, '_encoded', raw)

    @property
    def data(self):
        return parse_json_object(self._encoded)

    @property
    def sha256(self):
        return canonical_json_sha256(self.data)


@dataclass(frozen=True)
class ProfileVerification:
    """Live host assertion for the exact identity, review role and scoped authority."""
    input_sha256: str
    review_sha256: str
    actor_type: str
    actor_id: str
    current: bool
    authorized: bool

    def __post_init__(self):
        if (any(type(item) is not str or not re.fullmatch('[0-9a-f]{64}', item)
                for item in (self.input_sha256, self.review_sha256))
                or type(self.current) is not bool or type(self.authorized) is not bool):
            raise ModelError('release_profile_verification_invalid')
        actor(dict(actor_type=self.actor_type, actor_id=self.actor_id))


@dataclass(frozen=True)
class ProfileReviewInput:
    input_sha256: str
    target_sha256: str
    evaluated_at: str
    _target: bytes

    @property
    def target(self):
        return parse_json_object(self._target)


def _target(model, data):
    bound = data['binding']
    profile = data['policy']['review_profile']
    evaluation = data['selection']['stored_evaluation']
    return dict(format_version='release-review-target-v1', project_id=model.binding.project_id,
        project_configuration_sha256=canonical_json_sha256(model.configuration.data),
        **{key: bound[key] for key in ('model_sources_sha256', 'model_resources_sha256',
            'release_id', 'scope_descriptor', 'configuration_sha256', 'policy_sha256',
            'evaluation_sha256')},
        release_scope_sha256=canonical_json_sha256(bound['release_scope']),
        release_version=profile['release_version'], stored_profile=profile['profile'],
        rules_sha256=bound['profile_rules_sha256'],
        build_sha256=None if evaluation is None else evaluation['evaluated_subject']['state_sha256'])


def review_inputs(context, data):
    """Snapshot originals once. Neither the host nor the caller owns the bound copies."""
    target = _target(context._model, data)
    if target['rules_sha256'] != canonical_json_sha256(rules()):
        raise ModelError('release_profile_rules_changed')
    provider = context._profile_provider
    raw = canonical_json_bytes(target)
    reviews, verifier = (), None
    if provider is not None:
        try:
            supplied = provider(parse_json_object(raw))
        except ModelError:
            raise
        except Exception as error:
            # An unreadable inventory may contain a veto. Never use a partial set.
            raise ModelError('release_profile_inputs_unavailable') from error
        if type(supplied) is not tuple or len(supplied) != 2:
            raise ModelError('release_profile_inputs_required')
        reviews, verifier = supplied
    if (type(reviews) not in (tuple, list) or any(type(r) is not ProfileReview for r in reviews)
            or verifier is not None and type(verifier) is not ReviewVerifier):
        raise ModelError('release_profile_inputs_required')
    # Bind the same registration that will run after the native gates.
    if verifier is not None:
        verifier = ReviewVerifier(verifier.verifier_id, verifier.version, verifier.check)
    owned = sorted((ProfileReview(r.data) for r in reviews), key=lambda r: r.data['review_id'])
    if len({r.data['review_id'] for r in owned}) != len(owned):
        raise ModelError('release_profile_review_duplicate')
    binding = dict(target=target, target_sha256=canonical_json_sha256(target),
        reviews=[dict(review_id=r.data['review_id'], sha256=r.sha256) for r in owned],
        verifier=None if verifier is None else dict(id=verifier.verifier_id, version=verifier.version))
    return binding, owned, verifier


def _verify(review, data, request, verifier, now):
    if data['target_sha256'] != request.target_sha256:
        return 'target_changed'
    required_type = 'ai' if data['kind'] == 'ai_review' else 'human'
    if data['reviewer']['actor_type'] != required_type:
        return 'wrong_actor_type'
    if waiver_time(data['reviewed_at']) > now:
        return 'future_review'
    if data['kind'] == 'exception' and waiver_time(data['expires_at']) <= now:
        return 'expired_exception'
    if verifier is None:
        return 'verifier_missing'
    from dataclasses import replace
    detached = replace(request)
    claim = ProfileReview(data)
    try:
        observation = verifier.check(detached, claim)
        if (type(observation) is not ProfileVerification or detached != request or claim != review
                or observation.input_sha256 != request.input_sha256 or observation.review_sha256 != review.sha256
                or observation.actor_type != required_type
                or observation.actor_id != data['reviewer']['actor_id']):
            return 'verification_unbound'
        if observation.current is not True:
            return 'review_not_current'
        if observation.authorized is not True:
            return 'role_not_authorized'
    except Exception:
        return 'verification_failed'
    return 'confirmed' if data['decision'] == 'confirmed' else 'rejected'


def observe_reviews(binding, reviews, verifier):
    """Preserve invalid, rejected and unused claims for comparison as well."""
    bound = binding.data
    inputs = bound['profile_review_inputs']
    now = waiver_time(bound['evaluated_at'])
    request = ProfileReviewInput(binding.sha256, inputs['target_sha256'],
        bound['evaluated_at'], canonical_json_bytes(inputs['target']))
    observations = []
    for review in reviews:
        data = review.data
        observations.append({**data, 'sha256': review.sha256,
            'status': _verify(review, data, request, verifier, now)})
    return observations


def _supplement(profile, rule, inputs, observations):
    required = rule['required']
    accepted, rejected = {}, set()
    for item in observations:
        if item.get('profile', profile) != profile:
            continue
        if item['status'] == 'confirmed':
            accepted.setdefault(item['kind'], []).append(item['review_id'])
        elif item['status'] == 'rejected':
            rejected.add(item['kind'])

    blockers, reasons = [], []
    if inputs is None:
        blockers.append('profile_release_version_missing')
    elif inputs['target']['build_sha256'] is None:
        blockers.append('profile_stored_build_missing')
    if 'activation' in rejected:
        blockers.append('profile_activation_rejected')
    elif 'activation' not in accepted:
        blockers.append('profile_activation_missing')
    else:
        reasons.append('profile_activation_authorized')
    exception = []
    if required in rejected:
        blockers.append('profile_review_rejected')
    elif required in accepted:
        reasons.append('profile_' + required + '_confirmed')
    elif (not blockers and rule['exception_allowed'] and 'exception' in accepted
          and 'exception' not in rejected):
        exception = accepted['exception']
        reasons.append('profile_exception_authorized')
    else:
        blockers.append('profile_' + required + '_missing')
        if 'exception' in rejected:
            blockers.append('profile_exception_rejected')
        if 'exception' in accepted and not rule['exception_allowed']:
            blockers.append('profile_exception_forbidden')
    return dict(rule=rule, confirmed=accepted, exception_ids=exception,
        review_open=required not in accepted or required in rejected,
        supplemental_blockers=blockers, supplemental_reasons=reasons)


def _technical_passed(native, statuses, inputs):
    if inputs is not None and inputs['target']['build_sha256'] is None:
        return False
    if any(statuses[key] not in ('passed', 'not_applicable')
           for key in ('scope', 'implementation', 'verification', 'coverage')):
        return False
    # Native validation records Evidence freshness under approval. Keep the
    # original gate attribution while also reporting a missing technical proof.
    approval = next(g for g in native['gates'] if g['gate_id'] == 'approval')
    freshness = next((row for row in approval['evidence_bindings']
                      if row.get('stage') == 'evidence_currentness'), None)
    return (freshness is not None and freshness['status'] in ('passed', 'not_applicable')
            and not freshness['observation']['diagnostics'])


def _native_facts(native, inputs):
    """Project the original gates before either policy contributes findings."""
    statuses = {gate['gate_id']: gate['status'] for gate in native['gates']}
    evidence = sorted({e['evidence_id'] for gate in native['gates'] if gate['gate_id'] == 'verification'
        for record in gate['evidence_bindings'] for check in record['observation']['checks']
        for run in check['active_runs'] for e in run['evidence']})
    allowed = [key + '_' + status for key, status in statuses.items()
               if status in ('passed', 'not_applicable')]
    blocking = sorted({item['reason'] for gate in native['gates'] for item in gate['findings']})
    if not native['ready'] and not blocking:
        blocking.append('native_gates_not_ready')
    facts = dict(gate_statuses=statuses, evidence_ids=evidence,
                 technical_passed=_technical_passed(native, statuses, inputs))
    return facts, allowed, blocking


def decisions(native, active, preview, observations):
    """Compare both policies on one native result and one authenticated inventory."""
    binding = native['binding']
    inputs = binding.get('profile_review_inputs')
    # Recheck the bound rules after all native and host callbacks have returned.
    catalog = rules()
    if inputs is not None and canonical_json_sha256(catalog) != inputs['target']['rules_sha256']:
        raise ModelError('release_profile_rules_changed')
    facts, allowed, blocking = _native_facts(native, inputs)
    independent_rejected = any(row['kind'] == 'independent_review' and row['status'] == 'rejected'
                               for row in observations)

    def evaluate(profile, origin):
        if profile is None:
            extra = dict(rule=None, confirmed={}, exception_ids=[], review_open=False,
                         supplemental_blockers=[], supplemental_reasons=[])
        else:
            extra = _supplement(profile, catalog[profile], inputs, observations)
        policy_hash = binding['policy_sha256']
        if origin == 'preview':
            policy_hash = canonical_json_sha256(dict(base_policy_sha256=policy_hash,
                profile=profile, rule=extra['rule']))
        blockers = blocking + extra['supplemental_blockers']
        return dict(profile=profile, origin=origin, policy_sha256=policy_hash,
            release_id=native['release_id'], release_version=None if inputs is None else inputs['target']['release_version'],
            configuration_sha256=binding['configuration_sha256'], scope_descriptor=binding['scope_descriptor'],
            target_sha256=None if inputs is None else inputs['target_sha256'],
            build_sha256=None if inputs is None else inputs['target']['build_sha256'], reviews=observations,
            independent_confirmation_open=('independent_review' not in extra['confirmed'] or independent_rejected),
            allowing_reasons=allowed + extra['supplemental_reasons'], blocking_reasons=blockers,
            eligible=native['ready'] and not blockers, **facts, **extra)

    current = evaluate(active, 'stored')
    candidate = evaluate(preview, 'preview') if preview is not None else None
    return current, candidate
