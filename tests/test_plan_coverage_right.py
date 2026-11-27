"""21.i.R: all explicit paths, invalid bindings, variants and empty denominators."""
from copy import deepcopy
from unittest.mock import patch
import pytest
from specroad.graph.plan_coverage import plan_coverage
from specroad.query.plan_coverage import read_plan_coverage
from specroad.model.errors import ModelError
from support.plan_coverage import requirement, binding, pair, claim, project
from support.plan_graph import aid, edge
from support.plan_sources import token
from support.domain import domain_value
from support.records import record_value
from support.srx import expression_document, binary, field, literal


def test_repeated_plan_selectors_and_reordered_inputs_do_not_change_the_report():
    r=requirement(1);a=pair(10,[r],[binding(r,1,full=True)]);b=pair(11,[r],[binding(r,2)])
    a[0]['coverage_claims']=[claim(r,1,[b,a])]
    first=plan_coverage([r,*a,*b],[a[0]['id'],b[0]['id']])
    a[0]['coverage_claims'][0]['contributors'].reverse()
    second=plan_coverage([*reversed([r,*a,*b])],[b[0]['id'],a[0]['id'],a[0]['id']])
    assert first==second and first['counts']['assigned']==first['counts']['overlaps']==1


def test_parent_task_and_multiple_plan_routes_never_count_a_requirement_twice():
    r=requirement(1);task=domain_value('task',id=aid('TASK',90))
    r['relations']=[edge(500,'implemented_by',task['id'])]
    a=pair(10,[r],[binding(r,1)],implemented=True);b=pair(11,[r],[binding(r,2)],implemented=True)
    child=deepcopy(a[1]);child.update(id=aid('PENTRY',20),display_id='child',parent_id=a[1]['id'],
        parent_relation_id='REL-'+token(600),requirement_bindings=[binding(r,3)])
    a[1].update(entry_kind='stage',children=[child['id']],implemented=False)
    for n,e in enumerate((a[1],b[1],child)):
        e['relations']=[edge(700+n,'works_on',task['id'])]
    result=plan_coverage([r,task,*a,*b,child],[a[0]['id'],b[0]['id']])
    assert result['counts']['assigned']==result['counts']['partial_only']==result['counts']['overlaps']==1
    assert result['counts']['declared_full']==0 and result['assignment_percent']==100
    assert {a['planning_depth'] for a in result['assignments']}=={'stage','commit'}
    a[1]['requirement_bindings']=[];b[1]['requirement_bindings']=[];child['requirement_bindings']=[]
    assert plan_coverage([r,task,*a,*b,child],[a[0]['id'],b[0]['id']])['counts']['unassigned']==1


def test_invalid_contributor_does_not_cancel_an_independent_full_path():
    r=requirement(1);a=pair(10,[r],[binding(r,1,full=True)],implemented=True);b=pair(11,[r])
    a[0]['coverage_claims']=[claim(r,1,[a,b])]
    result=plan_coverage([r,*a,*b],[a[0]['id'],b[0]['id']])
    assert result['counts']['implemented_full']==result['counts']['current_full']==1
    assert len(result['full_paths'])==1
    assert result['invalid_references'][0]['reasons']==['claim_contributor_unassigned']


@pytest.mark.parametrize('bad',['missing','ambiguous','outside'])
def test_invalid_or_external_requirements_never_enlarge_the_denominator(bad):
    r=requirement(1);other=requirement(2)
    p,e=pair(10,[r],[binding(r,1),binding(other,2,full=True)],implemented=True)
    rows=[r,p,e]
    if bad=='ambiguous':rows.extend((other,deepcopy(other)))
    elif bad=='outside':rows.append(other)
    result=plan_coverage(rows,[p['id']])
    assert result['total_requirements']==1 and result['assignment_percent']==100
    assert result['counts']['declared_full']==0
    assert len(result['outside_scope'] if bad=='outside' else result['invalid_references'])==1


def test_ambiguous_and_missing_scope_members_are_separate_from_valid_members():
    r=requirement(1);duplicate=requirement(2);missing=requirement(3)
    p,e=pair(10,[r,duplicate,missing],[binding(r,1)])
    result=plan_coverage([r,duplicate,deepcopy(duplicate),p,e],[p['id']])
    assert result['total_requirements']==1 and result['counts']['assigned']==1
    assert len(result['invalid_scope'])==2 and result['assignment_percent']==100


