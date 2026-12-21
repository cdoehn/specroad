"""Compiled schema providers for the built-in operation payloads."""
from ..model.artifact_schemas import MATURITIES
from ._schema_fields import obj, arr, text, digest, revision, expected, patch_schema

def create_schema():
    base = {"op": {"const": 'create'}}
    ref = text()
    blob = {"type": "object"}
    return obj({**base, 'artifact': blob, 'result_id': ref})

def update_schema():
    base = {"op": {"const": 'update'}}
    ref = text()
    blob = {"type": "object"}
    return expected({**base, 'target': ref, 'patch': patch_schema()}, ['op', 'target', 'patch'])

def relation_add_schema():
    base = {"op": {"const": 'relation_add'}}
    ref = text()
    blob = {"type": "object"}
    return obj({**base, 'source': ref, 'relation': blob})

def relation_remove_schema():
    base = {"op": {"const": 'relation_remove'}}
    ref = text()
    blob = {"type": "object"}
    return obj({**base, 'source': ref, 'relation_id': ref, 'expected_sha256': digest(), 'reason': text()})

def transition_schema():
    base = {"op": {"const": 'transition'}}
    ref = text()
    blob = {"type": "object"}
    return obj({**base, 'target': ref, 'from': {'enum': list(MATURITIES)}, 'to': {'enum': list(MATURITIES)}, 'metadata': blob})

def retire_schema():
    base = {"op": {"const": 'retire'}}
    ref = text()
    blob = {"type": "object"}
    return expected({**base, 'target': ref, 'reason': text()}, ['op', 'target', 'reason'])

def evidence_record_schema():
    base = {"op": {"const": 'evidence_record'}}
    ref = text()
    blob = {"type": "object"}
    imported = obj({'format_version': {'const': 'evidence-import-context-v1'},
        'import_format': {'const': 'generic'}, 'source_path': text(),
        'source_sha256': digest(), 'preparation_sha256': digest(),
        'policy': {'enum': ['abort_import', 'skip_invalid_with_diagnostic']}})
    extended = obj({'format_version': {'const': 'evidence-import-context-v2'},
        'import_format': {'enum': ['generic','junit','sarif']}, 'source_path': text(),
        'source_sha256': digest(), 'preparation_sha256': digest(),
        'policy': {'enum': ['abort_import','skip_invalid_with_diagnostic']},
        **{k:text() for k in ('mapping_path','measurements_path','external_identifiers_path')},
        **{k:digest() for k in ('mapping_sha256','measurements_sha256','external_identifiers_sha256')},
        'tool': blob, 'run_context': blob},
        ['format_version','import_format','source_path','source_sha256','preparation_sha256','policy'])
    # The required version constants make these branches disjoint.
    imported = {'anyOf':[imported,extended]}
    return obj({**base, 'evidence': blob, 'import_context': imported,
                'configuration_id': {'anyOf': [{'type': 'null'}, ref]}}, ['op', 'evidence'])

def attachment_add_schema():
    base = {"op": {"const": 'attachment_add'}}
    ref = text()
    blob = {"type": "object"}
    return obj({**base, 'target': ref, 'attachment': obj({'path': text(), 'media_type': text(), 'size': {'type': 'integer', 'minimum': 0}, 'sha256': digest()}),
        'content_base64': {'type': 'string'}}, ['op', 'target', 'attachment'])

def attachment_remove_schema():
    base = {"op": {"const": 'attachment_remove'}}
    ref = text()
    blob = {"type": "object"}
    return obj({**base, 'target': ref, 'path': text(), 'expected_sha256': digest(), 'reason': text()})

def representation_normalize_schema():
    base = {"op": {"const": 'representation_normalize'}}
    ref = text()
    blob = {"type": "object"}
    return obj({**base, 'path': text(), 'expected_byte_sha256': digest(), 'target_byte_sha256': digest()})

def relation_review_record_schema():
    base = {"op": {"const": 'relation_review_record'}}
    ref = text()
    blob = {"type": "object"}
    withdrawal = expected({'target': ref, 'reason': text()}, ['target', 'reason'])
    marker = obj({'format_version': {'const': 'relation-review-set-v1'},
                  'displayed_ids': {**arr(ref), 'minItems': 1, 'uniqueItems': True},
                  'selection_sha256': digest(), 'request_id': text(), 'review_sha256': digest(),
                  'verifier_id': text(), 'version': text()})
    return obj({**base, 'record': blob, 'source': ref, 'target': ref, 'review_set': marker,
        'approval_withdrawals': arr(withdrawal), 'expected_revision': revision(),
        'expected_sha256': digest()}, ['op', 'record', 'source', 'target', 'approval_withdrawals'])

def proposal_create_schema():
    return obj({'op': {'const': 'proposal_create'}, 'record': {'type': 'object'}})


def proposal_change_schema():
    schema = obj({'op': {'const': 'proposal_change'}, 'target': text(),
        'expected_revision': revision(), 'expected_sha256': digest(),
        'action': {'enum': ['add', 'add-batch', 'update', 'remove', 'move']},
        'changed_change_ids': {'type': 'array', 'items': text(), 'uniqueItems': True},
        'record': {'type': 'object'}})
    schema['anyOf'] = [
        {'properties': {'action': {'const': 'add-batch'},
                        'changed_change_ids': {'minItems': 1}}},
        {'properties': {'action': {'not': {'const': 'add-batch'}},
                        'changed_change_ids': {'not': {'minItems': 2}}}},
    ]
    return schema


def proposal_control_schema():
    base = {"op": {"const": 'proposal_control'}}
    ref = text()
    blob = {"type": "object"}
    event = obj({'from': text(), 'to': text(), 'reason': text(), 'result_sha256': digest()})
    fields = {**base, 'target': ref, 'expected_revision': revision(), 'expected_sha256': digest(), 'content_revision': revision(), 'content_sha256': digest(), 'base_model_root_sha256': digest(), 'change_plan_sha256': digest(), 'events': {'type': 'array', 'items': event, 'minItems': 0}}
    required = list(fields)
    fields['review_start'] = obj({'format_version': {'const': 'proposal-review-start-evidence-v1'},
        'validation_bytes_base64': text(), 'check_bytes_base64': text()})
    fields['review_decision'] = {'anyOf': [obj({
        'format_version': {'const': version}, 'decision': {'enum': decisions},
        'comment': {'anyOf': [{'type': 'string'}, {'type': 'null'}]},
        'assessment_bytes_base64': text()}) for version, decisions in (
            ('proposal-review-decision-v1', ['approved', 'rejected']),
            ('proposal-review-decision-v2', ['rejected', 'withdrawn']),
            ('proposal-review-decision-v3', ['approved', 'rejected', 'withdrawn']))]}
    fields['apply_check'] = obj({'format_version': {'const': 'proposal-apply-evidence-v1'},
        'assessment_bytes_base64': text()})
    return obj(fields, required)


def baseline_create_schema():
    return obj({'op': {'const': 'baseline_create'}, 'record': {'type': 'object'},
        'objects': arr(obj({'path': text(), 'bytes_base64': {'type': 'string'}}))})

