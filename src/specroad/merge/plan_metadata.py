"""Once-per-projection K.3 metadata and one original-span carrier per Plan."""
from hashlib import sha256
from ..model.canonical import canonical_json_bytes as jcs
from ..model.errors import ModelError
from ..model.plan_inventory import PlanProjectionInventory
from ..model.audit import artifact_audit
from ..changes.merge_metadata import AUDIT, merge_creation, combined_merge_audit
from ..changes.metadata_values import MetadataError
from ..storage.plan_authoring_edits import render_plan_sources
from .conflict_schema import ROLES
from .field_values import _MISSING
from .plan_fields import fields


def _target(candidate, pointer, choice):
    if choice['state'] == 'present' and choice.get('domain') != 'json-v1':
        raise MetadataError('merge_metadata_json_target_required')
    replacement = _MISSING if choice['state'] == 'absent' else choice['value']
    if not pointer:
        return fields(replacement)
    if type(candidate) is not dict:
        raise MetadataError('merge_metadata_resolution_path')
    parts = [p.replace('~1','/').replace('~0','~') for p in pointer[1:].split('/')]
    current = candidate
    for part in parts[:-1]:
        if type(current) is not dict or part not in current:
            raise MetadataError('merge_metadata_resolution_path')
        current = current[part]
    if type(current) is not dict:
        raise MetadataError('merge_metadata_resolution_path')
    if replacement is _MISSING:
        current.pop(parts[-1], None)
    else:
        current[parts[-1]] = replacement
    return candidate


def prepare_plans(plans, decisions, actors):
    if not plans.ids:
        return [], {}, []
    values, preferred, rows, conflicts = {}, {}, [], []
    for identifier in plans.ids:
        identity = {'kind':'artifact', 'id':identifier, 'version':None}
        key = jcs(identity)
        originals = plans.originals(identifier)
        candidate, failures = plans.merge(identifier)
        choices = [r for r in decisions.get(key, ()) if r['pointer'] != '/@source_spans']
        row = {'identity':identity, 'path':next(plans.sections[r][identifier][0].path
               for r in ('ours','theirs','base') if identifier in plans.sections[r]),
               'classification':'combined', 'byte_sha256':None, 'size':None}
        try:
            supplied = {r['pointer'] for r in choices}
            if any(r.pointer not in supplied for r in failures) or identifier in plans.removed_conflicts and '' not in supplied:
                raise MetadataError('merge_metadata_unresolved_field')
            for choice in choices:
                candidate = _target(candidate, choice['pointer'], choice['value'])
            if candidate is _MISSING:
                row['classification'] = 'removed'
                rows.append(row)
                continue
            if candidate.get('id') != identifier:
                raise MetadataError('merge_plan_resolution_identity')
            native = {r: None if value is _MISSING else value for r, value in originals.items()}
            merge_creation(tuple(native.values()))
            selected = plans.selected_role(identifier, candidate, bool(choices))
            if selected is not None:
                value = originals[selected]
                candidate.update({k:value[k] for k in AUDIT})
                row['classification'] = 'unchanged_ours' if selected=='ours' else 'adopt_existing'
                preferred[identifier] = selected
                if selected=='theirs':
                    from .metadata import _known_revision
                    if artifact_audit(value).revision.value < _known_revision(plans.sources, native, identifier):
                        raise MetadataError('merge_lower_known_revision')
            else:
                candidate.update(combined_merge_audit(*(native[r] for r in ROLES), resolution_actor=actors.get(key)))
            values[identifier] = candidate
        except ModelError as error:
            row['classification'] = 'conflict'
            conflicts.append({'identity':identity,'reason':error.reason})
        rows.append(row)
    files = {}
    if not conflicts:
        try:
            prefix = plans.ids[0].split('-')[0]
            PlanProjectionInventory(list(values.values()), id_prefix=prefix)
            from ..authoring.plan_operations import _groups
            from .plan_spans import originals as select_originals
            chosen, preambles = select_originals(plans, decisions, preferred)
            roots = sorted(i for i,v in values.items() if v['artifact_type']=='implementation_plan')
            groups = _groups(values, roots)
            if {v['id'] for group in groups for v in group} != set(values):
                raise MetadataError('merge_plan_unowned_projection')
            rendered = render_plan_sources((), groups, id_prefix=prefix,
                original_sections=chosen, original_preambles=preambles, allow_field_removal=True)
            actual = {p.data['id']:p.data for s in rendered for p in s.projections}
            if jcs(actual) != jcs(values):
                raise MetadataError('plan_unrequested_projection_change')
            files = {s.path:s.source_bytes for s in rendered}
            paths = {p.data['id']:s.path for s in rendered for p in s.projections}
            for row in rows:
                identity = row['identity']['id']
                if identity in paths:
                    row['path'] = paths[identity]
                    raw = files[row['path']]
                    row.update(byte_sha256=sha256(raw).hexdigest(), size=len(raw))
        except ModelError as error:
            conflicts.append({'identity':None,'reason':'merge_plan_target','detail':error.reason})
    return rows, files if not conflicts else {}, conflicts
