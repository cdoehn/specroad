"""Deterministic semantic classes over explicitly supplied owned artifacts.

Explicit paired configuration IDs enable applicability and stored-dependency
comparison. Resource closure, evidence currency and approval remain separate.
"""
from ..graph.artifact_comparison import compare_artifacts
from ..graph.comparison_values import ComparisonInputs, ComparisonResult
from ..model.canonical import canonical_json_sha256
from ..model.domain_schemas import validate_domain_fields
from ..model.errors import ModelError
from ..model.record_contracts import RECORD_TYPES
from ..model.record_schemas import validate_record_fields
from ..model.plan_schemas import validate_plan_fields
from ..model.versions import PLAN_TYPES
from ._semantic_classes import (
    _configuration_comparison, _field_category, _owned_variant_inputs,
    _timing_comparisons, _variant_scope,
)


def compare_semantic(before, after, *, before_configuration=None,
                     after_configuration=None, timing_bounds=None,
                     before_configuration_id=None, after_configuration_id=None,
                     before_currentness=None, after_currentness=None,
                     before_partial=None, after_partial=None):
    """Classify supplied sets; explicit policies never grant approval or writes.

    Configuration comparison requires both typed declarations. Timing bounds
    map existing requirement IDs to an explicit maximum/minimum interpretation.
    Their validity is checked even when the artifacts have no field changes.
    """
    if type(before) is not ComparisonInputs or type(after) is not ComparisonInputs:
        raise ModelError('comparison_inputs_required')
    if before_configuration_id is not None or after_configuration_id is not None:
        before, after = _owned_variant_inputs(before), _owned_variant_inputs(after)
    # Validate the entire supplied field inventory before classifying changes.
    # No stored approval state authenticates the records or resolves references.
    for inputs in (before, after):
        for record in inputs.records:
            value = record.data
            kind = value['artifact_type']
            validate = (validate_plan_fields if kind in PLAN_TYPES else
                        validate_record_fields if kind in RECORD_TYPES else validate_domain_fields)
            validate(value)
    base = compare_artifacts(before, after).data
    left = {record.identity.id: record.data for record in before.records}
    right = {record.identity.id: record.data for record in after.records}
    configuration, configuration_inputs = _configuration_comparison(
        before_configuration, after_configuration, before, after)
    variant = _variant_scope(before, after, before_configuration_id, after_configuration_id,
                             before_partial=before_partial, after_partial=after_partial)
    policy, timing = _timing_comparisons(timing_bounds, left, right)
    timing_by_id = {row['artifact_id']: row for row in timing}
    changes = base['changes']
    for item in changes:
        identity = item['artifact_id']
        value = right.get(identity, left.get(identity))
        # Preserve whole-artifact classes such as retirement and document edits;
        # replace only the field-level categories with their declared semantics.
        categories = set(item['categories']) - {field['category'] for field in item['fields']}
        for field in item['fields']:
            field['category'] = _field_category(value['artifact_type'], field)
            if field['pointer'] == '/timing' or field['pointer'].startswith('/timing/'):
                if identity in timing_by_id:
                    field['category'] = timing_by_id[identity]['category']
            categories.add(field['category'])
        item['categories'] = sorted(categories)
    categories = {category for item in changes for category in item['categories']}
    if configuration['changed']:
        categories.add('configuration_changed')
    if variant['state'] == 'evaluated':
        if variant['configuration_changed']:
            categories.add('configuration_changed')
        if variant['membership_changed']:
            categories.add('configuration_scope_changed')
    inputs = {'before_artifacts_sha256': before.fingerprint, 'after_artifacts_sha256': after.fingerprint,
              'configuration_inputs': configuration_inputs, 'timing_bounds': policy}
    currentness = None
    evidence_currency = {'state': 'not_evaluated'}
    if before_currentness is not None or after_currentness is not None:
        from ..verification.currentness_input import checked_currentness_records
        previous = checked_currentness_records(before_currentness, before.records,
            before_configuration, before_configuration_id)
        following = checked_currentness_records(after_currentness, after.records,
            after_configuration, after_configuration_id)
        currentness = {'before': previous, 'after': following,
                      'changed': previous['sha256'] != following['sha256']}
        inputs['currentness_inputs'] = {'before_sha256': previous['sha256'],
                                       'after_sha256': following['sha256']}
        evidence_currency = {'state': 'compared',
            'before_sha256': previous['observation']['coverage_sha256'],
            'after_sha256': following['observation']['coverage_sha256']}
        if currentness['changed']:
            categories.add('currentness_changed')
    return ComparisonResult({'comparison_version': 'semantic-diff-v1',
        'project_id': before.project_id, 'input_sha256': canonical_json_sha256({**inputs,
            **({'configuration_scope': variant} if variant['state'] == 'evaluated' else {})}),
        **inputs, 'changed': base['changed'] or bool(configuration['changed'])
            or variant.get('configuration_changed', False) or variant.get('membership_changed', False)
            or (currentness is not None and currentness['changed']),
        'categories': sorted(categories), 'changes': changes,
        'project_configuration': configuration, 'timing': timing,
        'inventory_delta': {'scope': 'supplied_artifact_sets',
            'added_ids': sorted(right.keys() - left.keys()), 'removed_ids': sorted(left.keys() - right.keys())},
        'configuration_scope': variant,
        'evidence_currency': evidence_currency,
        **({'currentness': currentness} if currentness is not None else {}),
        'validation_scope': 'supplied_artifact_fields_and_declared_semantics_only',
        'full_semantic_validation': False, 'approval_granted': False, 'write_authorized': False})
