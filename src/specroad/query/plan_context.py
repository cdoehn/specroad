"""Bound complete planning context with retained native snapshot work units."""
from hashlib import sha256
from ..bundles.errors import BundleError
from ..cli.results import CommandResult, OperationFailure
from ..model.canonical import canonical_json_bytes
from ..model.errors import ModelError
from ..model.paths import PathClass
from ..security import SafetyViolation
from ..storage.project import ProjectSource
from ..storage.relations import read_source_relations
from ..storage.resource_discovery import current_model_paths
from ..work.snapshot import InputSnapshotTask, SnapshotCaptureError
from ..graph.plan_context import context_request, planning_context
from ..graph.plan_sources import records as plan_records
from ._read_errors import read_failure, read_details
from .read_work import complete_read_steps
from .show import _preflight
from ._plan_context_inputs import _page, _input_current, _current


def _step_code(record, checkout):
    """Report source facts only for a caller-bound checkout, never embed source bytes."""
    from ..authoring.code_qualification import assessed, code_reader
    from ..storage.record_artifact import RecordArtifact
    value = record.data
    identity = value['id']
    if checkout is None:
        return dict(id=identity, state='unknown', reason='no_bound_checkout',
                    file_sha256=None, git_commit=None, diagnostics=[], new_position=None)
    reference = RecordArtifact(record.source_bytes, expected_type='code_ref', path=record.path)
    reader = code_reader(checkout.boundary, value, checkout=checkout)
    report = assessed(reader, reference, checkout).data
    observed = report['source']
    return dict(id=identity, state=report['state'], reason=report['reason'],
                file_sha256=observed['file_sha256'] if observed else None,
                git_commit=report['git_commit'], diagnostics=report['diagnostics'],
                new_position=report['new_position'])


def _plan_context_steps(root,request,*,offset=0,limit=100,input_binding=None,
                        step=None, plan_id=None, services=None):
    project=None;details=read_details()
    try:
        if step is None:
            request = context_request(request)
        _page(offset, limit)
        source=ProjectSource(root);_preflight(source)
        project={'project_root':str(source.boundary.root),'project_id':source.configuration.project_id}
        names=current_model_paths(source)
        entries=[{'root_id':'project','path':p} for p in sorted(set(names)|{'specroad.json'})]
        with InputSnapshotTask({'project':source.boundary},entries) as capture:
            while not capture.state['complete']:
                capture.advance(1)
                yield 'loaded'
            originals={e['path']:capture.read_input('project',e['path']) for e in entries}
        _current(source,names,originals)
        if originals['specroad.json']!=source.configuration_bytes:
            raise ModelError('configuration_changed')
        records=[];plans=[]
        for path in names:
            if source.classify(path) is PathClass.PLAN:
                document=source.read_plan(path);plans.append(document)
                raw=document.source_bytes
            elif source.classify(path) is PathClass.ARTIFACT:
                record=read_source_relations(source,path);records.append(record)
                raw=record.source_bytes
            else:
                raw=source.read_normative(path)
            if raw!=originals[path]:raise ModelError('plan_observation_source_changed',path=path)
            yield 'loaded'
        records.extend(plan_records(plans))
        carriers=[dict(plan_id=p.projections[0].data['id'],path=p.path,sha256=p.file_sha256,
                       source=p.source_bytes.decode('utf-8')) for p in plans]
        inputs = [dict(path=p, sha256=sha256(raw).hexdigest(), size=len(raw))
                  for p, raw in originals.items()]
        checkout = None
        if step is None:
            payload = planning_context(records, source.configuration, request, inputs, carriers)
            schema = 'plan-context-v1'
        else:
            from ..authoring.code_qualification import selected_checkout
            from ..graph.plan_step_context import step_context
            checkout = selected_checkout(services)
            payload = step_context(records, step, plan_id, inputs, sorted(carriers, key=lambda c: c['path']),
                                   lambda record: _step_code(record, checkout))
            schema = 'plan-step-context-v1'
        identities=[n['id'] for n in payload['context']['nodes']]
        payload['page']=dict(offset=offset,limit=limit,total=len(identities),node_ids=identities[offset:offset+limit])
        yield 'evaluated'
        if step is None:
            _current(source,names,originals)
            _input_current(input_binding)
        from ..cli.result_schemas import validate_result_document
        validate_result_document(schema, payload)
        raw=canonical_json_bytes(payload)
        if step is not None:
            _current(source, names, originals)
            if checkout is not None:
                checkout.verify()
        if len(raw)>262144:
            from ._plan_context_delivery import publish_context
            if step is None:
                reference = publish_context(raw, source.boundary)
            else:
                protected = () if checkout is None else (checkout.boundary,)
                reference = publish_context(raw, source.boundary, schema=schema, protected=protected)
            _current(source,names,originals)
            _input_current(input_binding)
            if checkout is not None:
                # A source can move or appear while the external file is written.
                # A bound host checkout also needs this guard without --code-root.
                checkout.verify()
            return CommandResult('plan.context',project=project,details=details,result_ref=reference)
        return CommandResult('plan.context',project=project,details=details,result=payload)
    except SnapshotCaptureError as error:
        from ..cli.results import FailureKind
        kind = (FailureKind.SECURITY if error.reason == 'unsafe_or_changed_source' else
                FailureKind.ENVIRONMENT if error.reason == 'source_io_failure' else FailureKind.CONFLICT)
        mapped=OperationFailure(kind,error.reason)
        return read_failure('plan.context',mapped,project,details)
    except (OperationFailure,ModelError,SafetyViolation,BundleError,OSError) as error:
        return read_failure('plan.context',error,project,details)


def read_plan_context(root,request,*,offset=0,limit=100):
    return complete_read_steps(_plan_context_steps(root,request,offset=offset,limit=limit))
