"""Current editable Core resource schema version; historical versions stay separate."""

from .._metadata import (
    MODEL_SCHEMA_VERSION as SCHEMA_VERSION,
    PLAN_SCHEMA_VERSION,
    SUPPORTED_SCHEMA_VERSIONS as PROJECT_SCHEMA_VERSIONS,
)

# Capability versions are independent of existing artifact original formats.
PLAN_TYPES = frozenset({"implementation_plan", "plan_entry"})
