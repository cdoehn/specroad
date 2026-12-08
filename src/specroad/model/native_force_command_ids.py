"""Shared implemented semantic Force command identities, without execution."""
from .authoring_command_ids import COMMANDS as AUTHORING_COMMANDS, PROPOSAL_COMMANDS as PROPOSAL_EDITS
from .plan_command_ids import COMMANDS as PLAN_COMMANDS

PROPOSAL_COMMANDS = (*PROPOSAL_EDITS, 'proposal.review.start', 'proposal.review', 'proposal.apply')
SAVED_COMMANDS = ('merge.apply', 'migrate.apply', 'import.apply')
COMMANDS = (*AUTHORING_COMMANDS, *PLAN_COMMANDS, *PROPOSAL_COMMANDS, *SAVED_COMMANDS)
