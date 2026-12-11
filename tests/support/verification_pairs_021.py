"""Frozen 0.2.1 per-pair oracle for pass-level equivalence on small models."""
from specroad.changes.target_model import TargetModel, _default_scope
from specroad.graph.references import RelationReferences
from specroad.migration.model_inputs import records as model_records
from specroad.model.domain_schemas import DOMAIN_TYPES
from specroad.model.errors import ModelError
from specroad.model.canonical import canonical_json_sha256
from specroad.storage.domain_artifact import DomainArtifact
from specroad.storage.record_artifact import RecordArtifact
from specroad.verification._projection import record_binding, required_checks
from specroad.verification.contracts import VerificationContract, VerificationTest, _resolved


def contract_sources(model, subject_id, target_id, *, target_field):
    """Keep each public entrypoint's argument names and diagnostic order."""
    if type(model) is not TargetModel:
        raise ModelError('verification_target_model_required')
    arguments = (('subject_id', subject_id), (target_field, target_id))
    for field, value in arguments:
        if type(value) is not str:
            raise ModelError('artifact_id_required', pointer='/' + field)
    model = model.snapshot()
    records = model_records(model)
    index = {record.identity.id: record for record in records}
    for field, value in arguments:
        if value not in index:
            raise ModelError('verification_artifact_not_found', pointer='/' + field)
    return model, records, index, index[subject_id], index[target_id]


def verified_by_edges(records, source, target_id):
    """Validate subject fields and native references before selecting the edge."""
    reader = DomainArtifact if source.identity.artifact_type in DOMAIN_TYPES else RecordArtifact
    reader(source.source_bytes, path=source.path)
    RelationReferences(records)
    edges = [(position, relation) for position, relation in enumerate(source.relations)
             if relation.type == 'verified_by' and relation.target == target_id]
    if not edges:
        raise ModelError('verification_relation_required', path=source.path, pointer='/relations')
    return edges


def resolution_data(model, source, contract, edges, tests, checks, *,
                    validation_scope, implicit_contract=None):
    """Project already checked inputs; no additional validation or authority."""
    descriptor = _default_scope()
    data = {'format_version': 'verification-contract-v1', 'project_id': model.binding.project_id,
            'scope_descriptor': descriptor,
            'model_root_sha256': model.manifest(model.artifacts, descriptor).sha256,
            'input_sha256': model._sources_sha256,
            'validation_scope': validation_scope,
            'subject': record_binding(source.source_bytes, source.path), 'contract': contract,
            'relations': [{'relation_id': relation.identity.id,
                           'pointer': '/relations/' + str(position),
                           'record': relation.data,
                           'record_sha256': canonical_json_sha256(relation.data)}
                          for position, relation in edges],
            'tests': tests, 'required_checks': checks,
            'project_files_verified': False, 'full_validation_passed': False,
            'project_required_checks_complete': False, 'configuration_applicability_evaluated': False,
            'evidence_evaluated': False, 'test_code_executed': False,
            'write_authorized': False, 'approval_granted': False}
    if implicit_contract is not None:
        data['implicit_contract'] = implicit_contract
    return data


def resolve_verification_contract(model, subject_id, contract_id):
    """Resolve every declared slot for an actual verified_by edge.

This first explicit-contract API rejects direct test targets. It does not infer
an implicit contract, choose a subset of slots or execute referenced code. The
supplied model is snapshotted and native relation identity/type checks apply.
"""
    model, records, index, source, target = contract_sources(
        model, subject_id, contract_id, target_field='contract_id')
    contract = VerificationContract(target.source_bytes, path=target.path)
    edges = verified_by_edges(records, source, contract_id)
    value = contract.data
    if subject_id not in value['subjects']:
        raise ModelError('verification_subject_not_declared', path=target.path, pointer='/subjects')
    for position, declared in enumerate(value['subjects']):
        if declared not in index:
            raise ModelError('verification_subject_not_found', path=target.path,
                             pointer='/subjects/' + str(position))
    tests = {}
    for position, slot in enumerate(value['evidence_slots']):
        test_id = slot['test_id']
        if test_id is None or test_id in tests:
            continue
        if test_id not in index:
            raise ModelError('verification_test_not_found', path=target.path,
                             pointer='/evidence_slots/' + str(position) + '/test_id')
        test = index[test_id]
        tests[test_id] = VerificationTest(test.source_bytes, path=test.path).binding
    checks = required_checks(subject_id, contract_id, value['evidence_slots'])
    return _resolved(resolution_data(model, source, contract.binding, edges,
        [tests[key] for key in sorted(tests)], checks,
        validation_scope='supplied_model_explicit_subject_contract'))


def resolve_verification_target(model, subject_id, target_id):
    """Bind all required checks of one actual verified_by target.

Explicit Verification targets retain the existing explicit-contract API result.
A direct Test target uses its own ID as contract_id and test_id and contributes
exactly the overall slot. A lookup never uses titles, paths or external IDs in
place of the relation's actual artifact identity.
"""
    model, records, _, source, target = contract_sources(
        model, subject_id, target_id, target_field='target_id')
    if target.identity.artifact_type == 'verification':
        return resolve_verification_contract(model, subject_id, target_id)
    if target.identity.artifact_type != 'test':
        raise ModelError('verification_or_test_target_required', path=target.path, pointer='/target_id')
    test = VerificationTest(target.source_bytes, path=target.path)
    edges = verified_by_edges(records, source, target_id)
    implicit = {'contract_id': target_id, 'test_id': target_id, 'dimensions': ['overall'],
                'evidence_slots': [{'check_id': 'overall', 'test_id': target_id, 'dimension': 'overall'}]}
    checks = required_checks(subject_id, target_id, implicit['evidence_slots'])
    return _resolved(resolution_data(model, source, test.binding, edges, [test.binding], checks,
        validation_scope='supplied_model_implicit_test_contract', implicit_contract=implicit))
