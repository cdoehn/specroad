"""Lookups for the optional release work list, independent of display and decisions."""
from collections import defaultdict


class ScopeLinks:
    """Index the same stored links for paths, relation reviews and risk measures."""

    def __init__(self, report, records):
        scope = report['binding']['release_scope']
        self.resolved = scope is not None
        self.members = set(scope['artifact_ids']) if self.resolved else set()
        self.external = {} if not self.resolved else {
            link['relation_id']: link['external'] for link in scope['required_dependencies']}
        self.relation_types = {}
        self.mitigations = defaultdict(set)
        # Even when closure failed the native gates inspect the release itself.
        for source in self.members | {report['release_id']}:
            for edge in records[source]['relations']:
                self.relation_types[edge['relation_id']] = edge['type']
                if edge['type'] == 'mitigates' and source in self.members:
                    self.mitigations[edge['target']].add(source)

    def paths(self, origins):
        """One predecessor for each admitted node, in native traversal order."""
        if not self.resolved:
            return
        for node, (parent, relation_id, pointer) in origins:
            if parent is None:
                via = 'seed'
            elif pointer.startswith('/seeds/'):
                via = 'incoming_seed'
            elif pointer.startswith('/current_reviews/'):
                via = 'review'
            else:
                via = 'relation' if relation_id else 'dependency'
            yield dict(kind=node.kind, id=node.identity, via=via, pointer=pointer,
                       parent=None if parent is None else parent.data, relation_id=relation_id,
                       relation_type=self.relation_types[relation_id] if relation_id else None)


class ScopePathIndex:
    """Read the compact report without the original model or a fresh traversal."""

    def __init__(self, rows):
        self._nodes = {(row['kind'], row['id']): row for row in rows}

    def to_artifact(self, identity):
        """Return the seed-to-subject rows, or no path for a broken chain."""
        key = 'artifact', identity
        seen, chain = set(), []
        while key not in seen:
            row = self._nodes.get(key)
            if row is None:
                return ()
            chain.append(row)
            parent = row['parent']
            if parent is None:
                return tuple(reversed(chain))
            seen.add(key)
            key = parent['kind'], parent['identity']
        return ()


class FindingIndex:
    """Retain canonical gate positions even when reasons repeat across evidence."""

    def __init__(self, gates, profile):
        self.approvals = defaultdict(dict)
        self.relations = defaultdict(dict)
        self.risks = {row['subject_id']: [] for row in gates['risks']['evidence_bindings']}
        self.other = defaultdict(dict)
        approval_ids = set(gates['approval']['subject_ids'])
        supplemental = set(profile['supplemental_blockers']) if profile else set()
        for gate, result in gates.items():
            for position, finding in enumerate(result['findings']):
                subject, reason = finding['subject_id'], finding['reason']
                if gate == 'relations' and finding['relation_ids']:
                    for identity in finding['relation_ids']:
                        self.relations[identity][position] = reason
                elif gate == 'approval' and subject in approval_ids and reason not in supplemental:
                    self.approvals[subject][position] = reason
                elif gate == 'risks' and subject in self.risks:
                    self.risks[subject].append(position)
                else:
                    self.other[gate, subject][position] = reason
