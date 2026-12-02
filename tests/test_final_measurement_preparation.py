"""21.y.W: small complete generator cases and genuine measurement plumbing."""
import json
import os
import sys

import pytest

from dev.final_preparation.fixtures import PRESETS, generate, records, identity
from dev.final_preparation.files import digest, encoded, inventory
from dev.final_preparation.measurement import observe_command
from dev.final_preparation.profiles import snapshot, comparison_plan, compare
from specroad.storage.plan_markdown import parse_plan
from specroad.storage.requirement import RequirementArtifact
from specroad.model.paths import artifact_path
from specroad.graph.plan_coverage import plan_coverage
from specroad.graph.plan_readiness import plan_readiness
from specroad.graph.plan_sources import check_references, projection_records
from support.final_preparation import profile


def test_native_fixture_is_reproducible_with_exact_normative_size_and_acyclic_edges(tmp_path):
    dimensions = dict(artifacts=8,relations=12,normative_bytes=32768)
    first = generate(tmp_path/'first',**dimensions)
    second = generate(tmp_path/'second',**dimensions)
    assert first == second and inventory(tmp_path/'first') == inventory(tmp_path/'second')
    assert first['normative_bytes'] == 32768 and first['record_count'] == 8
    assert first['fixture_sha256'] == digest(encoded(first['files']))
    values = records(**dimensions)
    for value in values[1:]:
        path = artifact_path('requirement', value['id'], 'SR')
        raw = (tmp_path/'first/project'/path).read_bytes()
        requirement = RequirementArtifact(raw, path=path)
        assert requirement.source_bytes == raw and requirement.data == value
    edges = [(v['id'],r['target']) for v in values for r in v['relations']]
    assert len(edges) == len(set(edges)) == 12
    assert all(target < source for source,target in edges)
    assert sum(len((tmp_path/'first/project'/p).read_bytes()) for p in first['files'] if p.startswith('spec/')) == 32768
    assert first['synthetic'] and not first['release_accepted']


def test_real_markdown_contains_deep_hierarchy_overlap_and_cross_plan_prerequisites(tmp_path):
    value = generate(tmp_path/'plans',artifacts=4,relations=0,normative_bytes=0,plans=2,depth=8,overlap=2)
    project = tmp_path/'plans/project'
    parsed = [parse_plan(p.read_bytes(),path=p.relative_to(project).as_posix(),id_prefix='SR')
              for p in sorted(project.rglob('*.md'))]
    assert len(parsed) == 2 and all(len(p.projections) == 9 for p in parsed)
    values = [json.loads(p.read_bytes()) for p in project.glob('spec/requirements/*.json')]
    values += [v.data for p in parsed for v in p.projections]
    check_references(projection_records([v.data for p in parsed for v in p.projections]))
    readiness = plan_readiness(values,identity('PENTRY',16))
    assert not readiness['ready'] and not readiness['invalid_graph']
    assert identity('PENTRY',8) in {row['artifact_id'] for row in readiness['blockers']}
    coverage = plan_coverage(values,[identity('IPLAN',1),identity('IPLAN',2)])
    assert coverage['total_requirements'] == 3 and coverage['counts']['assigned'] == 2
    assert coverage['current_full_percent'] == 0 and coverage['invalid_references'] == []
    leaves = [v for v in values if v.get('entry_kind') == 'commit']
    assert len(leaves) == 2
    assert {b['requirement_id'] for b in leaves[0]['requirement_bindings']} == {
        identity('REQ',1),identity('REQ',2)} == {b['requirement_id'] for b in leaves[1]['requirement_bindings']}
    assert value['plan_projection_count'] == 18


def test_reference_dimensions_are_not_scaled_down_for_tests():
    assert PRESETS['standard-small'] == dict(artifacts=1000,relations=5000,normative_bytes=10*1024**2)
    assert PRESETS['standard-large'] == dict(artifacts=10000,relations=50000,normative_bytes=100*1024**2)
    assert PRESETS['plans-deep']['depth'] == 1100
    assert PRESETS['plans-many']['plans'] == 256


def test_comparison_preserves_originals_and_reports_each_measured_phase(tmp_path):
    left,run = profile(tmp_path/'before',elapsed=100)
    right,_ = profile(tmp_path/'after',elapsed=50)
    originals = (left.read_bytes(),right.read_bytes())
    before,after = snapshot(left,run),snapshot(right,run)
    result = compare(before,after)
    assert result['comparable'] and not result['uninstrumented_benchmark'] and not result['release_accepted']
    assert result['tests'] == [dict(test_id='test_example',before_ns=dict(setup=100,call=100,teardown=100),
        after_ns=dict(setup=50,call=50,teardown=50),delta_ns=dict(setup=-50,call=-50,teardown=-50),speedup_percent=50.0)]
    pending = comparison_plan(before)
    assert pending['measurement_status'] == 'pending_authorized_run' and pending['speedup_percent'] is None
    assert pending['selection'] == ['tests/test_example.py::test_example']
    assert (left.read_bytes(),right.read_bytes()) == originals


@pytest.mark.parametrize('code',[0,7])
def test_one_actual_process_retains_stdout_stderr_cpu_wall_and_rss_without_retry(tmp_path,code):
    command = [sys.executable,'-I','-B','-c',
        'import sys; print("complete output"); print("diagnostic",file=sys.stderr); raise SystemExit('+str(code)+')']
    result = observe_command(command,tmp_path,dict(os.environ,LC_ALL='C',TZ='UTC'))
    assert result['exit_code'] == code and result['wall_ns'] > 0 and result['cpu_seconds'] >= 0
    assert result['maxrss_bytes'] > 0
    assert (tmp_path/'stdout').read_bytes() == b'complete output\n'
    assert (tmp_path/'stderr').read_bytes() == b'diagnostic\n'
    assert set(result['files']) == {'stdout','stderr','time.txt','environment-samples.json'}
    assert type(result['invalid_window_reasons']) is list


def test_preparation_binds_actual_build_fixture_and_unexecuted_recipe(tmp_path,monkeypatch):
    from pathlib import Path
    from dev.final_preparation.measurement import prepare,check_preparation
    # Exercise the actual pipeline with its complete eight-record generator
    # case; the published 1k/10k reference presets remain unchanged.
    monkeypatch.setitem(PRESETS,'test-small',dict(artifacts=8,relations=12,normative_bytes=32768))
    root=Path(__file__).resolve().parents[1]
    result=prepare(root,tmp_path/'prepared','test-small')
    stored,binding=check_preparation(tmp_path/'prepared')
    assert stored==result and binding==digest((tmp_path/'prepared/preparation.json').read_bytes())
    assert result['trials']==['warmup','run-1','run-2','run-3','run-4','run-5']
    assert result['measurement_status']=='not_run' and result['final_acceptance']=='pending'
    assert result['distributions']==['module','pyz'] and len(result['runtimes'])==5
    assert (tmp_path/'prepared/distribution/module/specroad/_build.py').is_file()
    assert not result['release_accepted']
    (tmp_path/'prepared/fixture/project/specroad.json').write_bytes(b'{}')
    with pytest.raises(ValueError):check_preparation(tmp_path/'prepared')
