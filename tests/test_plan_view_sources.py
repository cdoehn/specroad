"""Public source readers retain Plan carriers, graph identity and byte-only deltas."""
from hashlib import sha256
import json
import pytest

from specroad.query.project_diff import diff_project
from specroad.query.comparison_sources import ComparisonSourceSnapshot, compare_sources
from specroad.query.show import show_artifact
from specroad.query.trace import trace_artifact
from specroad.query.why import why_artifact
from support.model import put
from support.plan_graph import project, aid, edge, put_value
from support.plan_views import supplied, carrier, PATH, PLAN, PARENT, DONE, OPEN, OPTIONAL
from support.domain import domain_value
from support.git_objects import GitFixture
from support.read_only import inventory, no_write_attempts


def put_files(root, files):
    root.mkdir(parents=True,exist_ok=True)
    for path,raw in files.items(): put(root,path,raw)


@pytest.mark.parametrize('kind',['local','git'])
def test_public_diff_reports_stored_checkbox_and_complete_original_binding(tmp_path,kind):
    before = supplied().source_files
    after = dict(before); after[PATH] = before[PATH].replace(b'### [ ] [E3]',b'### [x] [E3]')
    source, target = tmp_path/'source', tmp_path/'target'
    if kind=='git':
        fixture = GitFixture(target); against = fixture.commit(before)
        put_files(target,after)
    else:
        put_files(source,before); put_files(target,after); against = str(source)
    untouched = inventory(tmp_path)
    with no_write_attempts(allow_subprocess=kind == 'git'): result = diff_project(target,against,against_kind=kind)
    assert result.exit_code == 0
    value = result.as_dict()['result']
    assert value['changed'] and 'status_changed' in value['categories'] and 'plan_source_changed' in value['categories']
    assert value['plan_sources'] == [{'plan_id':PLAN,'before':{'path':PATH,'byte_sha256':sha256(before[PATH]).hexdigest(),
        'size':len(before[PATH])},'after':{'path':PATH,'byte_sha256':sha256(after[PATH]).hexdigest(),
        'size':len(after[PATH])},'changed':True}]
    assert inventory(tmp_path) == untouched


def test_byte_only_markdown_change_is_not_hidden_by_equal_semantic_projections(tmp_path):
    raw = carrier(); after_raw = raw.replace(b'"revision": 1', b'"revision" : 1')
    files = supplied(raw=raw).source_files; left,right=tmp_path/'left',tmp_path/'right'
    put_files(left,files); put_files(right,{**files,PATH:after_raw})
    with no_write_attempts():
        a,b = ComparisonSourceSnapshot(left),ComparisonSourceSnapshot(right)
        equal = compare_sources(a,a).data; changed = compare_sources(a,b).data
    assert changed['changes'] == [] and changed['categories'] == ['plan_source_changed']
    assert changed['changed'] is True and equal['changed'] is False
    assert changed['input_sha256'] != equal['input_sha256']
    assert changed['plan_sources'][0]['before']['byte_sha256'] == sha256(raw).hexdigest()
    assert changed['plan_sources'][0]['after']['byte_sha256'] == sha256(after_raw).hexdigest()


@pytest.mark.parametrize('direction',['out','in'])
def test_public_trace_and_why_keep_derived_plans_and_original_origin_edges(tmp_path,direction):
    path,tasks,requirement = project(tmp_path)
    goal = domain_value('goal',id=aid('GOAL',60)); put_value(tmp_path,goal)
    requirement['relations'] = [edge(601,'addresses',goal['id'])]; put_value(tmp_path,requirement)
    config = json.loads((tmp_path/'specroad.json').read_bytes())
    config.setdefault('resource_limits',{})['trace_depth'] = 8
    put(tmp_path,'specroad.json',json.dumps(config).encode())
    before = inventory(tmp_path)
    with no_write_attempts():
        trace = trace_artifact(tmp_path,PLAN if direction=='out' else goal['id'],direction=direction,depth=8)
        why = why_artifact(tmp_path,PARENT)
        shown = show_artifact(tmp_path,PARENT)
    assert trace.exit_code == why.exit_code == shown.exit_code == 0
    assert {PLAN,PARENT,goal['id']} <= {n['id'] for n in trace.result['nodes']}
    assert why.result['path_count'] == 1
    assert [target['id'] for target in why.result['targets']] == [goal['id']]
    assert {r['type'] for r in shown.result['outgoing']} == {'plans','works_on','scheduled_for'}
    assert inventory(tmp_path) == before
