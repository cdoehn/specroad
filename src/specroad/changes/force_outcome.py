"""Detached Force result contracts; no filesystem effects or authority."""
from ..force import operations_hash


def _outcome(plan, report, force, *, dry_run=False, completion=None, replayed=False, command_id='change.apply', impact=None):
    from .plan_impact import completion_impacts
    impact = completion_impacts(completion) if impact is None else impact
    data = plan.data
    state = 'not_committed' if completion is None else 'committed'
    return {**impact, 'format_version': 'force-authoring-execution-v1', 'command_id': command_id,
        'status': 'forced' if force['used'] else 'success', 'exit_code': 0,
        'dry_run': dry_run, 'write_state': state, 'replayed': replayed, 'complete': True,
        'plan_sha256': plan.sha256, 'operations_sha256': operations_hash(data),
        'target_model_root_sha256': report['model_root_sha256'], 'validation_status': report['validation_status'],
        'force': force, 'report': report, 'diagnostics': report['diagnostics'],
        'completion': None if completion is None else completion.data, 'approval_granted': False,
        'audit': {'format_version': 'force-authoring-audit-v1', 'plan': data,
            'force': force, 'operations_sha256': operations_hash(data), 'write_state': state,
            'dry_run': dry_run, 'replayed': replayed, 'validation_status': report['validation_status'],
            'target_inventory': report['inventory'], 'approval_granted': False}}
