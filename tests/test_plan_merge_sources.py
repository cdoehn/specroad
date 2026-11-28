"""21.m.W: original Plan carriers survive complete local and pinned Git capture."""
from copy import deepcopy
from hashlib import sha256
import json

import pytest

from specroad.merge import SourceRequest, SourceSnapshot, load_merge_sources
from specroad.model.canonical import canonical_json_bytes
from specroad.model.errors import ModelError
from specroad.security import SafetyViolation
from support.git_objects import GitFixture
from support.merge_target import small_seed
from support.model import put
from support.plan_merge import PLAN, PATH, carriers, initial
from support.plan_sources import token
from support.read_only import inventory
from test_merge_sources import read_only_sources


def source_files(root):
    files = small_seed(root)
    configuration = json.loads(files['specroad.json'])
    configuration['schema_version'] = '0.3.0'
    files['specroad.json'] = canonical_json_bytes(configuration)
    files.update(carriers(initial()))
    return files


def request(root, kind, files):
    if kind == 'git':
        fixture = GitFixture(root)
        commit = fixture.commit(files)
        # The selected commit is the only source, even with a misleading tree.
        put(root, PATH, b'not the selected Plan')
        return SourceRequest(root, 'git', commit)
    root.mkdir()
    for path, raw in files.items():
        put(root, path, raw)
    return SourceRequest(root)


@pytest.mark.parametrize('kind', ('local', 'git'))
@pytest.mark.parametrize('position', range(3))
def test_original_plan_carrier_and_native_root_in_every_merge_role(tmp_path, kind, position):
    files = source_files(tmp_path / 'seed')
    local = request(tmp_path / 'local', 'local', files)
    selected = request(tmp_path / 'selected', kind, files)
    requests = [local] * 3
    requests[position] = selected
    before = inventory(tmp_path)
    with read_only_sources():
        sources = load_merge_sources(*requests)
        for source in (sources.base, sources.ours, sources.theirs):
            source.verify_current()
    assert inventory(tmp_path) == before
    snapshots = (sources.base, sources.ours, sources.theirs)
    assert snapshots[position].kind == kind
    assert len({s.binding['model_root_sha256'] for s in snapshots}) == 1
    for source in snapshots:
        assert source.files == files
        rows = [r for r in source.binding['resources'] if r['path'] == PATH]
        assert rows == [{'path': PATH, 'size': len(files[PATH]),
                         'sha256': sha256(files[PATH]).hexdigest()}]
        assert not any(source.binding[key] for key in (
            'atomic_snapshot', 'full_semantic_validation', 'approval_granted', 'write_authorized'))


@pytest.mark.parametrize('change', ('edit', 'remove', 'add'))
def test_local_plan_originals_and_membership_are_reobserved(tmp_path, change):
    files = source_files(tmp_path / 'seed')
    selected = request(tmp_path / 'local', 'local', files)
    with read_only_sources():
        source = SourceSnapshot(selected)
    if change == 'edit':
        put(selected.root, PATH, files[PATH] + b'\n')
    elif change == 'remove':
        (selected.root / PATH).unlink()
    else:
        value = deepcopy(initial()[PLAN])
        value.update(id='SR-IPLAN-' + token(51), children=[])
        for path, raw in carriers({value['id']: value}).items():
            put(selected.root, path, raw)
    before = inventory(tmp_path)
    with read_only_sources(), pytest.raises(ModelError):
        source.verify_current()
    assert inventory(tmp_path) == before
    assert source.files == files


@pytest.mark.parametrize('kind', ('local', 'git'))
def test_invalid_plan_original_is_rejected_instead_of_silently_omitted(tmp_path, kind):
    files = source_files(tmp_path / 'seed')
    files[PATH] = b'not a native Plan source\n'
    selected = request(tmp_path / 'source', kind, files)
    before = inventory(tmp_path)
    with read_only_sources(), pytest.raises(ModelError):
        SourceSnapshot(selected)
    assert inventory(tmp_path) == before


@pytest.mark.parametrize('kind', ('local', 'git'))
def test_plan_source_requires_the_project_migration_in_both_readers(tmp_path, kind):
    files = source_files(tmp_path / 'seed')
    configuration = json.loads(files['specroad.json'])
    configuration['schema_version'] = '0.2.0'
    files['specroad.json'] = canonical_json_bytes(configuration)
    selected = request(tmp_path / 'source', kind, files)
    before = inventory(tmp_path)
    with read_only_sources(), pytest.raises(ModelError) as failure:
        SourceSnapshot(selected)
    assert failure.value.reason == 'plan_project_migration_required'
    assert inventory(tmp_path) == before


@pytest.mark.parametrize('kind', ('local', 'git'))
def test_plan_symlink_cannot_substitute_the_bound_carrier(tmp_path, kind):
    files = source_files(tmp_path / 'seed')
    if kind == 'git':
        fixture = GitFixture(tmp_path / 'source')
        objects = {**files, PATH: ('120000', b'../../foreign.md')}
        selected = SourceRequest(fixture.root, 'git', fixture.commit(objects))
    else:
        selected = request(tmp_path / 'source', kind, files)
        (selected.root / PATH).unlink()
        (selected.root / PATH).symlink_to(tmp_path / 'foreign.md')
        (tmp_path / 'foreign.md').write_bytes(files[PATH])
    before = inventory(tmp_path)
    with read_only_sources(), pytest.raises(SafetyViolation):
        SourceSnapshot(selected)
    assert inventory(tmp_path) == before
