"""21.y.R: invalid measurement windows and original-profile integrity."""
import copy
import json
import os
import sqlite3

import pytest

from dev.final_preparation.files import destination, inventory, regular, write
from dev.final_preparation.fixtures import generate, records, plan_groups
from dev.final_preparation.platform import platform_reasons, window_reasons
from dev.final_preparation.profiles import snapshot,compare
from dev.final_preparation.measurement import measure
from support.final_preparation import profile


def window():
    return dict(monotonic_ns=1,swap='Filename Type Size Used Priority',governors={'cpu0':'performance'},power_supplies={},
        throttle={'cpu0':'0'},processes={1:dict(parent=0,ticks=1,start=1),
        2:dict(parent=1,ticks=1,start=2),3:dict(parent=2,ticks=1,start=3)})


@pytest.mark.parametrize('damage,reason',[
    ('swap','swap_active_or_unknown'),('governor','unknown_or_changed_governor'),
    ('throttle','throttling_or_unknown'),('other','concurrent_cpu_activity'),
    ('reused','concurrent_cpu_activity'),('unknown','throttling_or_unknown')])
def test_invalid_windows_are_retained_even_when_command_succeeded(damage,reason):
    before=window();after=copy.deepcopy(before)
    if damage=='swap':after['swap'] += '\n/swapfile file 100 0 -2'
    elif damage=='governor':after['governors']['cpu0']='powersave'
    elif damage=='throttle':after['throttle']['cpu0']='1'
    elif damage=='other':after['processes'][4]=dict(parent=1,ticks=5,start=4)
    elif damage=='reused':
        before['processes'][4]=dict(parent=1,ticks=5,start=4)
        after['processes'][4]=dict(parent=1,ticks=0,start=6)
    else:before['throttle']={};after['throttle']={}
    assert reason in window_reasons(before,after,2,3)


def test_measured_child_and_ancestors_are_exempt_but_sibling_is_not():
    before=window();after=copy.deepcopy(before)
    for row in after['processes'].values():row['ticks'] += 10
    after['processes'][4]=dict(parent=3,ticks=10,start=4)
    assert window_reasons(before,after,2,3) == []
    after['processes'][5]=dict(parent=1,ticks=10,start=5)
    assert window_reasons(before,after,2,3) == ['concurrent_cpu_activity']
    after=copy.deepcopy(before)
    after['power_supplies']={'BAT0':dict(type='Battery',present='1',status='Discharging')}
    assert window_reasons(before,after,2,3) == ['battery_power_or_unknown']
    after['power_supplies']=None
    assert window_reasons(before,after,2,3) == ['battery_condition_unknown']


@pytest.mark.parametrize('change',['selection','source','phase','artifact','unfinished'])
def test_bad_original_profile_is_not_a_comparison_baseline(tmp_path,change):
    path,run=profile(tmp_path/'profile')
    with sqlite3.connect(path) as db:
        if change=='selection':db.execute("UPDATE runs SET selection_sha256=?",('0'*64,))
        elif change=='source':db.execute("UPDATE runs SET source_sha256='unknown'")
        elif change=='phase':db.execute("UPDATE phases SET outcome='failed' WHERE phase='call'")
        elif change=='artifact':db.execute("UPDATE artifact_chunks SET data=x'00' WHERE ordinal=0")
        else:db.execute("UPDATE runs SET status='running'")
    before=path.read_bytes()
    with pytest.raises(ValueError):snapshot(path,run)
    assert path.read_bytes()==before


@pytest.mark.parametrize('change',['host','unbound','worker','instrumentation','identity','runtime'])
def test_mismatched_comparisons_have_no_rows_or_speedup(tmp_path,change):
    path,run=profile(tmp_path/'profile')
    before=snapshot(path,run);after=copy.deepcopy(before)
    if change=='host':after['measurement_environment']['host_sha256']='a'*64
    elif change=='runtime':after['measurement_environment']['python_sha256']='b'*64
    elif change=='unbound':after['measurement_environment']=None
    elif change=='worker':after['workers']=2
    elif change=='instrumentation':after['environment']['traced']=False
    else:after['tests']['test_example']['nodeid']='other'
    result=compare(before,after)
    assert not result['comparable'] and result['reasons'] and result['tests']==[]
    assert not result['release_accepted']


def test_zero_baseline_never_invents_a_percentage(tmp_path):
    path,run=profile(tmp_path/'profile',elapsed=0)
    before=snapshot(path,run)
    result=compare(before,before)
    assert result['comparable'] and result['tests'][0]['speedup_percent'] is None


@pytest.mark.parametrize('kind',['symlink','hardlink','fifo'])
def test_special_input_is_rejected_without_writing_or_waiting(tmp_path,kind):
    target=tmp_path/'target';target.write_bytes(b'original')
    path=tmp_path/'input'
    if kind=='symlink':path.symlink_to(target)
    elif kind=='hardlink':os.link(target,path)
    else:os.mkfifo(path)
    with pytest.raises(ValueError):regular(path)
    assert target.read_bytes()==b'original'


def test_atomic_new_directory_never_replaces_concurrent_destination(tmp_path):
    output=tmp_path/'output'
    with pytest.raises(ValueError,match='output_exists'):
        with destination(output) as stage:
            write(stage,'data',b'prepared')
            output.mkdir();(output/'owned').write_bytes(b'concurrent owner')
    assert inventory(output)=={'owned':{'sha256':__import__('hashlib').sha256(b'concurrent owner').hexdigest(),'size':16}}
    assert not list(tmp_path.glob('.final-preparation-*'))


@pytest.mark.parametrize('dimensions',[
    dict(artifacts=True,relations=0,normative_bytes=0),dict(artifacts=3,relations=5,normative_bytes=0),
    dict(artifacts=3,relations=0,normative_bytes=1),dict(artifacts=3,relations=-1,normative_bytes=0)])
def test_bad_dimensions_fail_before_any_output(tmp_path,dimensions):
    with pytest.raises(ValueError):generate(tmp_path/'output',**dimensions)
    assert not list(tmp_path.iterdir())


def test_unknown_reference_platform_is_never_an_environment_pass():
    value=dict(system='Linux',machine='x86_64',logical_cores=12,physical_cores=6,ram_bytes=16*1024**3,
        cpu=[dict(vendor_id='synthetic',model='synthetic',stepping='1',microcode='1')],
        distribution='Synthetic test Linux',filesystem={'fstype':'ext4'},same_filesystem=True,
        block_devices={'blockdevices':[{'path':'/dev/synthetic','type':'disk','rota':False}]},
        runtime={'observed':dict(implementation='cpython',version='3.14.4')},governors={'cpu0':'performance'},power_supplies={})
    assert platform_reasons(value)==[]
    value['governors']={}
    assert platform_reasons(value)==['unknown_governor']
    value['governors']={'cpu0':'performance'}
    value['power_supplies']={'BAT0':dict(type='Battery',present='1',status='Discharging')}
    assert platform_reasons(value)==['battery_power_or_unknown']
    value['power_supplies']={}
    value.update(block_devices=None,same_filesystem=False)
    assert set(platform_reasons(value))=={'local_ssd_unproven','unknown_or_split_filesystem'}


def test_absent_preparation_never_starts_a_process_or_creates_output(tmp_path):
    with pytest.raises(OSError):
        measure(tmp_path,tmp_path/'out',expected_preparation_sha256='0'*64)
    assert not list(tmp_path.iterdir())
