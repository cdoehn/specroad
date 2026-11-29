"""Complete selected values, using native scope and fresh read observations."""
from ..changes._patch_pointer import _pointer
from ..model.errors import ModelError
from ..bundles.errors import BundleError
from ..cli.results import OperationFailure
from ..security import SafetyViolation
from ..srx.errors import SrxError
from ..srx import MISSING
from ..srx.pointers import resolve_tokens
from ._request_values import SUBJECT_BINDING
from ._values import AnalyzerError, decode, digest, encoded, require
from .identities import prepare_analysis_id
from .requests import create_request
from ._subject_source import _observe, _finish, _selected
from ._plan_context import DEFAULT_FIELDS, default_fields, source_resources, combined_context








def _read_subjects(root, subject_ids, pointers, configuration_id, native_plans):
    source, snapshot, records = _observe(root)
    subjects = []
    selected = _selected(source, snapshot, records, subject_ids, configuration_id)
    for record in selected:
        artifact = record.data
        fields = pointers if pointers is not None else [(p, _pointer(p, '/field_pointers'))
            for p in default_fields(artifact['id'])]
        for pointer, tokens in fields:
            value = resolve_tokens(artifact, tokens, rule_id='analyzer-subject', at=pointer)
            require(value is not MISSING, 'analyzer_subject_pointer_missing', pointer)
            subject = dict(artifact_id=artifact['id'], artifact_revision=artifact['revision'],
                artifact_sha256=digest(artifact), field_pointer=pointer, value=value,
                value_sha256=digest(value), declared_language=artifact.get('language'))
            subject['subject_key'] = digest({k:subject[k] for k in SUBJECT_BINDING})
            if 'normative_force' in artifact:
                subject['normative_force'] = artifact['normative_force']
            subjects.append(subject)
    resources = source_resources(source, selected) if native_plans else []
    _finish(source, snapshot)
    return subjects, resources


def request_from_project(root, *, analyzers, settings, subject_ids=None,
                         field_pointers=DEFAULT_FIELDS, configuration_id=None,
                         context=(), extensions=None, analysis_id=None):
    """Select full values, never a page/sample. Context is supplied JSON, not paths.

    Default membership is every requirement in the native selected scope. A
    verified partial remains bounded by its manifest; it is not a whole project.
    This reader grants no worker execution, write, evidence or approval rights.
    """
    return _project_request(root, analyzers=analyzers, settings=settings, subject_ids=subject_ids,
        field_pointers=field_pointers, configuration_id=configuration_id, context=context,
        extensions=extensions, analysis_id=analysis_id, native_plans=True)


def _project_request(root, *, analyzers, settings, subject_ids=None,
                     field_pointers=DEFAULT_FIELDS, configuration_id=None,
                     context=(), extensions=None, analysis_id=None, native_plans):
    identity = prepare_analysis_id(analysis_id)
    pointers = None
    if field_pointers is not DEFAULT_FIELDS:
        require(type(field_pointers) in (list, tuple) and bool(field_pointers),
                'analyzer_pointer_selection_required', exit_code=2)
        require(all(type(p) is str for p in field_pointers), 'analyzer_invalid_pointer', exit_code=2)
        require(len(set(field_pointers)) == len(field_pointers), 'analyzer_duplicate_pointer', exit_code=2)
        try:
            pointers = [(p, _pointer(p, '/field_pointers')) for p in sorted(field_pointers)]
        except ModelError as error:
            raise AnalyzerError(error.reason, pointer=error.pointer, exit_code=2) from error
    if subject_ids is not None:
        require(type(subject_ids) in (list, tuple) and bool(subject_ids)
                and all(type(i) is str for i in subject_ids), 'analyzer_invalid_selection', exit_code=2)
        require(len(set(subject_ids)) == len(subject_ids), 'analyzer_duplicate_selection', exit_code=2)
        subject_ids = tuple(subject_ids)
    require(type(context) in (list, tuple), 'analyzer_context_array_required', exit_code=2)
    # Own caller data before hashing or returning any nested value.
    supplied = decode(encoded(dict(analyzers=analyzers, settings=settings,
        resources=list(context), extensions={} if extensions is None else extensions)))
    try:
        subjects, native = _read_subjects(root, subject_ids, pointers, configuration_id, native_plans)
    except AnalyzerError:
        raise
    except (ModelError, BundleError, SrxError) as error:
        changed = {'configuration_changed', 'relation_source_changed', 'relation_index_project_mismatch',
            'relation_index_membership_changed', 'relation_index_source_changed',
            'show_source_changed', 'show_source_disappeared', 'bundle_partial_read_changed'}
        code = 6 if error.reason in changed else getattr(error, 'exit_code', 3)
        raise AnalyzerError(error.reason, pointer=getattr(error, 'pointer', ''), exit_code=code) from error
    except OperationFailure as error:
        raise AnalyzerError('analyzer_project_preflight_failed', exit_code=int(error.kind)) from error
    except SafetyViolation as error:
        raise AnalyzerError('analyzer_project_security_boundary', exit_code=7) from error
    except OSError as error:
        raise AnalyzerError('analyzer_project_environment', exit_code=5) from error
    return create_request(analyzers=supplied['analyzers'], subjects=subjects,
        context=dict(resources=combined_context(supplied['resources'], native), subject_keys=sorted(s['subject_key'] for s in subjects)),
        settings=supplied['settings'], extensions=supplied['extensions'], analysis_id=identity)
