"""Explicit native host inputs for project qualification. Providers supply
typed original inputs, never success gates, persisted authority or a registry."""
from dataclasses import dataclass, field
from typing import Callable

from ..model.errors import ModelError
from ..validation.approval_values import (
    ApprovalContext, ApprovalPrerequisite, HumanRequirementReview, ReviewVerifier,
)


@dataclass(frozen=True)
class RequirementReviewInputs:
    context: ApprovalContext
    review: HumanRequirementReview
    verifier: ReviewVerifier
    prerequisites: tuple

    def __post_init__(self):
        if (type(self.context) is not ApprovalContext
                or type(self.review) is not HumanRequirementReview
                or type(self.verifier) is not ReviewVerifier
                or type(self.prerequisites) is not tuple
                or any(type(p) is not ApprovalPrerequisite for p in self.prerequisites)):
            raise ModelError('restore_native_approval_inputs_required')


@dataclass(frozen=True)
class QualificationServices:
    """Current invocation's trusted native input providers, never success gates.

    requirement_review(model, id) returns RequirementReviewInputs, task_done
    returns native TaskImplementation values, and code_source(model, record)
    returns an explicit native ProjectBoundary or GitObjectSource. No provider
    result or external verifier observation is cached by this adapter.
    release_profiles(target) supplies (ProfileReview originals, ReviewVerifier)
    for an explicit profiled policy. The verifier checks the role on this target.
    external_runs(request) looks up a live ExternalRunGrant in the host's own
    protected release inventory, independently of any claimant-supplied file.
    relation_reviewer checks the complete displayed snapshot and the exact
    human claim against independent live host evidence at each publication gate.
    """
    requirement_review: Callable | None = field(default=None, repr=False)
    task_done: Callable | None = field(default=None, repr=False)
    code_source: Callable | None = field(default=None, repr=False)
    source_content: Callable | None = field(default=None, repr=False)
    proposal_inputs: Callable | None = field(default=None, repr=False)
    release_blockers: Callable | None = field(default=None, repr=False)
    release_profiles: Callable | None = field(default=None, repr=False)
    external_runs: Callable | None = field(default=None, repr=False)
    relation_reviewer: ReviewVerifier | None = field(default=None, repr=False)

    def __post_init__(self):
        if self.relation_reviewer is not None and type(self.relation_reviewer) is not ReviewVerifier:
            raise ModelError('review_set_verifier_required')
        if any(value is not None and not callable(value) for value in
               (self.requirement_review, self.task_done, self.code_source, self.source_content,
                self.proposal_inputs, self.release_blockers, self.release_profiles, self.external_runs)):
            raise ModelError('restore_native_services_required')


def native_services(value):
    if value is not None and type(value) is not QualificationServices:
        raise ModelError('restore_native_services_required')
    return QualificationServices() if value is None else value
