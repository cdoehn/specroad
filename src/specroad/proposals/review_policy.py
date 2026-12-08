"""Proposal-only review policy resolved from the original project configuration."""
from dataclasses import dataclass

from .errors import require


@dataclass(frozen=True)
class ReviewPolicy:
    mode: str
    minimum_human: int

    @classmethod
    def from_configuration(cls, configuration):
        data = configuration.data['validation_policy']
        mode = data.get('proposal_reviewers', 'human_only')
        floor = int(mode == 'human_only')
        return cls(mode, max(floor, data.get('minimum_human_proposal_approvals', floor)))

    def permits(self, actor, creator):
        kind = actor['actor_type']
        if kind != 'ai':
            return kind == 'human'
        if self.mode == 'human_or_independent_ai':
            return creator is not None and actor != creator
        return self.mode == 'human_or_ai'

    def check(self, actor, creator):
        require(self.permits(actor, creator),
                'human_review_required' if self.mode == 'human_only' else 'proposal_reviewer_not_allowed',
                exit_code=7)


def quorum_met(human_count, ai_count, minimum_human):
    return human_count >= minimum_human and human_count + ai_count >= 1


def pending_review(configuration):
    return dict(current_approval=False,
                human_decision_required=ReviewPolicy.from_configuration(configuration).minimum_human > 0)