def test_empty_scope_has_null_rates_and_external_references_remain_visible():
    r=requirement(1);p,e=pair(10,[],[binding(r,1,full=True)],implemented=True)
    result=plan_coverage([r,p,e],[p['id']])
    assert result['total_requirements']==0 and result['reason']=='empty_scope'
    assert result['assignment_percent'] is result['full_planning_percent'] is result['current_full_percent'] is None
    assert not any(result['counts'].values()) and len(result['outside_scope'])==1
    assert plan_coverage([r],[])['reason']=='empty_scope'


def test_claim_can_explicitly_use_contributors_from_other_plans():
    r=requirement(1);owner=pair(10,[r]);a=pair(11,[r],[binding(r,1)],implemented=True)
    b=pair(12,[r],[binding(r,2)],implemented=True)
    owner[0]['coverage_claims']=[claim(r,1,[a,b])]
    result=plan_coverage([r,*owner,*a,*b],[owner[0]['id']])
    assert result['counts']['assigned']==result['counts']['declared_full']==result['counts']['implemented_full']==1
    assert len(result['assignments'])==2 and result['counts']['overlaps']==1


def test_current_claim_with_a_stale_contributor_remains_declared_only():
    r=requirement(1);a=pair(10,[r],[binding(r,1)],implemented=True);b=pair(11,[r],[binding(r,2)],implemented=True)
    b[1]['requirement_bindings'][0]['requirement_context_sha256']='a'*64
    a[0]['coverage_claims']=[claim(r,1,[a,b])]
    result=plan_coverage([r,*a,*b],[a[0]['id'],b[0]['id']])
    assert result['counts']['declared_full']==1 and result['counts']['current_full']==0
    assert result['counts']['review_needed']==1 and result['full_paths'][0]['implemented']


@pytest.mark.parametrize('platform,selected', [('linux',1),('windows',0)])
def test_variants_use_native_applicability_and_bind_the_effective_configuration(platform,selected):
    r=requirement(1);r['applicability']=expression_document(binary('eq',field('/effective_values/platform','configuration'),literal('linux')))
    cfg=record_value('configuration',selection={'platform':platform})
    p,e=pair(10,[r],[binding(r,1,full=True)],implemented=True)
    result=plan_coverage([r,p,e,cfg],[p['id']],configuration_id=cfg['id'])
    assert result['total_requirements']==selected and result['counts']['current_full']==selected
    assert result['configuration']['configuration_id']==cfg['id']
    assert len(result['configuration']['sha256'])==64
    assert result['excluded_requirements']==([] if selected else [r['id']])
    unselected=plan_coverage([r,p,e,cfg],[p['id']])
    assert unselected['total_requirements']==1 and unselected['configuration'] is None
    assert unselected['applicability'][0]['status']=='potentially_applicable'


def test_wrong_qualified_contributor_and_duplicate_claim_identity_are_rejected():
    r=requirement(1);a=pair(10,[r],[binding(r,1)]);b=pair(11,[r],[binding(r,2)])
    c=claim(r,1,[a,b]);c['contributors'][1]['plan_id']=a[0]['id'];a[0]['coverage_claims']=[c]
    result=plan_coverage([r,*a,*b],[a[0]['id']])
    assert result['counts']['declared_full']==0 and result['invalid_references']
    a[0]['coverage_claims'].append(deepcopy(c))
    with pytest.raises(ModelError,match='duplicate_plan_claim_id'):
        plan_coverage([r,*a,*b],[a[0]['id']])


def test_requirement_change_during_current_coverage_read_is_a_conflict(tmp_path):
    from specroad.query import plan_coverage as module
    from support.plan_graph import put_value
    r=requirement(1);p,e=pair(10,[r],[binding(r,1)]);project(tmp_path,[(p,e)],[r])
    calculate=module.plan_coverage
    def change_requirement(*args,**kwargs):
        result=calculate(*args,**kwargs);put_value(tmp_path,{**r,'title':'Changed concurrently'})
        return result
    with patch.object(module,'plan_coverage',change_requirement),pytest.raises(ModelError,match='plan_observation_source_changed'):
        read_plan_coverage(tmp_path,[p['id']])
