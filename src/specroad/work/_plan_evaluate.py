"""Complete native plan evaluation from sealed owned bytes, without live I/O."""
from hashlib import sha256
from ..model.canonical import canonical_json_bytes as jcs
from ..model.configuration import ProjectConfiguration
from ..model.paths import PathClass, classify_path, artifact_path
from ..model.errors import ModelError
from ..storage.json_syntax import parse_json_object
from ..storage.artifact_common import CommonArtifact
from ..graph.relations import SourceRelations
from ..graph.plan_sources import projection_records
from ..cli.results import CommandResult, FailureKind
from ..query._read_errors import read_details


def evaluate(control, files, projections, *, prepare=False):
    configuration = ProjectConfiguration(parse_json_object(files['specroad.json']))
    from ..migration.legacy_manifest import validate_legacy_manifest
    from ..migration.plan_values import MANIFEST_PATH
    legacy=validate_legacy_manifest(files,project_id=configuration.project_id) if MANIFEST_PATH in files else None
    values, records, plans, paths, hashes, carriers = [], [], [], {}, {}, []
    for path in control['model_paths']:
        raw=files[path]
        kind = classify_path(path, configuration)
        if kind is PathClass.PLAN:
            data = projections[path]
            for value in data:
                plans.append(value); paths[value['id']] = path
                hashes[value['id']] = sha256(raw).hexdigest()
            carriers.append(dict(plan_id=data[0]['id'], path=path,
                sha256=sha256(raw).hexdigest(), source=raw.decode('utf-8')))
        elif kind is PathClass.ARTIFACT:
            old = legacy is not None and (path in legacy.protected_paths or parse_json_object(raw).get('schema_version')=='0.1.0')
            artifact = legacy.artifact(path,raw) if old else CommonArtifact(raw, path=path)
            if not old and artifact_path(artifact.artifact_type, artifact.id, configuration.id_prefix) != path:
                raise ModelError('artifact_path_identity_mismatch', path=path)
            record = SourceRelations.from_legacy(artifact) if old else SourceRelations(raw, path=path)
            records.append(record); values.append(record.data)
    records.extend(projection_records(plans, paths=paths, hashes=hashes))
    values.extend(plans)
    command, options = control['command_id'], control['options']
    if command == 'plan.context':
        from ..graph.plan_context import planning_context, prepare_context
        if prepare:
            return prepare_context(records,configuration,control['selection'],
                [dict(path=p,size=len(raw),sha256=sha256(raw).hexdigest()) for p,raw in sorted(files.items()) if p in control['model_paths']],carriers)
        payload = planning_context(records, configuration, control['selection'],
            [dict(path=p, size=len(raw), sha256=sha256(raw).hexdigest()) for p,raw in sorted(files.items()) if p in control['model_paths']], carriers)
        ids = [row['id'] for row in payload['context']['nodes']]
        from ..query._plan_context_inputs import preview_numbers
        offset, limit = preview_numbers(options)
        payload['page'] = dict(offset=offset, limit=limit, total=len(ids), node_ids=ids[offset:offset+limit])
    else:
        target = control['arguments']['target']
        if command == 'plan.progress':
            from ..graph.plan_progress import plan_progress
            observation = plan_progress(values, target, summary_only=options.get('--summary', False))
            scope = 'current_project_plan_checkbox_progress'
        elif command == 'plan.coverage':
            from ..graph.plan_coverage import plan_coverage
            observation = plan_coverage(values, [target], configuration_id=options.get('--configuration'))
            scope = 'current_project_explicit_plan_coverage'
        else:
            from ..graph.plan_impact import plan_impacts
            selected = [v for v in values if v['id'] == target]
            if len(selected) != 1 or selected[0]['artifact_type'] not in ('requirement','implementation_plan','plan_entry'):
                raise ModelError('plan_impact_target_missing_or_ambiguous')
            kind = selected[0]['artifact_type']
            observation = plan_impacts(values, after_records=records)
            field = 'requirement_id' if kind == 'requirement' else 'plan_id' if kind == 'implementation_plan' else 'entry_id'
            observation['plan_impacts'] = [r for r in observation['plan_impacts'] if r[field] == target]
            observation['plan_impact']['target'] = target
            scope = 'current_project_plan_impact'
        observation['validation_scope'] = scope
        if not options.get('--summary'):
            observation['sources'] = [dict(path=p, sha256=sha256(raw).hexdigest())
                for p, raw in sorted(files.items()) if p in control['model_paths']]
        payload = dict(format_version='plan-observation-command-v1', command_id=command, observation=observation)
    return document(control,files,payload)


def document(control, files, payload):
    command = control['command_id']
    project = dict(project_root=control['project'], project_id=control['project_id'])
    details = read_details()
    details['input_snapshot'] = dict(format_version='plan-work-snapshot-v1',
        files=[dict(path=p,sha256=sha256(raw).hexdigest(),size=len(raw)) for p,raw in sorted(files.items())],
        live_project_revalidated=False, project_writes_performed=False)
    details['input_snapshot']['snapshot_sha256']=sha256(jcs({'files':details['input_snapshot']['files']})).hexdigest()
    if command == 'plan.impact' and not payload['observation']['plan_impact']['complete']:
        return CommandResult.failed(command, FailureKind.MODEL, complete=True, project=project,
                                    details=details, result=payload)
    return CommandResult(command, project=project, details=details, result=payload)


def close_context(control,files,prepared,state):
    from ..graph.plan_context import finish_context
    payload=finish_context(prepared,state)
    ids=[row['id'] for row in payload['context']['nodes']]
    from ..query._plan_context_inputs import preview_numbers
    offset, limit = preview_numbers(control['options'])
    payload['page']=dict(offset=offset,limit=limit,total=len(ids),node_ids=ids[offset:offset+limit])
    return document(control,files,payload)
