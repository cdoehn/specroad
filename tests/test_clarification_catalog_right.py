"""Apply and Control reject malformed, invented or stale catalog bindings."""
import base64
from copy import deepcopy
from hashlib import sha256
import json

import pytest
from verification_support.bundle_contract import validate_bundle, validate_regression_catalog
from specroad_control.mixed_contract import validate_roles, validate_regression_catalog as control_catalog
from support.clarification_catalog import SPEC, REG, bound_bundle, payload


@pytest.mark.parametrize('validator', [validate_bundle, validate_roles])
@pytest.mark.parametrize('fault', [
    'missing-catalog-before', 'missing-spec-before', 'stale-hash', 'wrong-payload',
    'noncanonical-base64', 'duplicate-key', 'nested-duplicate', 'extra-field',
    'missing-field', 'boolean-version', 'nonfinite', 'empty-rows', 'invalid-utf8',
    'escaped-hash-key', 'null-hash',
])
def test_closed_binding_envelope_is_identical_at_both_admissions(validator, fault):
    value, before, after = bound_bundle()
    first = value['stages'][0]
    raw = after[REG]
    if fault == 'missing-catalog-before':
        del first['before'][REG]
    elif fault == 'missing-spec-before':
        del first['before'][SPEC]
    elif fault == 'stale-hash':
        payload(first, REG, before[REG])
    elif fault == 'wrong-payload':
        first['payloads'][REG] = base64.b64encode(raw + b' ').decode()
    elif fault == 'noncanonical-base64':
        first['payloads'][REG] += '\n'
    else:
        content = json.loads(raw)
        if fault == 'duplicate-key':
            raw = raw.replace(b'"format_version": 1,', b'"format_version": 1,"format_version": 1,', 1)
        elif fault == 'nested-duplicate':
            raw = raw.replace(b'"regression_id": "R-01",', b'"regression_id": "R-01","regression_id": "R-01",', 1)
        elif fault == 'invalid-utf8':
            raw += b'\xff'
        elif fault == 'escaped-hash-key':
            raw = raw.replace(b'"specification_sha256"', b'"specification_sha\\u003256"')
        else:
            if fault == 'extra-field': content['other'] = 1
            elif fault == 'missing-field': del content['regressions']
            elif fault == 'boolean-version': content['format_version'] = True
            elif fault == 'nonfinite': content['regressions'][0]['other'] = float('nan')
            elif fault == 'empty-rows': content['regressions'] = []
            elif fault == 'null-hash': content['specification_sha256'] = None
            raw = json.dumps(content).encode()
        payload(first, REG, raw)
    with pytest.raises(ValueError):
        validator(value)


@pytest.mark.parametrize('guard', [validate_regression_catalog, control_catalog])
@pytest.mark.parametrize('fault', ['changed', 'wrong-type', 'duplicate-key'])
def test_original_bytes_are_checked_again_even_with_matching_new_payload(guard, fault):
    value, before, _ = bound_bundle()
    first = value['stages'][0]
    original = before[REG]
    if fault == 'changed':
        original += b' '
    elif fault == 'wrong-type':
        original = bytearray(original)
    else:
        original = original.replace(b'"format_version": 1,', b'"format_version": 1,"format_version": 1,', 1)
        first['before'][REG] = sha256(original).hexdigest()
    with pytest.raises(ValueError):
        guard(first, before=original)


def test_public_progress_cannot_smuggle_payloads_or_replace_full_admission():
    from verification_support.bundle_contract import public_plan
    value, _, _ = bound_bundle()
    with pytest.raises(ValueError, match='cannot carry payloads'):
        validate_roles(value, public=True)
    public = public_plan(value)
    validate_roles(public, public=True)
    with pytest.raises((KeyError, ValueError)):
        validate_roles(public)
    missing = deepcopy(public)
    del missing['stages'][0]['before'][REG]
    with pytest.raises(ValueError):
        validate_roles(missing, public=True)


def test_english_binding_preserves_catalog_bytes_and_rejects_mixed_generations():
    from support.clarification_catalog import PLAN
    from support.plan_scope import add_plan_payload

    value, before, _ = bound_bundle()
    stage = value['stages'][0]
    spec = 'docs/specification/SpecRoad_Specification.md'
    root = 'docs/development/implementation/'
    plan = root + 'SpecRoad_Implementation_Plan.md'
    for field in ('before', 'after', 'payloads'):
        mapping = stage[field]
        mapping[spec] = mapping.pop(SPEC)
        mapping[plan] = mapping.pop(PLAN)
    for name in ('matrices/Verification.md', 'matrices/Scenarios.md', 'matrices/Regressions.md',
                 'matrices/Handoff.md', 'rules/Foundations.md', 'rules/C_Acceptance.md',
                 'audit/Audit_Follow_Up.md'):
        add_plan_payload(stage, root + name)
    for validate in (validate_regression_catalog, control_catalog):
        validate(stage, before=before[REG])
        with pytest.raises(ValueError):
            validate(stage, before=before[REG] + b' ')
    for validate in (validate_bundle, validate_roles):
        validate(value)
        for extra in (SPEC, PLAN, root + 'rules/C_Abnahme.md', root + 'audit/Other.md',
                      'docs/development/archive/implementation/SpecRoad_Implementation_Plan.md'):
            mixed = deepcopy(value)
            add_plan_payload(mixed['stages'][0], extra)
            with pytest.raises(ValueError):
                validate(mixed)
        wrong = deepcopy(value)
        wrong['stages'][0]['before'][SPEC] = stage['before'][spec]
        with pytest.raises(ValueError):
            validate(wrong)
