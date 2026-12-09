"""Exercise native publication with a single small file and a handful of artifacts."""
from hashlib import sha256
from specroad.cli.application import execute
from specroad.cli.results import thaw
from specroad.model.canonical import canonical_json_bytes as jcs, canonical_json_sha256
from specroad.model.paths import artifact_path
from support.linked_authoring import linked_project
from support.model import put
from support.plan_coverage import requirement
from support.records import record_value
from support.scenario_authoring import run_as_author
import json


def read_artifact(root, kind, identity):
    return json.loads((root / artifact_path(kind, identity, 'SR')).read_bytes())


def check(root, target):
    outcome = execute(['code-ref','check',target,'--format','json'], cwd=root).result
    assert outcome.exit_code == 0, outcome.as_dict()
    return outcome.result


def test_capture_links_relocation_and_guarded_refresh_preserve_identities(tmp_path):
    req, test = requirement(1), record_value('test')
    root = linked_project(tmp_path/'p', [req, test])
    raw = b'first\r\nexact\r\n'
    put(root, 'src/sample.py', raw)
    capture = ['code-ref','capture','src/sample.py','--start-line','2','--end-line','2',
               '--link',req['id'],'--link',test['id'],'--request-id','capture']
    result = run_as_author(root, capture)
    assert result.exit_code == 0, result.as_dict()
    create, req_link, test_link = result.result['outcome']['audit']['operations']
    target = create['artifact']['id']
    assert create['artifact']['file_sha256'] == sha256(raw).hexdigest()
    assert create['artifact']['selection_sha256'] == sha256(b'exact\n').hexdigest()
    for owner, op, kind in ((req, req_link, 'implemented_by'), (test, test_link, 'references')):
        assert (op['source'], op['relation']['type'], op['relation']['target']) == (owner['id'], kind, target)
    assert check(root, target)['state'] == 'current'
    put(root, 'src/sample.py', b'new\n' + raw)
    observation = check(root, target)
    assert observation['state'] == 'relocated' and observation['new_position']['start_line'] == 3
    refresh = ['code-ref','refresh',target,'--expected-revision','1','--request-id','follow']
    result = run_as_author(root, refresh)
    assert result.exit_code == 0, result.as_dict()
    assert check(root, target)['state'] == 'current'
    assert read_artifact(root, 'code_ref', target)['revision'] == 2
    for owner, op in ((req, req_link), (test, test_link)):
        assert read_artifact(root, owner['artifact_type'], owner['id'])['relations'] == [thaw(op['relation'])]
    assert run_as_author(root, capture).result['outcome']['replayed']
    assert run_as_author(root, refresh).result['outcome']['replayed']


def goal(title, alias):
    return {'command_id':'artifact.create', 'as':alias, 'artifact_type':'goal',
            'fields':{'title':title, 'statement':'Read offline', 'owner':'team'}}


def test_one_batch_creates_links_updates_and_replaces_a_guarded_relation(tmp_path):
    root = linked_project(tmp_path/'p')
    caller = tmp_path / 'caller'
    put(root, 'batch.json', b'{}')
    rows = [goal('One','a'),goal('Two','b'),
            dict(command_id='relation.add',source='@a',type='supersedes',target='@b')]
    put(caller, 'batch.json', jcs({'operations':rows}))
    cmd = ['change','batch','--project',str(root),'--input','batch.json','--request-id','group']
    result = run_as_author(caller, cmd)
    assert result.exit_code == 0, result.as_dict()
    first, second, relation = result.result['outcome']['audit']['operations']
    a, b = first['artifact']['id'], second['artifact']['id']
    edge = read_artifact(root, 'goal', a)['relations'][0]
    assert edge['relation_id'] == relation['relation']['relation_id'] and edge['target'] == b
    assert run_as_author(caller, cmd).result['outcome']['replayed']
    rows = [dict(command_id='artifact.update',target=b,expected_revision=1,
                 patch=[dict(op='replace',path='/title',value='Updated')]),
            dict(command_id='relation.replace',source=a,type='supersedes',target=b,rationale='New reason',
                 relation_id=edge['relation_id'],expected_sha256=canonical_json_sha256(edge),reason='Replace old link')]
    put(caller, 'batch.json', jcs({'operations':rows}))
    result = run_as_author(caller, [*cmd[:-1], 'replace'])
    assert result.exit_code == 0, result.as_dict()
    assert read_artifact(root, 'goal', b)['title'] == 'Updated'
    new_edge, = read_artifact(root, 'goal', a)['relations']
    assert new_edge['relation_id'] != edge['relation_id'] and new_edge['rationale'] == 'New reason'
