"""21.m.W: actual native Plan carriers, independent three-way oracles."""
from copy import deepcopy
from hashlib import sha256
from itertools import product
import pytest
from specroad.merge import build_merge_inventory
from specroad.model.canonical import canonical_json_sha256 as digest
from support.plan_merge import PLAN, ENTRY, PATH, bind, metadata, projections, versions, child
from support.merge_resolution import PLAN_ID
from support.read_only import inventory


@pytest.mark.parametrize('states',list(product((False,True),repeat=3)))
def test_complete_checkbox_three_way_matrix(tmp_path,states):
    values=versions()
    for value,state in zip(values,states):value[ENTRY]['implemented']=state
    bound=bind(tmp_path,values);before=inventory(tmp_path)
    assert bound[2].conflicts==[]
    result=metadata(bound)
    old,left,right=states
    expected=left if left==right or right==old else right
    assert projections(result)[ENTRY]['implemented'] is expected
    assert inventory(tmp_path)==before


def test_independent_fields_combine_once_without_rewriting_unchanged_sections(tmp_path):
    old,left,right=versions();left[ENTRY]['title']='Left title';right[ENTRY]['implemented']=True
    bound=bind(tmp_path,(old,left,right));assert not bound[2].conflicts
    result=metadata(bound);value=projections(result)
    assert value[ENTRY]['title']=='Left title' and value[ENTRY]['implemented'] is True
    assert value[ENTRY]['revision']==2
    assert value[PLAN]==old[PLAN]
    prefix=bound[0].ours.files[PATH].split(b'## ',1)[0]
    assert result.files[PATH].startswith(prefix)
    assert b'Keep entry prose.\n' in result.files[PATH]


def test_inventory_binds_every_projection_to_one_physical_carrier(tmp_path):
    bound=bind(tmp_path,versions());sources=bound[0]
    data=build_merge_inventory(sources,plan_id=PLAN_ID).data
    for identity in (PLAN,ENTRY):
        row=next(r for r in data['resources'] if r['identity']['id']==identity)
        obs=row['ours'];raw=sources.ours.files[PATH]
        assert obs['path']==PATH and obs['pointer']=='/projections/'+identity
        assert obs['value_domain']=='plan-projection-v1'
        assert obs['size']==len(raw) and obs['byte_sha256']==sha256(raw).hexdigest()
        assert obs['value_sha256']==digest(versions()[0][identity])
    assert metadata(bound).files==sources.ours.files


def test_conflicting_prose_retains_all_three_original_values(tmp_path):
    old,left,right=versions();left[ENTRY]['description']='Left\n';right[ENTRY]['description']='Right\n'
    bound=bind(tmp_path,(old,left,right));rows=bound[2].conflicts
    row=next(r for r in rows if r['pointer']=='/description')
    assert row['identity']['id']==ENTRY and row['conflict_class']=='scalar_change'
    assert [row['values'][r]['value'] for r in ('base','ours','theirs')]==['Keep entry prose.\n','Left\n','Right\n']
    assert not metadata(bound).data['metadata_complete']


def test_same_sibling_list_concurrent_inserts_are_atomic(tmp_path):
    old,left,right=versions()
    for value,number in ((left,3),(right,4)):
        new=child(number);value[new['id']]=new;value[PLAN]['children'].append(new['id'])
    rows=bind(tmp_path,(old,left,right))[2].conflicts
    row=next(r for r in rows if r['pointer']=='/children')
    assert row['identity']['id']==PLAN and row['conflict_class']=='ordered_sequence_change'
    assert len(row['values']['ours']['value'])==len(row['values']['theirs']['value'])==2


def test_delete_against_unchanged_is_a_bound_plan_deletion(tmp_path):
    old,left,right=versions();del left[ENTRY];left[PLAN]['children']=[]
    bound=bind(tmp_path,(old,left,right));assert not bound[2].conflicts
    result=metadata(bound)
    assert set(projections(result))=={PLAN}
    assert next(r for r in result.data['resources'] if r['identity']['id']==ENTRY)['classification']=='removed'


def test_delete_against_edit_is_addressable_and_has_explicit_absent_take(tmp_path):
    old,left,right=versions();del left[ENTRY];left[PLAN]['children']=[];right[ENTRY]['title']='Changed'
    bound=bind(tmp_path,(old,left,right))
    row=next(r for r in bound[2].conflicts if r['identity']['id']==ENTRY)
    assert row['conflict_class']=='remove_edit' and row['pointer']==''
    assert row['values']['ours']=={'state':'absent'}
    assert row['values']['base']['value']==old[ENTRY]
    assert 'take_ours' in row['allowed_resolutions']
    assert not metadata(bound).data['metadata_complete']


def test_prerequisite_sets_combine_different_keys_without_unioning_removed_items(tmp_path):
    old,left,right=versions()
    for value in (old,left,right):
        for number in (3,4):
            new=child(number);value[new['id']]=new;value[PLAN]['children'].append(new['id'])
    a={'plan_id':PLAN,'entry_id':child(3)['id'],'relation_id':'REL-'+'0'*24+'20'}
    b={'plan_id':PLAN,'entry_id':child(4)['id'],'relation_id':'REL-'+'0'*24+'21'}
    old[ENTRY]['prerequisites']=[a];left[ENTRY]['prerequisites']=[];right[ENTRY]['prerequisites']=[a,b]
    bound=bind(tmp_path,(old,left,right));assert not bound[2].conflicts
    assert projections(metadata(bound))[ENTRY]['prerequisites']==[b]


def test_two_competing_additions_with_same_fixed_id_do_not_rename(tmp_path):
    old,left,right=versions();del old[ENTRY];old[PLAN]['children']=[]
    left[ENTRY]['title']='Left created';right[ENTRY]['title']='Right created'
    bound=bind(tmp_path,(old,left,right))
    rows=[r for r in bound[2].conflicts if r['identity']['id']==ENTRY]
    assert any(r['conflict_class']=='identity_collision' and r['allowed_resolutions']==[] for r in rows)
    assert not metadata(bound).data['metadata_complete']
