"""Installed project opt-in and the additive, typed optional-clarification ABI."""
import base64
from hashlib import sha256
import json
import re
from .budget_limits import CLARIFICATION_LIMITS

MIXED = 'patch_ready_with_clarification'
IMPLEMENTATIONS = ('patch_ready', MIXED)
CAPABILITY_PATH = 'verification/development_contract.json'
CAPABILITY = {'format_version': 1, 'decision_rule': 'SPECROAD-DECISION-1',
    'decision_contract_version': 4, 'bundle_plan_format_version': 2,
    'mixed_status': MIXED, 'clarification_limit': 3, 'max_clarification_stages': 1,
    'clarification_position': 'prefix', 'implementation_required': True}


def capability(value):
    if (type(value) is not dict or set(value) != set(CAPABILITY)
            or any(type(value[k]) is not type(v) or
                (value[k] not in CLARIFICATION_LIMITS if k == 'clarification_limit' else value[k] != v)
                for k, v in CAPABILITY.items())):
        raise ValueError('Unsupported installed development contract')
    return value


def supports_v4(source):
    value = source.get('development_contract')
    if value is None:
        return False
    capability(value)
    return True


def budget_driven_clarification(source):
    """The new twenty-slot project marker opts into the new successor policy.

    Old marker/attempt bytes keep their original meaning. A new source may
    carry a smaller, already consumed budget without silently replenishing it.
    """
    return supports_v4(source) and source['development_contract']['clarification_limit'] == 20


def validate_regression_catalog(stage, *, before=None, public=False):
    """Only rebind the existing catalog's hash; never change its other bytes.

    Public progress contains hashes only. Its shape check is not admission:
    Control rechecks the original full plan and native snapshots. Preparation,
    live Apply and passive snapshot replay supply the actual preimage bytes.
    """
    name = 'verification/regressions.json'
    if stage.get('role') != 'clarification' or name not in stage['after']:
        return
    spec = _specification_path(stage)
    if any(key not in stage['before'] or key not in stage['after'] for key in (name, spec)):
        raise ValueError('Clarification catalog needs existing bound catalog and specification')
    if public:
        if 'payloads' in stage:
            raise ValueError('Public clarification evidence cannot carry payloads')
        return

    def decode(encoded, expected):
        limit = 32 * 1024 * 1024
        if type(encoded) is not str or len(encoded) > ((limit + 2) // 3) * 4:
            raise ValueError('Clarification payload exceeds its proof bound')
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > limit or base64.b64encode(raw).decode() != encoded or sha256(raw).hexdigest() != expected:
            raise ValueError('Clarification payload bytes differ from their binding')
        return raw

    def envelope(raw):
        def pairs(items):
            result = {}
            for key, value in items:
                if key in result:
                    raise ValueError('Duplicate clarification catalog key')
                result[key] = value
            return result
        def constant(value):
            raise ValueError('Nonfinite clarification catalog number')
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=constant)
        if (type(value) is not dict or set(value) != {'format_version', 'specification_sha256', 'regressions'}
                or type(value['format_version']) is not int or value['format_version'] != 1
                or type(value['regressions']) is not list or not value['regressions']
                or type(value['specification_sha256']) is not str
                or not re.fullmatch('[0-9a-f]{64}', value['specification_sha256'])):
            raise ValueError('Invalid clarification regression catalog envelope')
        spans = list(re.finditer(rb'"specification_sha256"[ \t\r\n]*:[ \t\r\n]*"([0-9a-f]{64})"', raw))
        if len(spans) != 1 or spans[0][1].decode() != value['specification_sha256']:
            raise ValueError('Clarification needs one literal specification hash field')
        return value['specification_sha256'], spans[0].span(1)

    raw = decode(stage['payloads'][name], stage['after'][name])
    new_spec = decode(stage['payloads'][spec], stage['after'][spec])
    current_hash, _ = envelope(raw)
    if current_hash != sha256(new_spec).hexdigest():
        raise ValueError('Clarification catalog is not bound to the new specification')
    if before is not None:
        if type(before) is not bytes or len(before) > 32 * 1024 * 1024 or sha256(before).hexdigest() != stage['before'][name]:
            raise ValueError('Clarification catalog preimage differs from the native source')
        _, (start, end) = envelope(before)
        if raw != before[:start] + current_hash.encode('ascii') + before[end:]:
            raise ValueError('Clarification may only replace the catalog specification hash')


def _specification_path(stage):
    names = {'docs/specification/SpecRoad_Specification.md',
             'docs/specification/SpecRoad_Spezifikation.md'}
    matches = names.intersection(stage['after'])
    if len(matches) != 1 or (names - matches).intersection(stage['before']):
        raise ValueError('Clarification must bind a single specification')
    return matches.pop()


