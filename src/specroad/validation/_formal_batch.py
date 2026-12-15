"""Share invariant inputs of formal requirement checks within one native model.

Only maturity changes in a hypothetical approval. IDs, relation identities,
endpoints, hierarchy edges and all other artifacts remain exactly as loaded.
"""
from collections import defaultdict
from dataclasses import dataclass
from types import SimpleNamespace

from ..graph.hierarchies import validate_hierarchies
from ..graph.indices import RelationIndex
from ..graph.references import RelationReferences
from ..graph.relation_obligations import RelationObligations, _profile_rules, _source_checks
from ..graph.relations import SourceRelations
from ..graph.symmetry import require_canonical_relations
from ..model.canonical import canonical_json_bytes
from ..model.domain_schemas import validate_domain_fields
from ..model.errors import ModelError
from ..profiles.composition_values import EffectiveProfile
from ..storage.json_syntax import parse_json_object
from ._approval_formal import (_field_issues, _linked_issues, _obligation_issues,
                               _quality_issues, _source_issue)
from ._inventory import current_inventory
from ._phase_jobs import confirmation, observe, worker_count
from .approval import formal_requirement_findings

_MIN_CANDIDATES = 32


@dataclass(frozen=True)
class ResolvedInputs:
    """Local products of the preceding validation stages, never caller data."""
    adjacency: RelationIndex
    obligations: RelationObligations
    rules: tuple
    bindings: list


def _projection(record, candidate):
    if candidate['maturity'] == 'approved':
        # Field and literal readers see the same canonical view as _formal.
        return parse_json_object(canonical_json_bytes(candidate))
    value = dict(candidate, maturity='approved')
    validate_domain_fields(value)
    return SourceRelations(canonical_json_bytes(value), path=record.path).data


def inspect_candidates(common, batch):
    """Workers never see service providers, human reviews or other candidates."""
    profile = (None if common is None else
               EffectiveProfile._create(parse_json_object(common[0].encode()), common[1]))
    rows = []
    for item in batch:
        identity, path, raw, mode, quality, _ = item
        record = SourceRelations(raw.encode(), path=path)
        candidate = record.data
        required = 'in_review' if mode == 'transition' else 'approved'
        if (record.identity.id != identity or record.identity.artifact_type != 'requirement'
                or candidate['maturity'] != required):
            raise ValueError('candidate input mismatch')
        context = SimpleNamespace(requirement_id=identity, profile=profile,
                                  _fields={'quality_fields': quality})
        try:
            projected = _projection(record, candidate)
            issues = _field_issues(context, candidate, projected)
            issues.extend(_quality_issues(context, candidate))
        except ModelError:
            rows.append(confirmation(item, 'repeat'))
        else:
            rows.append(confirmation(item, 'repeat' if issues else 'clean'))
    return rows


class _FormalBatch:
    def __init__(self, records, profile, adjacency, obligations, rules):
        self.records = {r.identity.id: r for r in records}
        self.targets = {}
        self.profile = profile
        self.adjacency = adjacency
        self.rules = rules
        self.stored = None
        if obligations is not None:
            self.stored = defaultdict(list)
            for check in obligations.checks:
                self.stored[check.artifact_id].append(check)

    def _target(self, record):
        if record.identity.id not in self.targets:
            self.targets[record.identity.id] = record.data
        return self.targets[record.identity.id]

    def observations(self, contexts):
        active = current_inventory()
        if active is None:
            return None
        workers = worker_count(active.jobs, len(contexts), _MIN_CANDIDATES)
        if workers < 2:
            return None
        common = (None if self.profile is None else
                  [self.profile.canonical_bytes.decode(), self.profile.selection_source])
        items = []
        for context in contexts:
            record = self.records[context.requirement_id]
            fields = context._fields
            items.append((context.requirement_id, record.path, record.source_bytes.decode(),
                          fields['mode'], fields['quality_fields'], context.input_sha256))
        return observe('formal', common, items, workers, lambda item: len(item[2]))

    def findings(self, context, candidate, observations=None):
        identity = context.requirement_id
        record = self.records[identity]
        required = 'in_review' if context._fields['mode'] == 'transition' else 'approved'
        if candidate['maturity'] != required:
            return formal_requirement_findings(context)
        local = observations is None or observations[identity] != 'clean'
        try:
            value = _projection(record, candidate) if local else candidate
        except ModelError as error:
            # Only this source changed. Match the serial per-document boundary
            # before emitting graph or profile findings for this candidate.
            return [_source_issue(context, error, record.path)]
        try:
            if required == 'approved' and self.stored is not None:
                checks = self.stored[identity]
            else:
                checks = sorted(_source_checks(self.adjacency, record, self.rules, maturity='approved'),
                                key=lambda check: check.rule_id)
            issues = _obligation_issues(context, checks)
            if local:
                issues.extend(_field_issues(context, candidate, value))
            issues.extend(_linked_issues(context, candidate, value, self.records, self._target))
            if local:
                issues.extend(_quality_issues(context, candidate))
            return issues
        except ModelError as error:
            # A bad field projection replaces earlier findings, as in approval.py.
            return [_source_issue(context, error, error.path)]


def prepare(documents, records, profile, *, resolved=None):
    """Own only the native JSON scope used by the original approval service.

    In validation the caller has just checked the schema of every record.
    Earlier qualification must establish that fact itself. Plan projections
    are not physical approval documents, so their graph cannot be borrowed.
    """
    native = tuple(r for r in records if r.validation_scope == 'relation_fields_only')
    if (len(native) != len(documents) or {r.path: r.source_bytes for r in native}
            != {d.path: d.content for d in documents}):
        return None
    try:
        if resolved is None:
            from ._model_checks import check_document
            active = current_inventory()
            by_path = {r.path: r for r in native}
            for document in documents:
                record = by_path[document.path]
                if active is None or not active.schema_checked(record):
                    check_document(document, record.data)
        if resolved is not None and len(native) == len(records):
            return _FormalBatch(native, profile, resolved.adjacency, resolved.obligations, resolved.rules)
        references = RelationReferences(native)
        require_canonical_relations(references)
        validate_hierarchies(references)
        rules = (() if profile is None else _profile_rules(profile.minimum_relation_rules()))
        return _FormalBatch(native, profile, RelationIndex(references), None, rules)
    except ModelError:
        # A damaged model must still produce the original per-source findings.
        return None
