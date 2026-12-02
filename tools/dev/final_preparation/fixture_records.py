"""Synthetic record identities, dimensions and exact normative-byte allocation."""
from specroad.model.canonical import canonical_json_bytes as jcs
from .files import require

STAMP = '2026-01-01T00:00:00Z'


def token(number):
    alphabet = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
    require(type(number) is int and 0 <= number < 2**128, 'fixture_identity_range')
    digits = ''
    for _ in range(26):
        digits = alphabet[number % 32] + digits
        number //= 32
    return digits


def identity(prefix, number):
    return 'SR-' + prefix + '-' + token(number)


def common(kind, prefix, number):
    actor = dict(actor_type='tool', actor_id='specroad.benchmark.synthetic')
    return dict(schema_version='0.3.0' if kind in ('implementation_plan', 'plan_entry') else '0.2.0',
        id=identity(prefix, number), id_scheme='random128-v1', artifact_type=kind,
        title='Synthetic benchmark ' + str(number), maturity='draft', revision=1,
        created_at=STAMP, updated_at=STAMP, created_by=actor, updated_by=actor,
        relations=[], extensions={}, language='de-DE')


def records(artifacts, relations, normative_bytes):
    require(all(type(v) is int and v >= 0 for v in (artifacts, relations, normative_bytes))
            and artifacts >= 2, 'invalid_fixture_dimensions')
    count = artifacts - 1
    require(relations <= count * (count - 1) // 2, 'insufficient_distinct_acyclic_edges')
    document = common('document', 'DOC', 0)
    document.update(purpose='Synthetic performance fixture', audience='Measurement operators',
                    document_role='primary_specification', render_policy={})
    values = [document]
    for n in range(1, count + 1):
        value = common('requirement', 'REQ', n)
        value.update(requirement_kind='functional', normative_force='must', statement='Das System speichert Daten.',
            priority='mandatory', criticality='normal', implementation_status='not_started',
            verification_plan_status='not_planned')
        values.append(value)
    # Short acyclic edges first, with exact cardinality and no quadratic scan.
    remaining = relations
    for distance in range(1, count):
        if not remaining:
            break
        for n in range(distance + 1, count + 1):
            if not remaining:
                break
            values[n]['relations'].append(dict(relation_id='REL-' + token(relations - remaining + 1),
                id_scheme='random128-v1', type='refines', target=identity('REQ', n-distance),
                external_identities=[], extensions={}))
            remaining -= 1
    base = sum(len(jcs(v)) for v in values)
    require(normative_bytes == 0 or normative_bytes >= base, 'normative_byte_target_too_small')
    padding, extra = divmod(max(0, normative_bytes-base), count)
    for i, value in enumerate(values[1:]):
        value['statement'] += 'x' * (padding + (i < extra))
    return values
