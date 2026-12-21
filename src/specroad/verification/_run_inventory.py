"""One private set of native records for selection, freshness and replacements."""
from functools import cached_property

from ..model.errors import ModelError
from ..storage.json_syntax import parse_json_object
from ..storage.record_artifact import RecordArtifact
from .evaluation import VerificationEvaluationError


class RunInputs:
    """Own one model snapshot. Only the admission path supplies detached evidence."""

    def __init__(self, model, *, additional=()):
        self.model = model
        self._additional = additional

    @classmethod
    def from_model(cls, model):
        from ..changes.target_model import TargetModel
        if type(model) is not TargetModel:
            raise ModelError('verification_target_model_required')
        return cls(model.snapshot())

    @cached_property
    def inventory(self):
        # Resolve scope and coverage before interpreting any run history.
        return RunInventory(self.model.documents, self._additional)


class RunInventory:
    """Keep original subject documents separate from the complete evidence set."""

    def __init__(self, documents, additional=()):
        from ..changes._evidence_runs import RecordedRuns

        self.documents = {}
        evidence = list(additional)
        for document in documents:
            value = parse_json_object(document.content)
            if value['artifact_type'] != 'evidence':
                # Retain only the document reference and type for other artifacts.
                self.documents[value['id']] = document, value['artifact_type']
                continue
            record = RecordArtifact(document.content, expected_type='evidence', path=document.path)
            run = value['run_context']
            if run is not None:
                namespace, separator, local = run['run_id'].partition(':')
                if (not separator or not namespace.strip() or not local.strip()
                        or run['run_id'] != run['run_id'].strip()):
                    raise VerificationEvaluationError('namespaced_evidence_run_id_required',
                        path=document.path, pointer='/run_context/run_id')
            evidence.append((record, value))

        # The model and admission boundaries have checked identity collisions.
        # History and diagnostics cover even historical and unselected records.
        evidence.sort(key=lambda pair: pair[0].id.encode('utf-8'))
        history = RecordedRuns({record.id: value for record, value in evidence})
        for _, value in evidence:
            history.check(value)
        self.evidence = {record.id: (record, value) for record, value in evidence}
