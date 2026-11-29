"""Add original Plan carrier deltas to the existing semantic comparison result."""
from hashlib import sha256
from ..model.paths import classify_path, PathClass
from ..model.canonical import canonical_json_sha256


def bind_plan_sources(compared, before, after):

    def plan_sources(snapshot):
        from ..storage.plan_markdown import parse_plan
        result = {}
        for path, raw in snapshot.resources:
            if classify_path(path, snapshot.configuration) is PathClass.PLAN:
                identity = parse_plan(raw, path=path).projections[0].data['id']
                result[identity] = {'path': path, 'byte_sha256': sha256(raw).hexdigest(), 'size': len(raw)}
        return result
    left, right = plan_sources(before), plan_sources(after)
    if not left and not right:
        return compared
    rows = [{'plan_id': identifier, 'before': left.get(identifier), 'after': right.get(identifier),
             'changed': left.get(identifier) != right.get(identifier)} for identifier in sorted(left.keys() | right.keys())]
    data = compared.data
    data['input_sha256'] = canonical_json_sha256({'semantic_input_sha256': data['input_sha256'], 'plan_sources': rows})
    data['plan_sources'] = rows
    if any(row['changed'] for row in rows):
        data['changed'] = True
        data['categories'] = sorted(set(data['categories']) | {'plan_source_changed'})
    from ..graph.comparison_values import ComparisonResult
    return ComparisonResult(data)
