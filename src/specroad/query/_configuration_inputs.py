"""Owned original sources for configured selection and both sorting paths."""
from ..graph.relations import SourceRelations
from ..model.errors import ModelError


def configured_sources(records, configuration_id):
    if configuration_id is None:
        return records
    from ..configurations.evaluation import ConfigurationEvaluationError
    try:
        if any(type(record) is not SourceRelations for record in records):
            raise ModelError('configuration_source_required')
        from ..graph.plan_sources import projection_records
        plans = [r for r in records if r.identity.artifact_type in ('implementation_plan', 'plan_entry')]
        return tuple(SourceRelations(r.source_bytes, path=r.path) for r in records if r not in plans) + projection_records(
            [r.data for r in plans], {r.identity.id:r.path for r in plans},
            {r.identity.id:getattr(r, 'carrier_sha256', None) for r in plans})
    except ModelError as error:
        raise ConfigurationEvaluationError(error) from error
