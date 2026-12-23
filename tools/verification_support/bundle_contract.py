"""Pure Apply bundle and correction contracts; no host operations."""
import base64
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import uuid


DELETION_CAPABILITY_PATH = 'verification/apply_deletion_contract.json'
DELETION_CAPABILITY = {'format_version': 1, 'bundle_plan_format_version': 2, 'operation': 'bound_regular_file_deletion', 'full_preimage_required': True, 'correction_requires_original_intent': True}

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(',', ':')).encode()


def validate_bundle(data):
    version = data.get('format_version') if type(data) is dict else None
    fields = {'format_version', 'bundle_number', 'source_result_sha256', 'binding',
              'apply_repository', 'branch', 'initial_dirty', 'stages', 'correction_of'}
    if version == 2:
        fields.add('handoff_kind')
    if (type(data) is not dict or set(data) != fields
            or type(version) is not int or version not in (1, 2)
            or type(data['initial_dirty']) is not bool or data['branch'] not in ('dev', 'dev2')
            or not re.fullmatch(r'[0-9]{3,}', data['bundle_number'])
            or not re.fullmatch(r'[0-9a-f]{64}', data['source_result_sha256'])
            or not Path(data['apply_repository']).is_absolute()
            or type(data['stages']) is not list or not data['stages']):
        raise ValueError('Invalid Apply bundle plan')
    if set(data['binding']) != {'repo_id', 'base_commit', 'state_fingerprint', 'fingerprint_algorithm'}:
        raise ValueError('Incomplete native Result binding')
    binding = data['binding']
    identity = uuid.UUID(binding['repo_id'])
    if (identity.version != 4 or str(identity) != binding['repo_id']
            or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', binding['base_commit'])
            or not re.fullmatch(r'[0-9a-f]{16}', binding['state_fingerprint'])
            or binding['fingerprint_algorithm'] != 'patchharbor-state-v1'):
        raise ValueError('Invalid native Result binding')
    ids = []
    for index, stage in enumerate(data['stages']):
        stage_fields = {'commit_id', 'message', 'before', 'after', 'payloads', 'source_sha256', 'test_plan'}
        if version == 2:
            stage_fields.add('role')
        if type(stage) is dict and ('deletions' in stage or 'delete_preimages' in stage):
            stage_fields |= {'deletions', 'delete_preimages'}
        if (type(stage) is not dict or set(stage) != stage_fields
                or not re.fullmatch(r'[A-Za-z0-9_.-]{1,128}', stage['commit_id'])
                or not stage['message'] or '\n' in stage['message'] or '\0' in stage['message']
                or not (stage['after'] or stage.get('deletions')) or set(stage['payloads']) != set(stage['after'])
                or not set(stage['before']) <= set(stage['after']) | set(stage.get('deletions', {}))
                or stage['test_plan']['commit_id'] != stage['commit_id']
                or not re.fullmatch(r'[0-9a-f]{64}', stage['source_sha256'])):
            raise ValueError('Invalid commit stage')
        validate_deletions(stage, version, allow_absent=(index == 0 and data['initial_dirty']
                           and data['correction_of'] is not None))
        ids.append(stage['commit_id'])
        for name, digest in {**stage['before'], **stage['after'], **stage.get('deletions', {})}.items():
            path = PurePosixPath(name)
            if (path.is_absolute() or str(path) != name or '\\' in name
                    or any(p.lower() in ('.', '..', '.git', '.patchharbor') for p in path.parts)
                    or not re.fullmatch(r'[A-Za-z0-9_./-]+', name)
                    or not re.fullmatch(r'[0-9a-f]{64}', digest)):
                raise ValueError('Unsafe stage path or hash')
        for name, encoded in stage['payloads'].items():
            if sha256(base64.b64decode(encoded, validate=True)).hexdigest() != stage['after'][name]:
                raise ValueError('Stage payload differs from its hash')
        changed_tests = {n for n in stage['after'] if n.startswith('tests/')
                         and PurePosixPath(n).name.startswith('test_') and n.endswith('.py')}
        if not changed_tests <= set(stage['test_plan']['test_files']):
            raise ValueError('Every changed test file must be in the required selection')
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate commit IDs')
    if data['correction_of'] is not None:
        proof = data['correction_of']
        if (set(proof) != {'plan_sha256', 'remaining_commit_ids'}
                or not re.fullmatch(r'[0-9a-f]{64}', proof['plan_sha256'])
                or type(proof['remaining_commit_ids']) is not list
                or not proof['remaining_commit_ids']
                or proof['remaining_commit_ids'] != ids[:len(proof['remaining_commit_ids'])]
                or version == 1 and proof['remaining_commit_ids'] != ids
                or version == 2 and any(s['role'] != 'implementation'
                    for s in data['stages'][len(proof['remaining_commit_ids']):])):
            raise ValueError('Correction must retain the exact remaining commit sequence')
    if version == 2:
        _validate_roles(data)
    return data


