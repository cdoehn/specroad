"""21.z.R: original evidence stays bound and missing or stale input fails closed."""
import copy
import json
from pathlib import Path
import shutil

import pytest
from dev.final_preparation.files import digest,encoded,inventory
from dev.final_preparation.review_package import prepare_reviews,verify_reviews,original_review_state
from reviews.repository import load_repository

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def prepared(tmp_path_factory):
    output=tmp_path_factory.mktemp('review-right')/'package'
    prepare_reviews(ROOT,output)
    return output


def test_original_open_and_stale_reviews_are_preserved_without_personal_record_copy(prepared):
    raw=(prepared/'review-package.json').read_bytes()
    result=verify_reviews(prepared,digest(raw),current_root=ROOT)
    modules,reports=load_repository(ROOT/'reviews')
    assert result['original_review_state']==original_review_state(ROOT,reports)
    assert set(result['original_review_state']['modules'])==set(modules)
    assert result['new_review_state']['accepted']==0
    assert result['new_review_state']['open']==len(result['new_review_state']['items'])
    assert all(v['release_accepted'] is False for v in result['original_review_state']['modules'].values())
    assert inventory(prepared/'reviews/results')=={'.gitkeep':{'sha256':digest(b''),'size':0}}


@pytest.mark.parametrize('change',['claim','sequence','new_coverage','item_hash','missing_original','original_count','extra'])
def test_changed_manifest_cannot_invent_acceptance_even_with_new_outer_hash(tmp_path,prepared,change):
    output=tmp_path/'altered';shutil.copytree(prepared,output)
    value=json.loads((output/'review-package.json').read_bytes())
    if change=='claim':value['release_accepted']=True
    if change=='sequence':value['human_completion_after']='21.z.C'
    if change=='new_coverage':value['new_review_state']['accepted']=9
    if change=='item_hash':value['review_bindings']['technical-acceptance']['item_sha256']['force']='0'*64
    if change=='missing_original':value['original_review_state']['modules'].pop(next(iter(value['original_review_state']['modules'])))
    if change=='original_count':next(iter(value['original_review_state']['modules'].values()))['accepted']=-1
    if change=='extra':value['approval']='auto'
    raw=encoded(value);(output/'review-package.json').write_bytes(raw)
    with pytest.raises(ValueError):verify_reviews(output,digest(raw))


@pytest.mark.parametrize('target',['artifacts.json','cli-contracts.json','examples/merge/theirs.md',
    'reviews/modules/technical-acceptance.json','distribution/specroad.pyz'])
def test_missing_original_never_becomes_a_verified_package(tmp_path,prepared,target):
    output=tmp_path/'incomplete';shutil.copytree(prepared,output)
    raw=(output/'review-package.json').read_bytes();(output/target).unlink()
    with pytest.raises((ValueError,OSError)):verify_reviews(output,digest(raw))


def test_wrong_binding_and_symlink_are_rejected(tmp_path,prepared):
    with pytest.raises(ValueError):verify_reviews(prepared,'0'*64)
    (tmp_path/'linked').symlink_to(prepared,target_is_directory=True)
    with pytest.raises(ValueError):verify_reviews(tmp_path/'linked',digest((prepared/'review-package.json').read_bytes()))


def test_preparer_rejects_foreign_source_before_creating_output(tmp_path):
    with pytest.raises(ValueError):prepare_reviews(tmp_path,tmp_path/'output')
    assert not (tmp_path/'output').exists()
