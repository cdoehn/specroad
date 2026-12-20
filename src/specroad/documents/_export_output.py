"""Create one complete generated plan or view file using the native atomic writer."""
from contextlib import ExitStack
from hashlib import sha256
import os
import secrets

from ..changes._lock_files import LockFiles
from ..changes._publication_io import replace_bound_image
from ..changes._staging_files import _write_new
from ..changes.target_model import TargetModel
from ..security import paths as guards
from ..storage.project import ProjectSource
from .exports import ViewExportError, export_view
from ._export_targets import _check_external, _check_source, _output_boundary, _target_path


def write_view_export(model, view_id, *, source, path, output_format='json',
                      configuration_id=None, output_root=None):
    """Publish complete snapshot-derived bytes to one explicitly chosen new file."""
    if type(model) is not TargetModel or type(source) is not ProjectSource:
        raise ViewExportError('view_export_model_and_source_required')
    model = model.snapshot()

    _check_source(model, source)
    path, parts = _target_path(path, source, output_root)
    boundary = _output_boundary(output_root, source)

    raw = export_view(model, view_id, output_format=output_format, configuration_id=configuration_id)
    return _publish(raw, source, path, parts, boundary, output_root,
                    lambda: _check_source(model, source), kind='view-export-publication-v1')


def write_plan_export(snapshot, data, raw, output_format, path, output_root, *, branding=True):
    from .._plan_formats import MEDIA_TYPES
    from ..model.paths import project_path
    from ..query.show import _preflight
    source = snapshot.source
    path = project_path(path)
    if output_root is None and '/' not in path:
        path = source.configuration.generated_path + '/' + path
    path, parts = _target_path(path, source, output_root)
    boundary = _output_boundary(output_root, source)

    def verify():
        snapshot.verify_current()
        _preflight(source)

    verify()
    if raw is None:
        # Refuse a taken or inaccessible target before starting an office process.
        # The publication path checks the same destination again before linking.
        with LockFiles(boundary.root) as files:
            if files.boundary._root_identity != boundary._root_identity:
                raise ViewExportError('view_export_directory_changed', path=path, exit_code=6)
            with files.directory(parts[:-1]) as directory:
                if directory is not None:
                    _require_absent(directory, parts[-1], path)
                elif output_root is not None:
                    raise ViewExportError('view_export_directory_required', path=path, exit_code=5)
        from ._plan_office import office_bytes
        raw = office_bytes(data, output_format, source.boundary.root, branding=branding)
    publication = _publish(raw, source, path, parts, boundary, output_root, verify,
                           kind='plan-export-publication-v1', create_directories=output_root is None)
    return {**publication, 'format': output_format, 'media_type': MEDIA_TYPES[output_format]}


def _require_absent(directory, name, path):
    try:
        os.stat(name, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return
    raise ViewExportError('view_export_target_exists', path=path, exit_code=6)


def _publish(raw, source, path, parts, boundary, output_root, verify, *, kind, create_directories=False):
    def check_location():
        verify()
        boundary._check_root()
        if output_root is not None:
            _check_external(boundary, source)

    digest = sha256(raw).hexdigest()
    with ExitStack() as stack:
        files = stack.enter_context(LockFiles(boundary.root))
        if files.boundary._root_identity != boundary._root_identity:
            raise ViewExportError('view_export_directory_changed', path=path, exit_code=6)
        if create_directories:
            from ..changes.normal_access import normal_read_mutex
            files.acquire()
            stack.enter_context(normal_read_mutex(files))
            check_location()
        with files.directory(parts[:-1], create=create_directories) as directory:
            if directory is None:
                raise ViewExportError('view_export_directory_required', path=path, exit_code=5)

            def check_directory():
                check_location()
                with files.directory(parts[:-1]) as current:
                    if (current is None or guards._identity(os.fstat(current))
                            != guards._identity(os.fstat(directory))):
                        raise ViewExportError('view_export_directory_changed', path=path, exit_code=6)

            def check_target():
                check_directory()
                _require_absent(directory, parts[-1], path)

            check_target()
            pending = '.view-export-' + secrets.token_hex(16) + '.tmp'
            identity = _write_new(directory, pending, raw)
            try:
                replace_bound_image(directory, pending, directory, parts[-1],
                    size=len(raw), digest=digest, identity=identity, create_only=True,
                    source_changed=lambda: ViewExportError('view_export_image_changed', path=path, exit_code=6),
                    before_replace=check_target)
            except FileExistsError as error:
                raise ViewExportError('view_export_target_exists', path=path, exit_code=6) from error
            check_directory()
    return {'format_version': 1, 'kind': kind,
        'path': path if output_root is None else str(boundary.root / path),
        'size': len(raw), 'sha256': digest, 'generated': True,
        'normative': False, 'source_validation_scope': 'supplied_snapshot',
        'full_validation_passed': False, 'approval_granted': False}
