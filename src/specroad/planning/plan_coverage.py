"""Optional Release planning obligation, additional to all native evidence gates."""
from ..graph.plan_coverage import plan_coverage
from ..model.canonical import canonical_json_sha256
from ..model.errors import ModelError
from ..model.paths import validate_artifact_address
from ._readiness_policy import readiness_policy


def assess_release_plan_coverage(model, policy, artifact_ids, *, configuration_id=None):
    """Observe explicit plan selection over the actual required Release members.

    No persisted percentage, checkbox total, review or earlier observation is
    accepted as an answer. Alternative full paths use the shared native engine.
    This result only contributes findings to coverage, never a release permit.
    """
    policy, reason = readiness_policy(policy)
    selection = policy.get('planning_coverage')
    if selection is None:
        return None
    if reason is not None:
        raise ModelError(reason)
    from ..changes.target_model import TargetModel
    if type(model) is not TargetModel:
        raise ModelError('release_planning_model_required')
    model = model.snapshot()
    values = model.artifacts
    index = {v['id']: v for v in values}
    if (type(artifact_ids) not in (list, tuple) or
            any(type(i) is not str or i not in index for i in artifact_ids)):
        raise ModelError('release_planning_scope_required')
    required = sorted({i for i in artifact_ids if index[i]['artifact_type'] == 'requirement'})
    observation, findings = None, []
    try:
        for identity in selection['plan_ids']:
            validate_artifact_address('implementation_plan', identity, model.configuration.id_prefix)
        observation = plan_coverage(values, selection['plan_ids'], configuration_id=configuration_id)
        for item in observation['invalid_scope']:
            findings.append({'artifact_id': item['requirement_id'], 'reason': 'planning_scope_invalid'})
        covered = set(observation['requirement_sets'][selection['mode']])
        for identity in required:
            if identity not in covered:
                findings.append({'artifact_id': identity, 'reason': 'planning_' + selection['mode'] + '_missing'})
    except ModelError as error:
        findings.append({'artifact_id': None, 'reason': error.reason})
    return {'format_version': 'release-plan-coverage-v1', 'policy': selection,
        'input_sha256': model._sources_sha256, 'required_requirement_ids': required,
        'observation': observation,
        'observation_sha256': None if observation is None else canonical_json_sha256(observation),
        'plan_sources': [{'plan_id': s.projections[0].data['id'], 'path': s.path,
                         'byte_sha256': s.file_sha256} for s in model.plan_sources],
        'findings': findings, 'planning_satisfied': not findings,
        'release_authorized': False, 'verification_evaluated': False, 'write_authorized': False}
