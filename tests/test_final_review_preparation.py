"""21.z.W: actual native artifacts and portable pending review contracts."""
import json
from pathlib import Path
import subprocess
import sys
import zipfile

import pytest
from dev.final_preparation.files import digest, inventory
from dev.final_preparation.review_package import prepare_reviews, verify_reviews, TASKS, contracts
from reviews.contracts import validate_module
from reviews.evidence import item_binding, assess
from reviews.repository import load_repository
from specroad.storage.plan_markdown import parse_plan
from specroad.model.paths import artifact_path

ROOT=Path(__file__).resolve().parents[1]

@pytest.fixture(scope='module')
def package(tmp_path_factory):
    # One immutable actual distribution per worker; no full repository clone.
    output=tmp_path_factory.mktemp('review')/'package'
    value=prepare_reviews(ROOT,output)
    return output,value,digest((output/'review-package.json').read_bytes())


def test_package_retains_actual_distribution_native_sources_and_pending_reviews(package):
    output,value,binding=package
    assert verify_reviews(output,binding,current_root=ROOT)==value
    assert not value['release_accepted'] and value['human_acceptance']=='pending'
    modules,reports=load_repository(output/'reviews')
    originals,_=load_repository(ROOT/'reviews')
    assert set(modules)==set(originals)|{'technical-acceptance'}
    assert all(modules[k]==v for k,v in originals.items())
    module=validate_module(modules['technical-acceptance'])
    assert {i['id'] for i in module['items']}=={t[0] for t in TASKS}
    assert all(i['required_note'] for i in module['items'])
    assert assess(module,[])['open']==9 and all(r['accepted']==0 for r in reports)
    assert value['review_bindings'][module['id']]['item_sha256']=={
        i['id']:item_binding(module,i) for i in module['items']}
    assert list((output/'reviews/results').iterdir())==[output/'reviews/results/.gitkeep']
    artifacts=json.loads((output/'artifacts.json').read_bytes())
    assert not artifacts['tests_executed'] and not artifacts['resource_measurements_executed']
    assert all(inventory(output)[name]==row for name,row in artifacts['files'].items())
    with zipfile.ZipFile(output/'distribution/specroad.pyz') as archive:
        for name in archive.namelist():
            assert archive.read(name)==(output/'distribution/module'/name).read_bytes()
    fixture=json.loads((output/'review-inputs.json').read_bytes())
    project=output/'examples/project'
    plans=[parse_plan(p.read_bytes(),path=p.relative_to(project).as_posix(),id_prefix='SR')
           for p in project.rglob('*.md')]
    assert len(plans)==2 and sum(len(p.projections) for p in plans)==6
    # Packaged B/O/T copies retain their native carrier identity.
    carrier=artifact_path('implementation_plan',fixture['plan_ids'][0],'SR')
    sides={k:parse_plan((output/v).read_bytes(),path=carrier,id_prefix='SR') for k,v in fixture['merge'].items()}
    leaf=fixture['leaf_ids'][0]
    values={k:next(p.data for p in s.projections if p.data['id']==leaf) for k,s in sides.items()}
    assert len({v['title'] for v in values.values()})==3
    assert values['ours']['implemented'] and not values['base']['implemented'] and not values['theirs']['implemented']


def test_passive_contracts_match_actual_built_cli_without_running_writes(package):
    output,_,_=package
    expected=json.loads((output/'cli-contracts.json').read_bytes())
    assert expected==contracts() and {'plan.create','merge.plan','plan.impact','work.status'} <= set(expected)
    # A real isolated product command, not a simulated presenter or guide test.
    result=subprocess.run([sys.executable,'-I','-B',str(output/'distribution/specroad.pyz'),
        'command','describe','plan.create','--format','json'],capture_output=True,check=False)
    assert result.returncode==0
    data=json.loads(result.stdout)
    assert data['result']==expected['plan.create']


def test_changed_review_artifact_is_not_accepted_under_original_binding(tmp_path,package):
    import shutil
    source,_,binding=package
    output=tmp_path/'changed';shutil.copytree(source,output)
    (output/'review-inputs.json').write_bytes(b'{}')
    with pytest.raises(ValueError): verify_reviews(output,binding)
