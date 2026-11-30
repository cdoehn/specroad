"""Explicit versioned mappings for complete, original Markdown plan carriers."""
from ..mappings import ExchangeMapping
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from ..model.plan_schemas import plan_schema
from ..model.versions import PLAN_TYPES

PROFILE = 'plan-exchange-v1'


def plan_exchange_mapping(source_format):
    if source_format not in ('csv', 'ndjson', 'reqif'):
        raise ModelError('plan_exchange_format_unsupported')
    return ExchangeMapping(jcs(dict(schema_version='0.2.0',
        mapping_format_version='exchange-mapping-v1',
        mapping_id='specroad:plan-exchange-' + source_format, mapping_version='1.0.0',
        source_format=source_format,
        types=[dict(external_type=kind, artifact_type=kind) for kind in sorted(PLAN_TYPES)],
        fields=[dict(external_type=kind, external_field=name, target_field=name, value_map=None)
                for kind in sorted(PLAN_TYPES) for name in sorted(plan_schema(kind)['properties'])
                if name != 'artifact_type'],
        relations=[], hierarchies=[], extensions={'specroad.plan_exchange': PROFILE})))


def is_plan_mapping(mapping):
    marker = mapping.data.get('extensions', {}).get('specroad.plan_exchange')
    if marker is None:
        return False
    expected = plan_exchange_mapping(mapping.data['source_format'])
    if marker != PROFILE or mapping.sha256 != expected.sha256:
        raise ModelError('plan_exchange_mapping_mismatch')
    return True
