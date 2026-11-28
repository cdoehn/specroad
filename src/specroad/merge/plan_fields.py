"""Native Plan projections in the existing source-bound three-way merge.

No second source model, text merge or publication authority. Plan relations
are merged in their owners; native graph projection derives the final edges.
"""
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from ..changes.merge_metadata import AUDIT
from ..storage.plan_markdown import parse_plan
from .field_values import _MISSING
from ._field_merge import merge_owned
from .conflict_schema import ROLES
from .schema_collections import same_value, check_collections


def plan_identity(identity, observed):
    key = jcs(identity)
    return any(key in observed[role] and (
        observed[role][key][1]['value_domain'] == 'plan-projection-v1' or
        observed[role][key][1]['pointer'].startswith('/projections/')) for role in ROLES)


def projection_value(raw, identity, path):
    return parse_plan(raw, path=path).section(identity).artifact.data


def fields(value):
    return value if value is _MISSING else {k: v for k, v in value.items() if k not in AUDIT}


class PlanMerge:
    def __init__(self, sources, observed):
        self.sources, self.observed = sources, observed
        self.carriers, self.values, self.sections = {}, {}, {}
        for role in ROLES:
            paths = {obs['path'] for _, obs in observed[role].values()
                     if obs['value_domain'] == 'plan-projection-v1'}
            carriers = tuple(parse_plan(getattr(sources, role).files[path], path=path) for path in sorted(paths))
            self.carriers[role] = carriers
            self.values[role] = {p.data['id']: p.data for source in carriers for p in source.projections}
            self.sections[role] = {s.artifact.data['id']: (source, s, source.sections[i+1].header.start
                if i+1 < len(source.sections) else len(source.source_bytes))
                for source in carriers for i, s in enumerate(source.sections)}
        self.ids = sorted(set().union(*(self.values[r] for r in ROLES)))
        self.removed_conflicts = self._removed_subtrees()

    def owns(self, identity):
        return plan_identity(identity, self.observed)

    def originals(self, identifier):
        return {role: self.values[role].get(identifier, _MISSING) for role in ROLES}

    def _removed_subtrees(self):
        from ..authoring.plan_operations import _subtree
        original, result = self.values['base'], set()
        for side, other in (('ours', 'theirs'), ('theirs', 'ours')):
            deleted = original.keys() - self.values[side].keys()
            for identifier in sorted(deleted):
                if original[identifier].get('parent_id') in deleted or identifier not in self.values[other]:
                    continue
                before = _subtree(original, identifier)
                after = _subtree(self.values[other], identifier)
                old = {i: fields(original[i]) for i in before}
                new = {i: fields(self.values[other][i]) for i in after}
                if jcs(old) != jcs(new):
                    result.update(i for i in before if i in self.values[other])
        return result

    def merge(self, identifier):
        from .conflicts import _rules
        values = self.originals(identifier)
        rules = _rules(next(value for value in values.values() if value is not _MISSING))
        for value in values.values():
            check_collections(value, rules)
        prepared = [fields(values[role]) for role in ROLES]
        return merge_owned(*prepared, rules=rules)

    def _relation_guards(self, add):
        # Derived edges belong to structure. Stored edges retain the ordinary
        # identity/owner/creation guards even though their set is merged here.
        stored, derived = {}, {}
        for role in ROLES:
            for identifier,value in self.values[role].items():
                for relation in value['relations']:
                    stored.setdefault(relation['relation_id'], {})[role] = (identifier, relation)
            for identity, observation in self.observed[role].values():
                if identity['kind']=='relation' and observation['pointer'].startswith('/projections/'):
                    if identity['id'] not in stored or role not in stored[identity['id']]:
                        derived.setdefault(identity['id'], set()).add(role)
        for identifier, by_role in stored.items():
            kind = None
            if identifier in derived:
                kind = 'relation_invalid_combination'
            elif len({row[0] for row in by_role.values()}) != 1:
                kind = 'relation_owner_change'
            elif any(len({jcs(row[1].get(field)) for row in by_role.values()}) > 1
                     for field in ('created_at', 'created_by')):
                kind = 'relation_origin_metadata_change'
            if kind:
                add({'kind':'relation','id':identifier,'version':None},kind)

    def add_conflicts(self, add, blocked):
        from .plan_spans import conflicting_carriers
        self._relation_guards(add)
        for identifier in self.ids:
            identity = {'kind': 'artifact', 'id': identifier, 'version': None}
            if jcs(identity) in blocked:
                continue
            values = self.originals(identifier)
            old, left, right = (values[r] for r in ROLES)
            if old is _MISSING and left is not _MISSING and right is not _MISSING and jcs(left) != jcs(right):
                add(identity, 'identity_collision', values=values)
                continue
            if identifier in self.removed_conflicts:
                add(identity, 'remove_edit', values=values)
                continue
            _, conflicts = self.merge(identifier)
            for row in conflicts:
                # At the projection root keep the complete original audit values
                # so the observation hash still binds the source projection.
                originals = values if not row.pointer else {
                    role: getattr(row, role).value if getattr(row, role).present else _MISSING for role in ROLES}
                add(identity, row.kind, row.pointer, originals,
                    [key.value for key in getattr(row, 'element_keys', ())])
        for identifier, values in conflicting_carriers(self).items():
            identity = {'kind': 'artifact', 'id': identifier, 'version': None}
            if jcs(identity) not in blocked:
                add(identity, 'plan_source_spans', '/@source_spans', values)

    def selected_role(self, identifier, candidate, forced):
        from .conflicts import _rules
        if not forced:
            originals = self.originals(identifier)
            rules = _rules(next(v for v in originals.values() if v is not _MISSING))
            for role in ('ours', 'theirs', 'base'):
                if same_value(fields(originals[role]), candidate, (), rules):
                    return role
        return None
