"""Shared inert authorization description and exact compiled JSON shape."""
def authorization_contract(protocol):
    """Prerequisites of the registered adapter, never a permission grant."""
    inputs = protocol.work.required_inputs
    return {'source': 'trusted_host_and_native_checks', 'declaration_is_permission': False,
            'human_decision_required': 'human_decision' in inputs,
            'current_human_reviews_required': 'current_human_reviews' in inputs,
            'host_authority_required': 'host_authority' in inputs,
            'autonomous_approval': False,
            **({'reviewer_policy': 'validation_policy.proposal_reviewers',
                'ai_self_approval': 'project_policy', 'explicit_decision_required': 'explicit_review_decision' in inputs,
                'current_approval_required': 'current_proposal_approval' in inputs}
               if 'project_reviewer_policy' in inputs else {})}


def authorization_schema():
    from .result_schemas import _object
    contract = _object({'source': {'const': 'trusted_host_and_native_checks'},
        'declaration_is_permission': {'const': False},
        'human_decision_required': {'type': 'boolean'},
        'current_human_reviews_required': {'type': 'boolean'},
        'host_authority_required': {'type': 'boolean'}, 'autonomous_approval': {'const': False}})
    contract['properties']['reviewer_policy'] = {'const': 'validation_policy.proposal_reviewers'}
    contract['properties'].update(ai_self_approval={'const': 'project_policy'},
                                  explicit_decision_required={'type': 'boolean'},
                                  current_approval_required={'type': 'boolean'})
    return contract
