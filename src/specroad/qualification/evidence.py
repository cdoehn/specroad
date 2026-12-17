"""Native historical Evidence assessments, not verification or readiness gates."""
from functools import cache

from ..changes._evidence_runs import RecordedRuns
from ..storage.domain_artifact import DomainArtifact
from ..storage.record_artifact import RecordArtifact
from ..verification import VerificationContext
from ..verification._context_contract import prepare_contract
from ..verification._required_keys import same_slot
from ..verification.context import _assess_current, _evidence_hashes
from ..verification.contracts import VerificationContract, VerificationTest
from ._inputs import ProjectInputs
from .errors import require


def evidence_assessments(model):
    """Keep ordered, detached reports for callers that publish their contents."""
    return tuple(_reports(ProjectInputs(model), jobs=1))


def check_evidence(model, *, jobs):
    _check_evidence(ProjectInputs(model), jobs=jobs)


def _check_evidence(inputs, *, jobs):
    """Validation needs every assessment but does not publish this intermediate list."""
    for _ in _reports(inputs, jobs=jobs, publish=False):
        pass


def _read_subjects(documents, state):
    subjects = {}
    for identity, value in state.items():
        kind = value['artifact_type']
        if kind in ('verification', 'test'):
            document = documents[identity]
            reader = VerificationContract if kind == 'verification' else VerificationTest
            subjects[identity] = reader(document.content, path=document.path)
    return subjects


def _reports(inputs, *, jobs, publish=True):
    model, documents, state = inputs.model, inputs.documents, inputs.state
    # Validate even unreferenced test and contract records before partitioning.
    subjects = _read_subjects(documents, state)
    runs = RecordedRuns(state)
    ids = sorted(key for key, value in state.items() if value['artifact_type'] == 'evidence')
    if publish:
        yield from _local_reports(model, documents, state, subjects, runs, ids)
        return
    from ..runtime._validation_activity import phase, confirmed_items
    with phase('evidence', len(ids)):
        if runs.consistent and getattr(model, 'legacy_manifest', None) is None:
            from ..validation._inventory import current_inventory
            active = current_inventory()
            if active is not None and active.reuse is not None:
                from ._evidence_reuse import check_remaining
                if check_remaining(active, inputs, subjects, runs, ids, jobs):
                    return
        if (jobs > 1 and len(ids) > 1 and runs.consistent
                and getattr(model, 'legacy_manifest', None) is None):
            from ._evidence_jobs import check_partitions
            if check_partitions(documents, state, ids, jobs):
                return
        # History, conflicting runs and any unsuccessful worker attempt use the
        # original global order. A later partition cannot decide the first error.
        yield from _local_reports(model, documents, state, subjects, runs,
                                  confirmed_items('evidence', ids), publish=False)


def _matching_contracts(value, subjects, order, prepare):
    run = value['run_context']
    if run is None:
        return
    recorded = {row['artifact_id'] for row in value['subjects']}
    for key in sorted(recorded.intersection(order), key=order.__getitem__):
        contract = subjects[key]
        data, _ = prepare(contract)
        if any(same_slot(slot, run) for slot in data['evidence_slots']):
            yield contract, data


def _local_reports(model, documents, state, subjects, runs, ids, *, publish=True):
    from ..migration.model_inputs import is_original

    # Frozen VerificationContract values compare by exact source bytes and path.
    # Neither the cache nor its mutable projections escape this snapshot.
    prepare = cache(prepare_contract)
    order = {key: i for i, (key, subject) in enumerate(subjects.items())
             if type(subject) is VerificationContract}
    contexts = {}

    def subject_context(subject_id):
        if subject_id not in contexts:
            if subject_id in subjects:
                subject = subjects[subject_id]
            else:
                document = documents[subject_id]
                subject = DomainArtifact(document.content, path=document.path)
            contexts[subject_id] = VerificationContext(subject, configuration=None)
        return contexts[subject_id]

    for identity in ids:
        value, document = state[identity], documents[identity]
        if is_original(model, document):
            from ..migration.history import historical_evidence_assessment
            original = model.legacy_manifest.artifact(document.path, document.content,
                                                       expected_type='evidence')
            for entry in value['subjects']:
                context = subject_context(entry['artifact_id'])
                yield historical_evidence_assessment(context, original, model.legacy_manifest)
            continue
        record = RecordArtifact(document.content, expected_type='evidence', path=document.path)
        require(value.get('configuration_policy') in ('bound', 'independent') and 'configuration_hash' in value,
                'restore_evidence_configuration_provider_required', path=document.path)
        runs.check(value)
        observed = record.data
        # Delay hashing until the first complete assessment, preserving the
        # original error order. This pair belongs only to the current source.
        @cache
        def hashes():
            return _evidence_hashes(record, observed)

        candidates = None
        for entry in value['subjects']:
            subject_id = entry['artifact_id']
            require(subject_id in documents, 'restore_evidence_subject_missing', path=document.path)
            context = subject_context(subject_id)
            if value['configuration_policy'] == 'bound':
                result = _assess_current(context, record, observed, None, prepare, hashes=hashes)
                yield result.data if publish else observed['id']
                continue
            if candidates is None:
                candidates = tuple(_matching_contracts(value, subjects, order, prepare))
            contracts = [contract for contract, data in candidates
                         if subject_id == data['id'] or subject_id in data['subjects']
                         or any(slot['test_id'] == subject_id for slot in data['evidence_slots'])]
            require(contracts, 'restore_evidence_contract_required', path=document.path)
            for contract in contracts:
                result = _assess_current(context, record, observed, contract, prepare, hashes=hashes)
                yield result.data if publish else observed['id']
