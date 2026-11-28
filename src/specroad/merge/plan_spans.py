"""Original span selection, separate from the semantic Plan field decisions."""
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from ..storage.plan_json_spans import member_spans
from .conflict_schema import ROLES
from .field_values import _MISSING


def signature(original):
    source, section, end = original
    raw = source.source_bytes
    start = section.header.start
    edits = [(s.start, s.end, b'<field>') for s in (section.title, section.display_id,
             section.checkbox, section.body) if s is not None]
    edits += [(section.metadata.start+a, section.metadata.start+b, b'<value>')
              for _, _, a, b in member_spans(section.metadata.read(raw))]
    chunk = raw[start:end]
    for a, b, value in sorted(edits, reverse=True):
        chunk = chunk[:a-start] + value + chunk[b-start:]
    return chunk


def _role(values):
    old, left, right = (values.get(r, _MISSING) for r in ROLES)
    if left == right and left is not _MISSING:
        return 'ours'
    if left == old and right is not _MISSING:
        return 'theirs'
    if right == old and left is not _MISSING:
        return 'ours'
    present = [r for r in ROLES if r in values]
    if len(present) == 1:
        return present[0]
    # Deletion has no rendering preference. Semantic removal is decided above.
    if left is _MISSING:
        return 'theirs' if right is not _MISSING else 'base'
    if right is _MISSING:
        return 'ours'
    return None


def _signatures(available):
    # Equal projections can still carry different original spelling. Preserve
    # unilateral spelling and expose competing spelling instead of discarding it.
    values = [jcs(row[1].artifact.data) for row in available.values()]
    if len(set(values)) == 1:
        return {r: row[0].source_bytes[row[1].header.start:row[2]] for r,row in available.items()}
    return {r: signature(row) for r,row in available.items()}


def conflicting_carriers(plans):
    roots = set()
    for identifier in plans.ids:
        available = {r: plans.sections[r][identifier] for r in ROLES if identifier in plans.sections[r]}
        if _role(_signatures(available)) is None:
            roots.update(row[0].projections[0].data['id'] for row in available.values())
    preambles = {}
    for role, sources in plans.carriers.items():
        for source in sources:
            root = source.projections[0].data['id']
            preambles.setdefault(root, {})[role] = source.source_bytes[:source.sections[0].header.start]
    roots.update(root for root, values in preambles.items() if _role(values) is None)
    return {root: {r: plans.sections[r][root][0].source_bytes.decode('utf-8')
                  if root in plans.sections[r] else _MISSING for r in ROLES} for root in sorted(roots)}


def originals(plans, targets, preferred):
    """Pick original pieces, never accept user-supplied replacement bytes."""
    choices = {}
    for key, rows in targets.items():
        for row in rows:
            if row['pointer'] != '/@source_spans':
                continue
            identity = row['identity']['id']
            value = row['value']
            matching = [r for r in ROLES if identity in plans.sections[r] and
                        value == {'state': 'present', 'domain': 'json-v1',
                                  'value': plans.sections[r][identity][0].source_bytes.decode('utf-8')}]
            if not matching:
                raise ModelError('merge_plan_span_binding')
            choices[identity] = matching[0]
    selected, preambles = {}, {}
    for identifier in plans.ids:
        available = {r: plans.sections[r][identifier] for r in ROLES if identifier in plans.sections[r]}
        owners = [row[0].projections[0].data['id'] for row in available.values()]
        explicit = [choices[root] for root in owners if root in choices]
        if explicit and len(set(explicit)) > 1:
            raise ModelError('merge_plan_span_selection_conflict')
        role = explicit[0] if explicit else _role(_signatures(available))
        if role is None:
            raise ModelError('merge_plan_span_selection_required')
        if role not in available:
            role = preferred.get(identifier) or next(r for r in ('ours','theirs','base') if r in available)
        elif not explicit and len(set(_signatures(available).values())) == 1:
            role = preferred.get(identifier) or role
        selected[identifier] = available[role]
    for role, sources in plans.carriers.items():
        for source in sources:
            identity = source.projections[0].data['id']
            if identity in preambles:
                continue
            values = {r: plans.sections[r][identity][0].source_bytes[:plans.sections[r][identity][1].header.start]
                      for r in ROLES if identity in plans.sections[r]}
            chosen = choices.get(identity) or _role(values)
            if chosen is None or chosen not in values:
                raise ModelError('merge_plan_span_selection_required')
            preambles[identity] = values[chosen]
    return selected, preambles
