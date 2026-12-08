"""Small synthetic catalog bytes for the native clarification boundary tests."""
import base64
from hashlib import sha256
import json
import re

SPEC = 'docs/specification/SpecRoad_Spezifikation.md'
PLAN = 'docs/development/implementation/SpecRoad_Implementierungsplan.md'
REG = 'verification/regressions.json'


def catalog(spec):
    digest = sha256(spec).hexdigest()
    value = {'format_version': 1, 'specification_sha256': digest, 'regressions': [
        {'regression_id': f'R-{index:02}', 'requirement_id': 'SR-REQ-0650',
         'verification_id': 'SR-VER-0041', 'test_ids': ['case.0'],
         'contract': 'Unveränderte Belegbytes ' + digest}
        for index in range(1, 48)]}
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()


def rebind(raw, spec):
    match = re.search(rb'"specification_sha256": "([0-9a-f]{64})"', raw)
    start, end = match.span(1)
    return raw[:start] + sha256(spec).hexdigest().encode() + raw[end:]


def payload(stage, name, raw):
    stage['after'][name] = sha256(raw).hexdigest()
    stage['payloads'][name] = base64.b64encode(raw).decode()


def bound_bundle():
    from test_apply_mixed_bundle import typed
    value = typed(True)
    stage = value['stages'][0]
    before = {SPEC: b'Original specification\n', PLAN: b'Original acceptance\n'}
    before[REG] = catalog(before[SPEC])
    after = {SPEC: b'Explicit normative clarification\n', PLAN: b'Updated acceptance\n'}
    after[REG] = rebind(before[REG], after[SPEC])
    for name, raw in after.items():
        stage['before'][name] = sha256(before[name]).hexdigest()
        payload(stage, name, raw)
    return value, before, after


def changed_catalog(raw, fault):
    value = json.loads(raw)
    if fault == 'id':
        value['regressions'][0]['regression_id'] = 'R-99'
    elif fault == 'test-id':
        value['regressions'][0]['test_ids'] = ['different.test']
    elif fault == 'contract':
        value['regressions'][0]['contract'] = 'Different acceptance'
    elif fault == 'order':
        value['regressions'].reverse()
    elif fault == 'remove':
        value['regressions'].pop()
    elif fault == 'format':
        return json.dumps(value, separators=(',', ':')).encode()
    else:
        raise AssertionError(fault)
    return (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()


def write_tree(root, files):
    for name in ('src/specroad', 'tests', 'tools', 'verification'):
        (root / name).mkdir(parents=True, exist_ok=True)
    (root / 'pyproject.toml').write_text('[project]\nname="fixture"\n')
    for name, raw in files.items():
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        target.chmod(0o644)
