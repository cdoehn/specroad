"""Tiny registered-command examples for code links and compact batches."""
from hashlib import sha256
from specroad.model.canonical import canonical_json_bytes as jcs
from support.model import put
from support.native_plan_authoring import setup
from support.records import record_value


def linked_project(root, artifacts=()):
    """Build the smallest valid authoring project with the requested test artifacts."""
    return setup(root, with_plan=False, artifacts=[record_value('document'), *artifacts])


def example(root, command):
    name = command.command_id
    request = command.protocol.example.as_dict()
    options = request.setdefault('options', {})
    options.update({'--project':str(root), '--format':'json'})
    raw = b'first\nkept\n'
    code = record_value('code_ref', path='src/example.py', reference_kind='line_range',
                        start_line=2, end_line=2, encoding='utf-8',
                        file_sha256=sha256(raw).hexdigest(), selection_sha256=sha256(b'kept\n').hexdigest())
    # Description fixtures share the published, real project ID "sample".
    existing = name in ('code-ref.check', 'code-ref.refresh')
    linked_project(root, [code] if existing else [])
    put(root, 'src/example.py', b'preface\n' + raw if existing else raw)
    if name != 'code-ref.check':
        options['--dry-run'] = True
    if name in ('code-ref.refresh', 'code-ref.check'):
        request['arguments'] = {'target':code['id']}
    if name == 'change.batch':
        put(root, 'batch.json', jcs({'operations':[
            {'command_id':'artifact.create', 'artifact_type':'goal', 'fields':{
                'title':'Offline', 'statement':'Read offline', 'owner':'team'}}]}))
    return request