def public_plan(data):
    return {**{k: v for k, v in data.items() if k not in ('stages', 'apply_repository')},
            'stages': [{k: v for k, v in s.items() if k not in ('payloads', 'delete_preimages')} for s in data['stages']]}


def remaining_commits(plan, progress, *, result_head):
    """Use only with an independently native-validated failed Result and its log."""
    ids = [s['commit_id'] for s in plan['stages']]
    done = progress['committed']
    completed_ids = [s['commit_id'] for s in done]
    if (type(progress.get('format_version')) is not int or progress['format_version'] != 1
            or progress.get('kind') != 'specroad-apply-progress-v1'
            or progress['source_result_sha256'] != plan['source_result_sha256']
            or progress['plan_sha256'] != sha256(canonical(plan)).hexdigest()
            or progress['phase'] != 'failed' or completed_ids != ids[:len(done)]
            or len(done) > len(ids) or len(set(ids)) != len(ids)
            or progress['remaining_commit_ids'] != ids[len(done):]
            or progress['actual_head'] != result_head):
        raise ValueError('Unproven remaining commit sequence')
    parent = plan['binding']['base_commit']
    seen = {parent}
    for row in done:
        if (row['parent'] != parent or row['commit'] in seen
                or not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}', row['commit'])
                or not re.fullmatch(r'[0-9a-f]{64}', row['gate']['selection_sha256'])):
            raise ValueError('Unproven completed commit chain')
        parent = row['commit']
        seen.add(parent)
    if result_head != parent:
        raise ValueError('HEAD moved without a proved completed stage; inspect the Result')
    return plan['stages'][len(done):]


def validate_continuation(previous, progress, data):
    """Bind a correction to the exact failed public plan and retained commit prefix.

    The caller must native-validate the source Result first. This pure helper
    grants neither fresh clarification authority nor permission to replay work.
    """
    validate_bundle(data)
    rest = remaining_commits(previous, progress, result_head=data['binding']['base_commit'])
    expected = {'plan_sha256': sha256(canonical(previous)).hexdigest(),
                'remaining_commit_ids': [s['commit_id'] for s in rest]}
    if (data['format_version'] != previous['format_version'] or data['correction_of'] != expected
            or [s['commit_id'] for s in data['stages'][:len(rest)]] != expected['remaining_commit_ids']
            or any(s['commit_id'] in {old['commit_id'] for old in previous['stages']}
                   for s in data['stages'][len(rest):])):
        raise ValueError('Correction differs from the bound remaining sequence')
    if data['format_version'] == 2:
        if [s['role'] for s in data['stages'][:len(rest)]] != [s['role'] for s in rest]:
            raise ValueError('Correction cannot relabel remaining stage roles')
        for old, new in zip(rest, data['stages']):
            if any(new.get('deletions', {}).get(name) != digest
                   for name, digest in old.get('deletions', {}).items()):
                raise ValueError('Correction cannot drop or replace a bound deletion')
            if any(old.get('deletions', {}).get(name) != new['deletions'][name]
                   for name in set(new.get('deletions', {})) - set(new['before'])):
                raise ValueError('Missing deletion preimage has no original intent')
            if old['role'] == 'clarification' and old['after'] != new['after']:
                raise ValueError('Pending clarification cannot become a new decision')
    return data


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


