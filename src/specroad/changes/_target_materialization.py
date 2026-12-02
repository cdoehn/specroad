"""Rebuild target inputs from exact supplied publication documents, without I/O."""
from .target_model import TargetModel
from ..validation import ValidationResources
from ..model.paths import classify_path, PathClass


def materialize_target(model, documents, *, replace_plan_sources=False):
    """Combine a checked write set with unchanged, independently bound sources.

    Existing resource/configuration replacement is representation-only in the
    supported planner. TargetModel recomputes identities and profile bindings;
    this helper grants no permission to edit arbitrary resources or their values.
    """
    configuration = model.configuration_bytes
    artifacts = {d.path: d for d in model.documents}
    resources = {d.path: d for d in model.resource_files}
    plans = {} if replace_plan_sources else {s.path: s for s in model.plan_sources}
    for document in documents:
        if document.path == 'specroad.json':
            configuration = document.content
        elif classify_path(document.path, model.configuration) is PathClass.PLAN:
            from ..storage.plan_markdown import parse_plan
            plans[document.path] = parse_plan(document.content, path=document.path)
        elif (document.path in resources or
              classify_path(document.path, model.configuration) in (PathClass.ARCHIVE_OBJECT, PathClass.ATTACHMENT, PathClass.MAPPING)):
            resources[document.path] = document
        else:
            artifacts[document.path] = document
    from hashlib import sha256
    target_files = {'specroad.json': configuration, **{d.path: d.content for d in (*artifacts.values(), *resources.values())},
        **{s.path: s.source_bytes for s in plans.values()}}
    origins = [dict(row, current_sha256=None if row['path'] not in target_files else
        sha256(target_files[row['path']]).hexdigest()) for row in model.force_provenance]
    from ..model.attachments import AttachmentDescriptor
    from ..storage.json_syntax import parse_json_object
    old_declared = {a['path'] for artifact in model.artifacts for a in artifact.get('attachments', [])}
    # Explicit external bindings survive; a removed native reference stops
    # contributing to the model root without deleting its original file.
    descriptors = {a.path: a for a in model.attachment_descriptors if a.path not in old_declared}
    for document in artifacts.values():
        for value in parse_json_object(document.content).get('attachments', []):
            descriptor = AttachmentDescriptor.from_data(value)
            if descriptor.path in descriptors and descriptor != descriptors[descriptor.path]:
                from .target_values import TargetError
                raise TargetError('target_attachment_descriptor_conflict')
            descriptors[descriptor.path] = descriptor
    resources = {p: d for p, d in resources.items() if p not in old_declared or p in descriptors}
    return TargetModel(configuration, model.binding, tuple(artifacts.values()),
        profile=model.profile, resource_files=tuple(resources.values()),
        attachments=tuple(descriptors.values()), language_packages=model.language_packages,
        plan_sources=tuple(plans.values()), force_provenance=origins, **model.reservations)


def validation_resources(model):
    return ValidationResources(model.configuration_bytes, registry=model.language_registry,
        profile_resources=model.profile_resources,
        core_key=model.profile.profile_chain[0], cli_profiles=model.profile.profile_chain[1:],
        language_packages=model.language_packages)


def publication_target(preflight):
    model = preflight._model
    files = {**model.source_files, **{d.path: d.content for d in preflight.request.documents}}
    for path in preflight.request.data.get('deleted_paths', []):
        files.pop(path)
    from ..validation import ModelDocument
    return materialize_target(model, tuple(ModelDocument(p, raw) for p, raw in files.items()),
                              replace_plan_sources=True)
