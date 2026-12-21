"""Live group authentication in addition to the native whole-target checks."""
from dataclasses import dataclass

from ..model.canonical import canonical_json_bytes, canonical_json_sha256
from ..storage.json_syntax import parse_json_object
from ..validation import ModelGate, ReviewVerifier
from ._review_confirmation import authenticate, from_operations, inspect_claim
from ._review_outcome_gates import WITHDRAWAL_GATE, outcome_findings
from .target_values import TargetError


@dataclass(frozen=True)
class _ReviewSetCheck:
    model: object
    binding: bytes
    verifier: ReviewVerifier

    def __call__(self, context):
        binding = parse_json_object(self.binding)
        operations = binding['operations']
        claim = from_operations(operations, binding['actor'])
        selection, _ = inspect_claim(self.model, claim)
        marker = authenticate(self.verifier, selection, claim)
        if marker != operations[0]['review_set']:
            raise TargetError('review_set_verifier_changed')
        # The independent saved-plan fold checks each record against its
        # original endpoints. No other edit (including a withdrawal) is allowed.
        expected = {value['id']: value for value in self.model.artifacts}
        for op in operations:
            expected[op['record']['id']] = op['record']
        actual = {key: context.artifact(key) for key in context.all_ids}
        if canonical_json_sha256(expected) != canonical_json_sha256(actual):
            raise TargetError('review_target_mismatch')
        return context.result(outcome_findings(self.model, list(expected.values())))


def _binding(model, operations, actor, planned_at):
    return dict(model_sources_sha256=model._sources_sha256, operations=operations,
                actor=actor, planned_at=planned_at)


def set_gate(model, operations, actor, planned_at, verifier):
    owned = model.snapshot()
    binding = _binding(owned, operations, actor, planned_at)
    check = _ReviewSetCheck(owned, canonical_json_bytes(binding), verifier)
    return ModelGate(WITHDRAWAL_GATE, 'bound-review-set-v1',
                     lambda context: context.all_model_dependencies(), check,
                     canonical_json_sha256(binding))


def require_set_gate(gates, value, model, policy):
    checks = [gate.check for gate in gates
              if type(gate) is ModelGate and gate.gate_id == WITHDRAWAL_GATE]
    binding = _binding(model, value['operations'], value['actor'], value['planned_at'])
    if (policy.command_id != 'relation.review' or len(checks) != 1
            or type(checks[0]) is not _ReviewSetCheck
            or checks[0].binding != canonical_json_bytes(binding)):
        raise TargetError('review_set_live_gate_required')