def _validate_roles(data):
    """Validate optional clarification roles without changing execution order."""
    roles = [stage['role'] for stage in data['stages']]
    if any(role not in ('clarification', 'implementation', 'correction') for role in roles):
        raise ValueError('Unknown stage role')
    if data['handoff_kind'] == 'patch_ready':
        if 'clarification' in roles:
            raise ValueError('A normal handoff cannot hide clarification')
    elif data['handoff_kind'] == 'patch_ready_with_clarification':
        if roles[0] != 'clarification' or roles.count('clarification') != 1 or 'implementation' not in roles[1:]:
            raise ValueError('Mixed handoff requires one clarification prefix and implementation')
        first = data['stages'][0]
        paths = set(first['after'])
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
        if not required <= paths or any(not (name in required or _plan_document(name, plan_root, english) or name in ('verification/catalog.json', 'verification/regressions.json')
                or re.fullmatch(r'verification/requirements/SR-TC-[0-9]{4}\.json', name)) for name in paths):
            raise ValueError('Clarification must update specification and plan within the document/catalog scope')
        validate_regression_catalog(first)
        # A failed Apply may already have installed the complete prefix.
        # Its exact targets/roles still need validate_continuation or the
        # native source_parent/remaining_roles proof; this is only shape validation.
        if (any(first['before'].get(name) == first['after'][name] for name in required)
                and not (data['initial_dirty'] and data['correction_of'] is not None)):
            raise ValueError('Clarification cannot be an unchanged document marker')
        if not any(stage['role'] == 'implementation' and any(
                not name.startswith(('docs/', 'verification/')) and stage['before'].get(name) != digest
                for name, digest in stage['after'].items()) or stage['role'] == 'implementation' and any(
                not name.startswith(('docs/', 'verification/')) for name in stage.get('deletions', {}))
                for stage in data['stages'][1:]):
            raise ValueError('Mixed handoff requires an actual implementation change')
    else:
        raise ValueError('Unknown handoff classification')


def validate_deletions(stage, version, *, allow_absent=False):
    """Optional v2 tombstones bind complete original bytes, including after failure."""
    if not ({'deletions', 'delete_preimages'} & set(stage)):
        return
    removed, originals = stage.get('deletions'), stage.get('delete_preimages')
    if (version != 2 or stage.get('role') not in ('implementation', 'correction')
            or type(removed) is not dict or not removed or type(originals) is not dict
            or set(originals) != set(removed) or set(removed) & set(stage['after'])):
        raise ValueError('Invalid explicit deletion contract')
    scope = set(stage['after']) | set(removed)
    if len(scope) > 100000 or any(str(parent) in scope for name in scope
            for parent in Path(name).parents if str(parent) != '.'):
        raise ValueError('Stage file/directory scope collision or size overflow')
    selection = stage['test_plan']
    if (set(selection) != {'format_version', 'commit_id', 'test_ids', 'test_files', 'reason'}
            or type(selection['format_version']) is not int or selection['format_version'] != 1
            or type(selection['reason']) is not str or not selection['reason'].strip()
            or len(selection['reason']) > 4000
            or any(type(selection[k]) is not list or any(type(x) is not str or not x
                or '\0' in x or '\n' in x or '\r' in x for x in selection[k])
                or len(selection[k]) != len(set(selection[k])) for k in ('test_files', 'test_ids'))):
        raise ValueError('Deletion requires a complete unambiguous test selection')
    for name, expected_hash in removed.items():
        encoded = originals[name]
        if type(encoded) is not str or len(encoded) > ((32 * 1024 * 1024 + 2) // 3) * 4:
            raise ValueError('Deletion preimage exceeds the passive proof bound')
        raw = base64.b64decode(encoded, validate=True)
        if len(raw) > 32 * 1024 * 1024 or base64.b64encode(raw).decode() != encoded:
            raise ValueError('Deletion preimage must be bounded canonical base64')
        if (sha256(raw).hexdigest() != expected_hash
                or name in stage['before'] and stage['before'][name] != expected_hash
                or name not in stage['before'] and not allow_absent):
            raise ValueError('Deletion preimage is missing or changed')
    if set(removed) & set(stage['test_plan']['test_files']):
        raise ValueError('Deleted tests cannot be selected; require surviving regressions')
    if not stage['test_plan']['test_files'] and not stage['test_plan']['test_ids']:
        raise ValueError('Deletion requires a nonempty surviving test selection')