def _plan_document(name, plan_root, english):
    """A single naming generation per prefix, with no archive or instruction files."""
    if not name.startswith(plan_root):
        return False
    tail = name[len(plan_root):]
    if re.fullmatch(r'(?:milestones/M(?:0[1-9]|1[0-9]|2[01])|'
                    r'supplements/(?:[1-9]|1[0-9]|2[01])-[a-z]|'
                    r'decisions/[a-z0-9][a-z0-9-]*|matrices/Requirements)\.md', tail):
        return True
    if english:
        return tail in ('matrices/Verification.md', 'matrices/Scenarios.md',
                        'matrices/Regressions.md', 'matrices/Handoff.md',
                        'rules/Foundations.md', 'rules/C_Acceptance.md', 'audit/Audit_Follow_Up.md')
    return tail in ('matrices/Verifikation.md', 'matrices/Szenarien.md',
                    'matrices/Regressionen.md', 'matrices/Uebergabe.md',
                    'rules/Grundlagen.md', 'rules/C_Abnahme.md', 'audit/Audit_Nacharbeiten.md')


def validate_roles(data, *, public=False):
    """Same closed role/scope ABI as SpecRoad Apply plan v2; no execution."""
    roles = [s['role'] for s in data['stages']]
    if any(type(role) is not str or role not in ('clarification', 'implementation', 'correction') for role in roles):
        raise ValueError('Unknown stage role')
    if data['handoff_kind'] == 'patch_ready':
        if 'clarification' in roles:
            raise ValueError('Normal handoff hides clarification')
    elif data['handoff_kind'] == MIXED:
        if roles[0] != 'clarification' or roles.count('clarification') != 1 or 'implementation' not in roles[1:]:
            raise ValueError('Mixed handoff requires one optional prefix and implementation')
        first = data['stages'][0]
        spec = _specification_path(first)
        english = spec == 'docs/specification/SpecRoad_Specification.md'
        plan_root = 'docs/development/implementation/'
        plan_name = 'SpecRoad_Implementation_Plan.md' if english else 'SpecRoad_Implementierungsplan.md'
        legacy = 'docs/implementation/SpecRoad_Implementierungsplan.md'
        if not english and legacy in first['before']:
            plan_root = 'docs/implementation/'
        required = {spec, plan_root + plan_name}
        entry_points = {legacy, 'docs/development/implementation/SpecRoad_Implementation_Plan.md',
                        'docs/development/implementation/SpecRoad_Implementierungsplan.md'}
        if (entry_points - required).intersection(first['before']):
            raise ValueError('Ambiguous clarification plan')
        if first.get('deletions'):
            raise ValueError('Clarification cannot delete files')
        paths = set(first['after'])
        if not required <= paths or any(not (name in required or _plan_document(name, plan_root, english) or name in ('verification/catalog.json', 'verification/regressions.json')
                or re.fullmatch(r'verification/requirements/SR-TC-[0-9]{4}\.json', name)) for name in paths):
            raise ValueError('Clarification scope is not the normative document/catalog scope')
        validate_regression_catalog(first, public=public)
        # A failed Apply may already have installed the complete prefix.
        # Its exact targets/roles still need validate_continuation or the
        # native source_parent/remaining_roles proof; this is only shape validation.
        if (any(first['before'].get(name) == first['after'][name] for name in required)
                and not (data['initial_dirty'] and data['correction_of'] is not None)):
            raise ValueError('Clarification requires actual specification and plan changes')
        if not any(s['role'] == 'implementation' and any(not name.startswith(('docs/', 'verification/'))
                and s['before'].get(name) != digest for name, digest in s['after'].items())
                or s['role'] == 'implementation' and any(not name.startswith(('docs/', 'verification/'))
                    for name in s.get('deletions', {})) for s in data['stages'][1:]):
            raise ValueError('An alibi implementation cannot renew authority')
    else:
        raise ValueError('Unknown handoff classification')


def remaining_roles(plan, progress, data):
    """Only an authenticated failed source and its exact open prefix qualify."""
    rest = plan['stages'][len(progress['committed']):]
    prefix = data['stages'][:len(rest)]
    appended = data['stages'][len(rest):]
    previous_ids = {s['commit_id'] for s in plan['stages']}
    if (not rest or [s['commit_id'] for s in prefix] != [s['commit_id'] for s in rest]
            or [s['role'] for s in prefix] != [s['role'] for s in rest]
            or any(s['role'] != 'implementation' or s['commit_id'] in previous_ids for s in appended)):
        raise ValueError('Correction must retain all unfinished commit IDs and roles')
    for old, new in zip(rest, data['stages']):
        if any(new.get('deletions', {}).get(name) != digest
               for name, digest in old.get('deletions', {}).items()):
            raise ValueError('Correction cannot drop or replace a bound deletion')
        if any(old.get('deletions', {}).get(name) != new['deletions'][name]
               for name in set(new.get('deletions', {})) - set(new['before'])):
            raise ValueError('Missing deletion preimage has no original intent')
        if old['role'] == 'clarification' and old['after'] != new['after']:
            raise ValueError('Pending clarification is not new decision authority')
    return rest
