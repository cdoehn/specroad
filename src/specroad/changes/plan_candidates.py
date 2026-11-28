"""Native Markdown fold for the common target and saved-Proposal pipelines."""
from dataclasses import dataclass
from ..model.canonical import canonical_json_sha256
from ..srx._json_values import JsonSnapshot
from .metadata_values import MetadataArtifact
from .target_values import TargetError
from .target_model import TargetModel
from .plan_source_operation import recompile, sources


def mode(operations):
    from .plan_program import outer_apply
    return any(op['op'] == 'plan_edit' for op in operations) and not outer_apply(operations)


@dataclass(frozen=True)
class PlanCandidates:
    target_model: TargetModel
    candidates: tuple
    decisions: tuple = ()
    previously_approved_ids: tuple = ()
    metadata_applied: bool = True

    @property
    def artifacts(self):
        return self.target_model.artifacts


def rebuild(model, plan_sources, *, documents=None, resource_files=None):
    return TargetModel(model.configuration_bytes, model.binding,
        model.documents if documents is None else documents,
        profile=model.profile, resource_files=model.resource_files if resource_files is None else resource_files,
        attachments=model.attachment_descriptors, language_packages=model.language_packages,
        plan_sources=plan_sources, force_provenance=model.force_provenance, **model.reservations)


def _single(model, operations, *, metadata_policy_version, actor, planned_at, preconditions, final_checks=True):
    if metadata_policy_version != 'change-metadata-v1' or len(operations) != 1 or operations[0]['op'] != 'plan_edit':
        raise TargetError('plan_source_specialist_sequence_required')
    op = operations[0]
    before = {s.path: s.source_bytes for s in sources(op, 'before')}
    if before != {s.path: s.source_bytes for s in model.plan_sources}:
        raise TargetError('plan_source_inventory_changed')
    if op['intent']['command_id']=='plan.rebind':
        from ..authoring.plan_rebind import targets
        if targets(model.artifacts,op['intent']) != op['intent'].get('rebind_targets'):
            error = TargetError('plan_rebind_requirement_changed')
            error.exit_code = 6
            raise error
    target_sources, values = recompile(op, actor=actor, planned_at=planned_at,
                                      id_prefix=model.configuration.id_prefix)
    old = {v['id']: v for v in model.artifacts}
    new = {p.data['id']: p.data for s in target_sources for p in s.projections}
    prior_plans = {v.data['id'] for source in model.plan_sources for v in source.projections}
    for value in values:
        prior = old.get(value['id'])
        if value['id'] not in prior_plans and (value['id'] in old or value['id'] in model.reserved_artifact_ids or value['id'] in model.previously_approved_ids):
            raise TargetError('plan_identity_reserved')
    removed = set(v['id'] for s in model.plan_sources for v in (p.data for p in s.projections)) - set(new)
    for identity in removed:
        if old[identity]['maturity'] != 'draft' or identity in model.previously_approved_ids:
            raise TargetError('plan_historical_identity_removal_forbidden')
    from ..migration.model_inputs import records
    from ..graph.plan_sources import records as plan_records
    ordinary_relations = {e.identity.id for r in records(model) if r.identity.id not in prior_plans for e in r.relations}
    old_relations = {e.identity.id for r in plan_records(model.plan_sources) for e in r.relations}
    new_relations = [e.identity.id for r in plan_records(target_sources) for e in r.relations]
    if (len(new_relations) != len(set(new_relations)) or
            set(new_relations) & ordinary_relations or
            (set(new_relations) - old_relations) & set(model.reserved_relation_ids)):
        raise TargetError('plan_relation_identity_reserved')
    incoming = []
    remaining_records = tuple(r for r in records(model)
        if r.data['artifact_type'] not in ('implementation_plan','plan_entry')) + plan_records(target_sources)
    for record in remaining_records:
        for edge in record.relations:
            if edge.target in removed:
                incoming.append({'source_id':record.identity.id,'target_id':edge.target,'relation_id':edge.identity.id})
        for claim in record.data.get('coverage_claims', []):
            for ref in claim['contributors']:
                if ref['entry_id'] in removed or ref['plan_id'] in removed:
                    incoming.append({'source_id':record.identity.id,'target_id':ref['entry_id'],'claim_id':claim['claim_id']})
    if incoming and final_checks:
        error = TargetError('plan_remove_open_impact')
        from ..model.canonical import canonical_json_bytes
        error.impact = sorted(incoming, key=canonical_json_bytes)
        raise error
    target = rebuild(model, target_sources)
    candidates = tuple(MetadataArtifact(v['id'], JsonSnapshot(v, rule_id='plan-authoring'),
        None if v['id'] not in old else canonical_json_sha256(old[v['id']]),
        canonical_json_sha256(v), (0,), 'created' if v['id'] not in old else 'changed') for v in values)
    return PlanCandidates(target, candidates)


