"""Tiny real CLI inputs; no result, validator or authorization is simulated."""
from hashlib import sha256
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from support.inspection import inspection_project
from support.languages import small_restore_registry
from support.domain import domain_value
from support.model import put
from support.targets import ACTOR, TIME

READERS = ('lint', 'relation.status', 'coverage', 'release.readiness',
           'baseline.show', 'baseline.verify', 'baseline.compare', 'proposal.show')
PROPOSALS = ('proposal.create', 'proposal.change.add', 'proposal.change.add-batch', 'proposal.change.update',
             'proposal.change.remove', 'proposal.change.move')
COMMANDS = (*READERS, *PROPOSALS, 'import.plan', 'import.apply')


def project(root, **fields):
    from support.records import record_value
    values = list(fields.pop('artifacts', [domain_value('goal')]))
    if not any(value['artifact_type'] == 'document' and value.get('document_role') == 'primary_specification'
               for value in values):
        values.append(record_value('document'))
    return inspection_project(root, artifacts=values,
        language_registry=small_restore_registry(), **fields)


def csv_inputs(root):
    from specroad.mappings import CSVProfile
    from support.import_planning import mapping, identity
    from support.csv_codec import column
    model = project(root)
    resource = mapping(source_format='csv')
    profile = CSVProfile(jcs(dict(schema_version='0.2.0', mapping_format_version='csv-profile-v1',
        mapping_id='fixture:csv', mapping_version='1.0.0', mapping=resource.binding(),
        external_type='Goal', identity=dict(column='ID', kind='external_id'),
        columns=[column('Text')], error_policy='reject', extensions={})))
    put(root, 'mappings/supplier.json', resource.source_bytes)
    put(root, 'mappings/csv.json', profile.source_bytes)
    template = domain_value('goal', id='SR-GOAL-' + '1' * 26, created_at=TIME,
        updated_at=TIME, created_by=ACTOR, updated_by=ACTOR)
    metadata = dict(format_version='raw-import-request-v1',
        source_context={k: v for k, v in identity().items() if k != 'external_id'},
        mapping=dict(key=resource.key, sha256=resource.sha256), strategy='update_if_unchanged',
        new_artifacts={'supplier-new': template}, csv_profile=dict(key=profile.key, sha256=profile.sha256),
        reqifz_documents=[], change_plan_id='fixture-raw', request_id='fixture-raw-request',
        actor=ACTOR, planned_at=TIME)
    put(root, 'supplier.csv', b'ID,Text\r\nsupplier-new,Actual CSV statement.\r\n')
    put(root, 'import-request.json', jcs(metadata))
    request = dict(command_id='import.plan', arguments=dict(import_format='csv', input=str(root/'supplier.csv')),
        options={'--metadata': str(root/'import-request.json'), '--project': str(root), '--format': 'json'})
    return request, metadata, template


def import_apply_request(root, *, dry_run=False):
    from specroad.cli.application import execute_request
    request, metadata, template = csv_inputs(root)
    result = execute_request(request).result
    assert result.exit_code == 0, result.as_dict()
    plan = jcs(result.as_dict()['result']['plan'])
    put(root, 'import-plan.json', plan)
    request['command_id'] = 'import.apply'
    request['options'].update({'--plan': str(root/'import-plan.json'),
        '--expected-plan-sha256': sha256(plan).hexdigest(), '--actor-type': ACTOR['actor_type'],
        '--actor-id': ACTOR['actor_id'], '--request-id': metadata['request_id']})
    if dry_run:
        request['options']['--dry-run'] = True
    return request, metadata, template


def example(root, command):
    name = command.command_id
    request = command.protocol.example.as_dict()
    request.setdefault('options', {}).update({'--project': str(root), '--format': 'json'})
    if name.startswith('import.'):
        return csv_inputs(root)[0] if name == 'import.plan' else import_apply_request(root, dry_run=True)[0]
    if name == 'proposal.create':
        project(root)
        request['options']['--dry-run'] = True
    elif name.startswith('proposal.'):
        from support.proposal_validation import validation_project
        model, original = validation_project(root, changed=name not in ('proposal.show', 'proposal.change.add', 'proposal.change.add-batch'))
        request['arguments']['proposal'] = original.binding.proposal_id
        if name != 'proposal.show':
            request['options']['--dry-run'] = True
            request['options']['--expected-revision'] = str(original.data['revision'])
            if name not in ('proposal.change.add', 'proposal.change.add-batch'):
                request['arguments']['change_id'] = original.data['changes'][0]['change_id']
            if name in ('proposal.change.add', 'proposal.change.add-batch', 'proposal.change.update'):
                from support.folds import edit
                goal = next(a for a in model.artifacts if a['artifact_type'] == 'goal')
                document = dict(format_version='proposal-operation-v1', operation=edit(goal, 'Explicit CLI edit.'),
                    explanation=dict(rationale='Synthetic CLI intent', requirement_or_issue_ids=[],
                        sources=[], assumptions=[], confidence=None))
                if name == 'proposal.change.add-batch':
                    put(root, 'operations.json', jcs([document]))
                    request['options']['--input'] = str(root/'operations.json')
                else:
                    put(root, 'operation.json', jcs(document))
                    request['options']['--operation'] = str(root/'operation.json')
    elif name.startswith('baseline.'):
        from test_baseline_comparison import stored_comparison
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            from pathlib import Path
            record, snapshot, _ = stored_comparison(Path(temp)/'archive', attachment=None)
        project(root)
        for item in snapshot.objects:
            put(root, item.reference.path, item.content)
        put(root, artifact_path('baseline', record['id'], 'SR'), jcs(record))
        request['arguments']['id'] = record['id']
        if name == 'baseline.compare':
            request['arguments']['other'] = record['id']
    elif name == 'release.readiness':
        from support.targets import SCOPE
        release = domain_value('release', scope_descriptor={**SCOPE, 'scope_kind':'release',
            'selector':{'release_id':'SR-REL-'+'0'*26}},
            readiness_policy={'format_version':'1.0.0','blocker_decisions':[]})
        project(root, artifacts=[release])
        request['arguments']['id'] = release['id']
    else:
        project(root)
    return request
