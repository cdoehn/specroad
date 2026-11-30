"""One native original-carrier decoder for archive inputs and recorded rows."""
from ..graph.plan_sources import resource as plan_resource
from ..model.errors import ModelError
from ..storage.plan_markdown import parse_plan


def plan_object(raw, path, binding):
    source = parse_plan(raw, path=path)
    return source, plan_resource(source, binding)


def archived_plan(row, raw, binding):
    path = row['source_path']
    source, resource = plan_object(raw, path, binding)
    expected = {k: v for k, v in resource.data.items() if k != 'kind'}
    expected.update(role='plan_source', source_path=path,
        object_path=row['object_path'], media_type='text/markdown')
    if row != expected:
        raise ModelError('baseline_plan_manifest_binding_mismatch', path=path)
    return source
