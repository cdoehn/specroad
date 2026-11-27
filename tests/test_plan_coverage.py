"""21.i.W: independent distinct-set arithmetic and explicit complete paths."""
from copy import deepcopy
from specroad.graph.plan_coverage import plan_coverage
from specroad.query.plan_coverage import read_plan_coverage
from support.plan_coverage import requirement, binding, pair, claim, project
from support.read_only import inventory, no_write_attempts


def test_r79_overlap_has_500_distinct_assignments_out_of_1000():
    reqs=[requirement(n) for n in range(1000)]
    a=pair(10,reqs,[binding(r,n) for n,r in enumerate(reqs[:300])])
    b=pair(11,reqs,[binding(r,1000+n) for n,r in enumerate(reqs[250:500])])
    result=plan_coverage([*reqs,*a,*b],[a[0]['id'],b[0]['id']])
    assert result['total_requirements']==1000
    assert result['counts']==dict(unassigned=500,assigned=500,partial_only=500,declared_full=0,
        current_full=0,implemented_full=0,review_needed=0,overlaps=50)
    assert result['assignment_percent']==50 and result['full_planning_percent']==0
    assert result['current_full_percent']==0 and not result['verification_evaluated']


def test_scope_membership_is_not_assignment_and_arrivals_do_not_extend_it():
    reqs=[requirement(n) for n in range(3)];p,e=pair(10,reqs[:2])
    result=plan_coverage([*reqs,p,e],[p['id']])
    assert result['selected_requirement_ids']==sorted(r['id'] for r in reqs[:2])
    assert result['counts']['unassigned']==2 and result['counts']['assigned']==0
    assert not result['assignments'] and not result['full_paths']


def test_joint_full_path_requires_every_contributor_and_keeps_checkbox_bytes():
    r=requirement(1);a=pair(10,[r],[binding(r,1)],implemented=True)
    b=pair(11,[r],[binding(r,2)]);a[0]['coverage_claims']=[claim(r,1,[a,b])]
    rows=[r,*a,*b];before=deepcopy(rows)
    result=plan_coverage(rows,[a[0]['id'],b[0]['id']])
    assert rows==before and result['counts']['declared_full']==result['counts']['current_full']==1
    assert result['counts']['implemented_full']==0 and not result['full_paths'][0]['implemented']
    b[1]['implemented']=True
    assert plan_coverage([r,*a,*b],[a[0]['id'],b[0]['id']])['counts']['implemented_full']==1


def test_open_alternative_does_not_cancel_a_completed_current_full_path(tmp_path):
    r=requirement(1);a=pair(10,[r],[binding(r,1,full=True)],implemented=True)
    b=pair(11,[r],[binding(r,2,full=True)])
    project(tmp_path,[a,b],[r]);before=inventory(tmp_path)
    with no_write_attempts():result=read_plan_coverage(tmp_path,[a[0]['id'],b[0]['id']])
    assert inventory(tmp_path)==before
    assert result['counts']['declared_full']==result['counts']['current_full']==1
    assert result['counts']['implemented_full']==1
    assert sorted(p['implemented'] for p in result['full_paths'])==[False,True]
    assert not result['verification_evaluated'] and not result['approval_granted']


def test_stale_full_planning_stays_declared_but_not_current():
    r=requirement(1);p,e=pair(10,[r],[binding(r,1,full=True)],implemented=True)
    r.update(revision=r['revision']+1,title='New requirement context')
    result=plan_coverage([r,p,e],[p['id']])
    assert result['counts']['declared_full']==result['counts']['assigned']==1
    assert result['counts']['current_full']==0 and result['counts']['review_needed']==1
    assert result['full_paths'][0]['implemented'] and e['implemented']


def test_coverage_command_uses_current_sources_and_never_changes_checkboxes(tmp_path):
    from specroad.cli.application import execute, execute_request
    r=requirement(1);p,e=pair(10,[r],[binding(r,1,full=True)],implemented=True)
    project(tmp_path,[(p,e)],[r]);before=inventory(tmp_path)
    with no_write_attempts():
        raw=execute(['plan','coverage',p['id'],'--format','json'],cwd=tmp_path).result
        structured=execute_request({'command_id':'plan.coverage','arguments':{'target':p['id']},
            'options':{'--format':'json'}},cwd=tmp_path).result
    assert raw.exit_code==structured.exit_code==0
    assert raw.project == structured.project
    assert raw.project['project_id'] == 'sample'
    assert raw.project['project_root'] == str(tmp_path.resolve())
    assert raw.result==structured.result and raw.result['observation']['current_full_percent']==100
    assert inventory(tmp_path)==before