def prepare(model, operations, *, metadata_policy_version, actor, planned_at, preconditions):
    from dataclasses import replace
    from .plan_program import selected, compile_sources, values, files
    from .lifecycle import prepare_change_lifecycle
    from ..model.canonical import canonical_json_bytes as jcs
    from ..model.paths import artifact_path
    from ..validation import ModelDocument
    rows = selected(operations)
    if not rows or metadata_policy_version != 'change-metadata-v1':
        raise TargetError('plan_source_specialist_sequence_required')
    initial,target_sources,owners = compile_sources(operations,actor=actor,
        planned_at=planned_at,id_prefix=model.configuration.id_prefix)
    if files(initial) != files(model.plan_sources):
        raise TargetError('plan_source_inventory_changed')
    ordinary = [(i,op) for i,op in enumerate(operations) if op['op'] != 'plan_edit']
    folded = prepare_change_lifecycle(model.artifacts,[op for _,op in ordinary],
        metadata_policy_version=metadata_policy_version, actor=actor, planned_at=planned_at,
        preconditions=preconditions,source_files=model.source_files,**model.reservations)
    if any(c.data['artifact_type'] in ('implementation_plan','plan_entry') for c in folded.candidates):
        raise TargetError('plan_source_specialist_sequence_required')
    old_documents = {d.path:d.content for d in model.documents}
    documents = []
    for v in folded.artifacts:
        if v['artifact_type'] in ('implementation_plan','plan_entry'):
            continue
        path=artifact_path(v['artifact_type'],v['id'],model.configuration.id_prefix)
        from ..storage.json_syntax import parse_json_object
        raw=old_documents.get(path)
        documents.append(ModelDocument(path,raw if raw is not None and parse_json_object(raw)==v else jcs(v)))
    current = rebuild(model,initial,documents=tuple(documents))
    for op in rows:
        step = _single(current,[op],metadata_policy_version=metadata_policy_version,
            actor=actor,planned_at=planned_at,preconditions=(),final_checks=False)
        from ..authoring._plan_checks import _check_command
        if op['intent']['command_id'] == 'plan.entry.check':
            _check_command(current,step.target_model,op)
        current = step.target_model
    target = rebuild(current,target_sources)
    from ..graph.plan_sources import records as plan_records
    initial_relations={e.identity.id for r in plan_records(initial) for e in r.relations}
    final_relations=[e.identity.id for r in plan_records(target_sources) for e in r.relations]
    if (len(final_relations)!=len(set(final_relations)) or
            (set(final_relations)-initial_relations) & set(model.reserved_relation_ids)):
        raise TargetError('plan_relation_identity_reserved')
    from ..migration.model_inputs import records
    from ..model.canonical import canonical_json_bytes
    removed = values(initial).keys() - values(target_sources).keys()
    incoming=[]
    for record in records(target):
        for edge in record.relations:
            if edge.target in removed:
                incoming.append(dict(source_id=record.identity.id,target_id=edge.target,relation_id=edge.identity.id))
        for claim in record.data.get('coverage_claims',[]):
            for ref in claim['contributors']:
                if ref['entry_id'] in removed or ref['plan_id'] in removed:
                    incoming.append(dict(source_id=record.identity.id,target_id=ref['entry_id'],claim_id=claim['claim_id']))
    if incoming:
        error=TargetError('plan_remove_open_impact');error.impact=sorted(incoming,key=canonical_json_bytes)
        raise error
    final=values(target_sources);original=values(initial)
    candidates=[replace(c,operation_indices=tuple(ordinary[i][0] for i in c.operation_indices)) for c in folded.candidates]
    for identity in owners:
        v=final[identity]; prior=original.get(identity)
        candidates.append(MetadataArtifact(identity,JsonSnapshot(v,rule_id='plan-authoring'),
            None if prior is None else canonical_json_sha256(prior),canonical_json_sha256(v),
            tuple(i for i,op in enumerate(operations) if op['op']=='plan_edit' and identity in op['result_ids']),
            'created' if prior is None else 'unchanged' if prior==v else 'changed'))
    return PlanCandidates(target,tuple(sorted(candidates,key=lambda c:c.id)),
        tuple(folded.decisions),tuple(folded.previously_approved_ids))
