"""Read current stored bindings, with the same complete original-byte guard."""
from ..graph.plan_impact import plan_impacts
from ..model.errors import ModelError
from ..storage.project import ProjectSource
from ._plan_observation import observe_plan


def read_plan_impacts(root, target):
    return _read_plan_impacts(ProjectSource(root),target)


def _read_plan_impacts(source, target):
    def evaluate(values, records):
        selected = [v for v in values if v['id']==target]
        if len(selected)!=1 or selected[0]['artifact_type'] not in ('requirement','implementation_plan','plan_entry'):
            raise ModelError('plan_impact_target_missing_or_ambiguous')
        kind = selected[0]['artifact_type']
        report = plan_impacts(values, after_records=records)
        report['plan_impacts'] = [row for row in report['plan_impacts'] if
            row['requirement_id' if kind=='requirement' else 'plan_id' if kind=='implementation_plan' else 'entry_id']==target]
        report['plan_impact']['target'] = target
        return report
    return observe_plan(source,evaluate,validation_scope='current_project_plan_impact',with_records=True)
