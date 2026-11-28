"""21.m.R: competing structure, source spelling and conservative deletion."""
from copy import deepcopy
import pytest
from specroad.merge import resolve_merge_conflict
from specroad.merge.conflict_values import parse_merge_conflicts
from specroad.model.canonical import canonical_json_bytes as jcs, canonical_json_sha256 as digest
from specroad.model.errors import ModelError
from support.plan_merge import PLAN, ENTRY, PATH, bind, metadata, projections, versions, child
from support.merge_resolution import ACTOR, WHEN
from support.plan_sources import token


def expanded():
    old,left,right=versions()
    for value in (old,left,right):
        for number in (3,4):
            new=child(number);value[new['id']]=new;value[PLAN]['children'].append(new['id'])
    return old,left,right


def test_changes_in_distinct_sibling_lists_combine(tmp_path):
    old,left,right=expanded()
    for value,parent,number in ((left,ENTRY,5),(right,child(3)['id'],6)):
        new=child(number,parent);value[new['id']]=new;value[parent]['children'].append(new['id'])
    bound=bind(tmp_path,(old,left,right));assert not bound[2].conflicts
    final=projections(metadata(bound))
    assert final[ENTRY]['children']==[child(5)['id']]
    assert final[child(3)['id']]['children']==[child(6)['id']]
    assert set(final)==set(left)|set(right)


def test_unilateral_move_and_other_side_text_edit_combine(tmp_path):
    old,left,right=expanded();moved=child(3)['id']
    left[PLAN]['children'].remove(moved);left[ENTRY]['children'].append(moved);left[moved]['parent_id']=ENTRY
    right[moved]['title']='Edited while moved'
    bound=bind(tmp_path,(old,left,right));assert not bound[2].conflicts
    final=projections(metadata(bound))
    assert final[moved]['parent_id']==ENTRY and final[moved]['title']=='Edited while moved'
    assert final[moved]['revision']==2


def test_competing_parent_destinations_preserve_three_values(tmp_path):
    old,left,right=expanded();moved=child(4)['id']
    for value,parent in ((left,ENTRY),(right,child(3)['id'])):
        value[PLAN]['children'].remove(moved);value[parent]['children'].append(moved);value[moved]['parent_id']=parent
    bound=bind(tmp_path,(old,left,right))
    row=next(r for r in bound[2].conflicts if r['identity']['id']==moved and r['pointer']=='/parent_id')
    assert [row['values'][r]['value'] for r in ('base','ours','theirs')]==[PLAN,ENTRY,child(3)['id']]
    assert not metadata(bound).data['metadata_complete']


def test_subtree_delete_against_new_grandchild_exposes_each_retained_member(tmp_path):
    old,left,right=versions();nested=child(3,ENTRY)
    for value in (old,left,right):value[nested['id']]=deepcopy(nested);value[ENTRY]['children']=[nested['id']]
    del left[ENTRY];del left[nested['id']];left[PLAN]['children']=[]
    added=child(4,nested['id']);right[added['id']]=added;right[nested['id']]['children']=[added['id']]
    bound=bind(tmp_path,(old,left,right));rows=bound[2].conflicts
    assert {ENTRY,nested['id']} <= {r['identity']['id'] for r in rows if r['conflict_class']=='remove_edit'}
    assert not metadata(bound).data['metadata_complete']


def test_set_remove_edit_keeps_explicit_three_original_collections(tmp_path):
    old,left,right=expanded();a={'plan_id':PLAN,'entry_id':child(3)['id'],'relation_id':'REL-'+token(2000)}
    old[ENTRY]['prerequisites']=[a];left[ENTRY]['prerequisites']=[]
    right[ENTRY]['prerequisites']=[{**a,'entry_id':child(4)['id']}]
    rows=bind(tmp_path,(old,left,right))[2].conflicts
    row=next(r for r in rows if r['pointer']=='/prerequisites')
    assert row['conflict_class']=='set_element_conflict'
    assert row['element_keys']==[a['relation_id']]
    assert row['values']['ours']['value']==[]


def test_unilateral_original_spelling_is_retained_without_new_audit(tmp_path):
    def spelling(role,files):
        if role=='theirs':files[PATH]=files[PATH].replace(b'First task',b'First task  ',1)
    bound=bind(tmp_path,versions(),mutate_files=spelling)
    # Heading trailing spaces are part of the native title when significant;
    # whether semantic or spelling, the exact unilateral source must survive.
    assert not bound[2].conflicts
    assert metadata(bound).files[PATH]==bound[0].theirs.files[PATH]


