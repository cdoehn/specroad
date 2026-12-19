"""Bound input enumeration and guarded block capture for read-only plan Work."""
from hashlib import sha256
import os
from pathlib import Path

from ..model.canonical import canonical_json_bytes as jcs
from ..storage.project import ProjectSource
from ..storage.resource_discovery import current_model_paths
from ..security.paths import _signature
from ..security.resource_access import opened_resource
from ..query.show import _preflight
from ..qualification.errors import require, QualificationError
from .snapshot import _locked_sources

BLOCK = 65536


def identity_binding(identity):
    # Native filesystem integers may exceed JSON's exact binary64 range.
    return [str(value) for value in identity]


def signature_binding(info):
    identity, size, modified, changed = _signature(info)
    return [identity_binding(identity), str(size), str(modified), str(changed)]


def describe(root, command, arguments, options, selection=None):
    source = ProjectSource(root)
    _preflight(source)
    model_paths = sorted(set(current_model_paths(source)) | {'specroad.json'})
    legacy = source._legacy_manifest
    paths = sorted(set(model_paths) | (set(p for p,_,_ in legacy.byte_bindings) if legacy is not None else set()))
    rows = []
    with _locked_sources({'project': source.boundary}):
        for path in paths:
            with opened_resource(source.boundary, path) as (_, info):
                rows.append(dict(path=path, size=info.st_size, signature=signature_binding(info)))
        source.check_current()
    return dict(format_version='plan-read-work-v1', command_id=command,
        arguments=arguments, options=options, selection=selection,
        project=str(source.boundary.root), root_identity=identity_binding(source.boundary._root_identity),
        project_id=source.configuration.project_id,
        configuration_sha256=sha256(source.configuration_bytes).hexdigest(), model_paths=model_paths, files=rows)


def source_for(control):
    root = Path(control['project'])
    try:
        require(root.resolve(strict=True) == root, 'plan_work_root_changed', exit_code=6)
        from ..security import ProjectBoundary
        boundary=ProjectBoundary(root)
        require(identity_binding(boundary._root_identity)==control['root_identity'],
                'plan_work_root_changed',exit_code=6)
        # A resumed capture still uses the original root. A sealed plan
        # never enters this path and can be evaluated after relocation.
        from ..cli._project_access import reserve_project
        reserve_project(boundary)
        require(sha256(boundary.read_bytes('specroad.json')).hexdigest()==control['configuration_sha256'],
                'plan_work_configuration_changed',exit_code=6)
        source = ProjectSource(root, expected_project_id=control['project_id'])
        require(identity_binding(source.boundary._root_identity)==control['root_identity'],
                'plan_work_root_changed',exit_code=6)
        require(sha256(source.configuration_bytes).hexdigest()==control['configuration_sha256'],
                'plan_work_configuration_changed',exit_code=6)
        _preflight(source)
        return source
    except FileNotFoundError as error:
        raise QualificationError('plan_work_source_missing',exit_code=6) from error


def capture(control, part):
    try:
        return _capture(control,part)
    except FileNotFoundError as error:
        raise QualificationError('plan_work_source_missing',exit_code=6) from error


def _capture(control, part):
    source = source_for(control)
    row = control['files'][part['file']]
    with _locked_sources({'project': source.boundary}):
        with opened_resource(source.boundary, row['path']) as (fd, info):
            require(signature_binding(info) == row['signature'],
                    'plan_work_source_changed', exit_code=6, path=row['path'])
            os.lseek(fd, part['offset'], os.SEEK_SET)
            pieces, remaining = [], part['length']
            while remaining:
                raw = os.read(fd, remaining)
                require(bool(raw), 'plan_work_source_truncated', exit_code=6, path=row['path'])
                pieces.append(raw); remaining -= len(raw)
            return b''.join(pieces)


def seal(control, files):
    try:
        return _seal(control, files)
    except FileNotFoundError as error:
        raise QualificationError('plan_work_source_missing', exit_code=6) from error


def _seal(control, files):
    source = source_for(control)
    with _locked_sources({'project': source.boundary}):
        names = sorted(set(current_model_paths(source)) | {'specroad.json'})
        require(names == control['model_paths'],
                'plan_work_inventory_changed', exit_code=6)
        for row in control['files']:
            with opened_resource(source.boundary, row['path']) as (_, info):
                require(signature_binding(info) == row['signature'],
                        'plan_work_source_changed', exit_code=6, path=row['path'])
        source.check_current()
    rows = [dict(path=p, size=len(raw), sha256=sha256(raw).hexdigest()) for p, raw in sorted(files.items())]
    return dict(files=rows, snapshot_sha256=sha256(jcs({'files': rows})).hexdigest())


def units(control):
    result = []
    for phase in ('capture', 'validate'):
        for index, row in enumerate(control['files']):
            for offset in range(0, max(1, row['size']), BLOCK):
                result.append(dict(key=f'{phase}:{index}:{offset}', phase=phase,
                    range=dict(file=index, offset=offset, length=min(BLOCK, row['size']-offset))))
    result.append(dict(key='seal', phase='seal', range={}))
    for index, row in enumerate(control['files']):
        if row['path'].startswith('spec/implementation-plans/') and row['path'].endswith('.md'):
            result.append(dict(key=f'scan:{index}:0', phase='scan', range=dict(file=index, window=0)))
            result.append(dict(key=f'compile:{index}', phase='compile', range=dict(file=index)))
    result.append(dict(key='evaluate', phase='evaluate', range={}))
    if control['command_id'] == 'plan.context':
        result.extend([dict(key='context_walk:0',phase='context_walk',range=dict(window=0)),
                       dict(key='context_finalize',phase='context_finalize',range={})])
    return result