def test_concurrent_preamble_spelling_needs_an_explicit_original_take(tmp_path):
    def spelling(role,files):
        if role!='base':files[PATH]=files[PATH].replace(b'preserved preamble',role.encode()+b' preamble')
    bound=bind(tmp_path,versions(),mutate_files=spelling)
    row=next(r for r in bound[2].conflicts if r['conflict_class']=='plan_source_spans')
    assert row['pointer']=='/@source_spans' and 'value' not in row['allowed_resolutions']
    assert row['values']['ours']['value'].encode()==bound[0].ours.files[PATH]
    chosen=resolve_merge_conflict(bound[2].canonical_bytes,bound[0],history=bound[1],
        expected_plan_sha256=bound[2].sha256,conflict_id=row['conflict_id'],actor=ACTOR,resolved_at=WHEN,take='theirs')
    assert metadata(bound,chosen).files[PATH]==bound[0].theirs.files[PATH]


def test_unilateral_optional_field_removal_preserves_untouched_json_tokens(tmp_path):
    old,left,right=versions()
    for value in (old,right):value[ENTRY]['notes']=['Remove this optional field']
    bound=bind(tmp_path,(old,left,right));assert not bound[2].conflicts
    result=metadata(bound)
    assert 'notes' not in projections(result)[ENTRY]
    assert result.files[PATH]==bound[0].ours.files[PATH]


def test_forged_projection_pointer_cannot_bypass_passive_binding_checks(tmp_path):
    old,left,right=versions();left[ENTRY]['title']='Left';right[ENTRY]['title']='Right'
    bound=bind(tmp_path,(old,left,right));value=bound[2].data
    row=next(r for r in value['conflicts'] if r['pointer']=='/title')
    row['observations']['ours']['pointer']='/projections/'+PLAN
    value['conflicts_sha256']=digest(value['conflicts'])
    with pytest.raises(ModelError,match='merge_plan_projection_binding'):
        parse_merge_conflicts(jcs(value))


def test_cross_plan_move_combines_with_unilateral_text_change(tmp_path):
    old,left,right=versions()
    owner='SR-IPLAN-'+token(9)
    for value in (old,left,right):
        value[owner]={**deepcopy(value[PLAN]),'id':owner,'display_id':'Second','children':[]}
    left[PLAN]['children']=[];left[owner]['children']=[ENTRY]
    left[ENTRY].update(plan_id=owner,parent_id=owner)
    right[ENTRY]['title']='Text survives owner change'
    bound=bind(tmp_path,(old,left,right));assert not bound[2].conflicts
    candidate=metadata(bound);final=projections(candidate)
    assert final[ENTRY]['plan_id']==owner and final[ENTRY]['parent_id']==owner
    assert final[ENTRY]['title']=='Text survives owner change'
    assert ENTRY.encode() in candidate.files['spec/implementation-plans/'+owner+'.md']
    assert ENTRY.encode() not in candidate.files[PATH]


@pytest.mark.parametrize('left_value,right_value',[(None,False),('',False),(False,0)])
def test_missing_null_empty_false_and_zero_are_distinct_field_values(tmp_path,left_value,right_value):
    old,left,right=versions()
    left[ENTRY]['extensions']['org.test.choice']=left_value
    right[ENTRY]['extensions']['org.test.choice']=right_value
    bound=bind(tmp_path,(old,left,right))
    row=next(r for r in bound[2].conflicts if r['pointer']=='/extensions/org.test.choice')
    assert row['values']['base']=={'state':'absent'}
    assert jcs(row['values']['ours']['value'])==jcs(left_value)
    assert jcs(row['values']['theirs']['value'])==jcs(right_value)
    assert not metadata(bound).data['metadata_complete']


def test_stored_relation_owner_cannot_be_changed_as_a_derived_move(tmp_path):
    from support.relations import edge
    old,left,right=expanded();other=child(3)['id']
    relation=edge(kind='conflicts_with',target=child(4)['id'],number=9000)
    old[ENTRY]['relations']=[relation];right[ENTRY]['relations']=[relation]
    left[other]['relations']=[relation]
    bound=bind(tmp_path,(old,left,right))
    row=next(r for r in bound[2].conflicts if r['identity']['id']==relation['relation_id'])
    assert row['conflict_class']=='relation_owner_change' and row['allowed_resolutions']==[]
    assert not metadata(bound).data['metadata_complete']
