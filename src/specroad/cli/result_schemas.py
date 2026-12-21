"""Local schema resources for implemented output contracts, not approval gates.

The typed producers retain cross-field/semantic and publication-integrity checks.
Schemas cover their serialized field shapes; arbitrary result, project, environment
or schema-document objects stay passive JSON data. No remote resolution exists.
"""
from ..model._schema import validate_builtin
from ..model.schema_identity import CATEGORIES, DIALECT, ENVELOPE_ID, RESULT_IDS
from .results import FORMAT_VERSION, ResultStatus
from ..diagnostics import diagnostic_schema


def _object(properties, required=None, extra=False):
    return {"type": "object", "properties": properties,
            "required": sorted(properties if required is None else required), "additionalProperties": extra}


def _array(schema):
    return {"type": "array", "items": schema}


def _nullable(schema):
    return {"anyOf": [{"type": "null"}, schema]}


def _opening_manifest_schema():
    from ..transport import _contract
    from .._metadata import __version__
    patchharbor = {name: {'const': value} for name, value in _contract.handoff_descriptor().items()}
    for field in ('integration_contract_version', 'snapshot_contract_version'):
        patchharbor[field]['type'] = 'integer'
    text = {'type': 'string', 'minLength': 1}
    sha = {'type': 'string', 'pattern': r'^[0-9a-f]{64}(?![\s\S])'}
    platforms = {'supported_cpython': {'const': ['3.10', '3.11', '3.12', '3.13', '3.14']},
                 'platform_profile': {'const': 'linux-x86_64'}}
    return _object({'format_version': {'const': 'specroad-ai-handoff-v1'}, 'package_id': sha,
        'direction': {'const': 'outbound'}, 'runtime_profile': {'const': 'python-present'},
        'project_id': text, 'project_path': text, 'model_root_sha256': sha,
        'scope_descriptor': {'const': {'scope_version': 'scope-v1', 'scope_kind': 'project',
            'selector': {}, 'configuration_id': None, 'closure_profile': 'core-closure-v1',
            'boundary_policy': 'closed'}},
        'reference': _object({'path': {'const': 'reference/result.zip'}, 'sha256': sha,
            'repo_id': {'type': 'string', 'pattern': r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}(?![\s\S])'},
            'base_commit': {'type': 'string', 'pattern': r'^(?:[0-9a-f]{40}|[0-9a-f]{64})(?![\s\S])'},
            'state_fingerprint': {'type': 'string', 'pattern': r'^[0-9a-f]{16}(?![\s\S])'},
            'fingerprint_algorithm': {'const': 'patchharbor-state-v1'}}),
        'runtimes': _object({'specroad': _object({**platforms,
            'path': {'const': 'runtime/specroad.pyz'}, 'tool_version': {'const': __version__},
            'artifact_sha256': sha, 'build_sha256': sha,
            'build_hash_algorithm': {'const': 'specroad-dev-payload-v1'}}),
            'patchharbor': _object(patchharbor)}),
        'entries': _array(_object({'path': {'enum': ['project/project.zip', 'reference/result.zip', 'runtime/specroad.pyz']},
                                  'size': {'type': 'integer', 'minimum': 0}, 'sha256': sha}))})


def _with_currentness(schema, *, comparison=False):
    """Optional native read observation; legacy payloads keep their contract."""
    text = {'type': 'string'}
    sha = {'type': 'string', 'pattern': r'^[0-9a-f]{64}(?![\s\S])'}
    observation = _object({
        'format_version': {'const': 'currentness-read-input-v1'},
        'validation_scope': {'const': 'supplied_model_and_native_observations'},
        'project_id': text, 'input_sha256': sha, 'project_configuration_sha256': sha,
        'record_bindings': _array(_object({'id': text, 'sha256': sha})),
        'verification_summary': {'type': 'object'}, 'coverage': {'type': 'object'},
        'coverage_sha256': sha, 'code_states': _array({'type': 'object'}),
        'relation_reviews': {'type': 'object'},
        'review_groups': _object({state: _object({'relation_ids': _array(text), 'affected_ids': _array(text)})
                                 for state in ('current', 'unreviewed', 'suspect', 'invalid')}),
        **{name: {'const': False} for name in ('project_files_verified', 'atomic_snapshot',
            'external_run_verified', 'release_readiness_evaluated', 'source_code_executed',
            'write_authorized', 'approval_granted')}})
    bound = _object({'sha256': sha, 'observation': observation})
    schema['properties']['currentness'] = (_object({'before': bound, 'after': bound,
        'changed': {'type': 'boolean'}}) if comparison else bound)
    if comparison:
        schema['properties']['currentness_inputs'] = _object({'before_sha256': sha, 'after_sha256': sha})
        schema['properties']['evidence_currency'] = {'anyOf': [
            _object({'state': {'const': 'not_evaluated'}}),
            _object({'state': {'const': 'compared'}, 'before_sha256': sha, 'after_sha256': sha})]}
    return schema


def _source_map_report():
    name = {'type': 'string', 'minLength': 1}
    line = {'type': 'integer', 'minimum': 1}
    entry = _object({
        'entry': name, 'target': name, 'start_line': line, 'end_line': line,
        'status': {'enum': ['content_changed', 'provenance_only', 'unchanged']},
        'changed_inputs': _array({'enum': ['region', 'parents', 'dependencies', 'method']})})
    entry['properties']['migration'] = {'enum': ['attach', 'already_bound']}
    report = _object({'format_version': {'const': 'specroad-source-map-v1'}, 'source_id': name,
                    'file_sha256': {'type': 'string', 'pattern': '^[0-9a-f]{64}$'},
                    'inventory_changed': {'type': 'boolean'}, 'entries': _array(entry)})
    count = {'type': 'integer', 'minimum': 0}
    report['properties']['migration'] = _object({
        'method': {'const': 'file-sha256-v1'}, 'attach': count, 'already_bound': count})
    return report


def _readiness_gates(sha, text):
    """The coverage observation owns both groups. Other gates use distinct observations."""
    shared = {'historical_other_state': 'evaluated_subject_mismatch', 'unbound': 'run_context_missing'}

    def rows(disposition):
        reasons = {'const': [shared[disposition]]} if disposition in shared else _array(text)
        return _array(_object({'evidence_id': text, 'source_sha256': sha, 'artifact_sha256': sha,
            'disposition': {'const': disposition}, 'reasons': reasons,
            'missing_subject_ids': _array(text) if disposition == 'unselected' else {'const': []}}))

    def references(active):
        # Match emptiness and the exact ordered references without revalidating row bodies.
        groups = {name: {'not': {'const': []}} if name in active else {'const': []} for name in shared}
        check = _object({'exclusion_group_ids': {'const': active}}, extra=True)
        return _object({'exclusion_groups': _object(groups), 'checks': _array(check)}, extra=True)

    names = list(shared)
    check = _object({'exclusion_group_ids': _array(text),
                     'excluded_evidence': rows('unselected')}, extra=True)
    assessment = _object({'format_version': {'const': 'verification-run-assessment-v2'},
        'exclusion_groups': _object({key: rows(key) for key in shared}), 'checks': _array(check)}, extra=True)
    assessment['anyOf'] = [references(active) for active in ([], names[:1], names[1:], names)]
    replacements = _object({'assessment': assessment, 'assessment_sha256': sha}, extra=True)
    aggregation = _object({'replacement_assessment': replacements,
                           'replacement_assessment_sha256': sha}, extra=True)
    observation = _object({'format_version': {'const': 'verification-coverage-v1'},
                           'aggregation': aggregation}, extra=True)
    # Scope errors can leave coverage without an observation. Required-check
    # and planning bindings have different shapes in the same gate.
    binding = _object({'observation': observation, 'sha256': sha}, required=(), extra=True)
    binding['dependentRequired'] = {'observation': ['sha256']}
    coverage = _object({'gate_id': {'const': 'coverage'}, 'evidence_bindings': _array(binding)}, extra=True)
    other = _object({'gate_id': {'not': {'const': 'coverage'}},
                     'evidence_bindings': _array({'type': 'object'})}, extra=True)
    return _array({'anyOf': [coverage, other]})


def _release_explanation(sha, text, count):
    """The optional work list has no power to change the eight-gate decision."""
    flag, obj = {'type': 'boolean'}, {'type': 'object'}
    optional = _nullable(text)
    kind = {'enum': ['artifact', 'resource']}
    path = _object({'kind': kind, 'id': text, 'pointer': text,
        'via': {'enum': ['seed', 'incoming_seed', 'relation', 'review', 'dependency']},
        'parent': _nullable(_object({'kind': kind, 'identity': text})),
        'relation_id': optional, 'relation_type': optional})
    proof = _object({'id': text, 'selected': flag, 'reviewer': _nullable(obj),
        'decision': text, 'created_at': text, 'reviewed_at': optional, 'reason': optional})
    proof['properties']['review_binding_sha256'] = sha
    review = _object({'review_id': text, 'decision': text, 'reviewer': obj, 'reviewed_at': text})
    evidence = _object({'id': text, 'producer': _nullable(obj), 'result': text, 'freshness': text,
                        'reasons': _array(text)})
    profile_review = _object({'review_id': text, 'kind': text, 'status': text})
    run = _object({'id': text, 'result': text, 'reason': text, 'evidence': _array(evidence)})
    key = _object({'subject_artifact_id': text, 'contract_id': text, 'test_id': optional,
                   'check_id': text})

    def group(fields, identity=text):
        item = _object({'id': identity, 'subject_id': optional, 'status': text, 'open': flag,
                        'reasons': _array(text), 'required_actor': optional,
                        'next_action': optional, **fields})
        return _object({'total': count, 'open_count': count, 'by_status': _object({}, extra=count),
                        'items': _array(item)})

    groups = _object({
        'approvals': group({'artifact_type': text, 'maturity': text, 'finding_indices': _array(count)}),
        'relations': group({'relation_type': text, 'target_id': text, 'review': _nullable(proof),
            'finding_indices': _array(count), 'review_in_scope': _nullable(flag),
            'external_dependency': _nullable(flag),
            'status': {'enum': ['current', 'missing', 'stale', 'invalid', 'rejected']}}),
        'risks': group({'risk_status': text, 'impact': _nullable({'anyOf': [text, {'type': 'number'}]}),
            'mitigation_ids': _array(text), 'check_ids': _array(sha), 'acceptance_rationale': optional,
            'decision': optional, 'decision_reason': optional, 'review_verified': flag,
            'review': _nullable(review), 'finding_indices': _array(count)}),
        'checks': group({'key': key, 'runs': _array(run)}, sha),
        'other': group({'gate_id': text, 'finding_indices': _array(count),
                        'profile_reviews': _array(profile_review)}, sha),
    })
    return _object({'format_version': {'const': 'release-obligations-v1'}, 'input_sha256': sha,
        'provisional': flag, 'provisional_reasons': _array(text), 'scope_paths': _array(path),
        'scope_error': _nullable(_object({'reason': text, 'diagnostic': obj})),
        'groups': groups, 'approval_granted': {'const': False}, 'write_authorized': {'const': False}})


def _external_runs(sha, text):
    producer_type = {'enum': ['ci', 'tool', 'monitoring']}
    producer = {'producer_type': producer_type, 'producer_id': text}
    grant = _object(dict(authority_id=text, grant_id=text, target_sha256=sha, file_sha256=sha,
                         valid_from=text, expires_at=text, revoked={'const': False}, **producer))
    key = _object(dict(subject_artifact_id=text, contract_id=text, check_id=text, test_id=_nullable(text)))
    item = _object(dict(evidence_id=text, record_sha256=sha, producer=_object(producer),
                        produced_at=text, result=text, freshness=text))
    assignment = _object(dict(slot_sha256=sha, key=key, run_id=text, evidence=_array(item),
                              machine_verified={'type': 'boolean'}, result=text, reason=text))
    superseded = _object(dict(slot_sha256=sha, key=key, run_id=text, evidence=_array(item),
                              machine_verified={'const': False}, evidence_set_sha256=sha,
                              terminal_run_ids=_array(text)))
    return _object(dict(format_version={'const': 'external-runs-v1'}, file_sha256=sha,
                        target_sha256=sha, grant=_nullable(grant), reasons=_array(text),
                        status={'enum': ['verified', 'blocked', 'rejected']},
                        relation_rules_sha256=_nullable(sha), superseded=_array(superseded),
                        assignments=_array(assignment)))


def _fields(schema_id):
    text = {"type": "string"}; nonempty = {"type": "string", "minLength": 1}
    obj = {"type": "object"}; boolean = {"type": "boolean"}
    count = {"type": "integer", "minimum": 0}
    strings = _array(text)
    sha = {"type": "string", "pattern": r"^[0-9a-f]{64}(?![\s\S])"}
    if schema_id == 'raw-import-command-v1':
        return _object({'format_version': {'const': schema_id}, 'plan': {'type': 'object'},
            'plan_sha256': {'type': 'string', 'pattern': r'^[0-9a-f]{64}(?![\s\S])'},
            'project_writes_performed': {'const': False}, 'approval_granted': {'const': False}})
    if schema_id == 'raw-import-execution-v1':
        return _object({'format_version': {'const': schema_id}, 'input_parsed': {'type': 'boolean'},
            'source_sha256': {'type': 'string', 'pattern': r'^[0-9a-f]{64}(?![\s\S])'},
            'historical_completion': {'type': 'boolean'}, 'import_completed': {'type': 'boolean'},
            'outcome': {'type': 'object'}, 'approval_granted': {'const': False}})
    if schema_id in ('proposal-authoring-v1', 'proposal-show-v1'):
        return _object({'format_version': {'const': schema_id}, 'proposal': obj,
            'approval_granted': {'const': False}, 'write_authorized': {'const': False}}, extra=True)
    if schema_id == 'release-readiness-v2':
        from ..model._release_profiles import PROFILE_NAMES
        result = _object({'format_version': {'const': schema_id}, 'input_sha256': sha,
            'ready': boolean, 'status': {'enum': ['ready', 'blocked', 'incomplete']},
            'gates': _readiness_gates(sha, nonempty),
            'approval_granted': {'const': False}, 'write_authorized': {'const': False}}, extra=True)
        role = {'enum': ['self_review', 'ai_review', 'independent_review']}
        profile_name = {'enum': list(PROFILE_NAMES)}
        claim = {'review_id': nonempty, 'reviewer': obj, 'target_sha256': sha, 'reason': nonempty,
            'reviewed_at': nonempty, 'sha256': sha, 'decision': {'enum': ['confirmed', 'rejected']},
            'status': nonempty}
        review = {'anyOf': [
            _object({**claim, 'kind': role}),
            _object({**claim, 'kind': {'const': 'activation'}, 'profile': profile_name}),
            _object({**claim, 'kind': {'const': 'exception'}, 'profile': profile_name,
                     'rule': {'const': 'release_review'}, 'expires_at': nonempty}),
        ]}
        rule = _object({'version': nonempty, 'required': role, 'exception_allowed': boolean})
        decision = _object({'profile': _nullable(profile_name),
            'origin': {'enum': ['stored', 'preview']}, 'policy_sha256': sha,
            'release_id': nonempty, 'release_version': _nullable(nonempty), 'scope_descriptor': obj,
            'configuration_sha256': _nullable(sha), 'target_sha256': _nullable(sha),
            'build_sha256': _nullable(sha), 'gate_statuses': obj, 'technical_passed': boolean,
            'evidence_ids': strings,
            'reviews': _array(review), 'independent_confirmation_open': boolean,
            'allowing_reasons': strings, 'blocking_reasons': strings, 'eligible': boolean,
            'rule': _nullable(rule), 'confirmed': obj, 'exception_ids': strings,
            'review_open': boolean, 'supplemental_blockers': strings, 'supplemental_reasons': strings})
        result['properties']['explanation'] = _release_explanation(sha, nonempty, count)
        result['properties']['external_runs'] = _external_runs(sha, nonempty)
        result['properties']['profile_decision'] = decision
        result['properties']['profile_preview'] = _object({'activated': {'const': False},
            'input_sha256': sha, 'active': decision, 'candidate': decision})
        return result
    if schema_id == 'verification-coverage-v1':
        return _object({'format_version': {'const': schema_id}, 'input_sha256': sha,
            'approval_granted': {'const': False}, 'write_authorized': {'const': False}}, extra=True)
    if schema_id == 'native-lint-v1':
        return _object({'format_version': {'const': 'native-lint-v1'}, 'checked_ids': _array(nonempty),
            'checks_complete': boolean, 'exit_code': count, 'diagnostics': _array(obj),
            'core': obj, 'native_findings': _array(obj), 'literal_checks': _array(obj),
            'language_capabilities': obj, 'optional_analyzers_started': {'const': False},
            'full_model_validation': {'const': False}, 'changed_selection': _nullable(obj)},
            ('format_version', 'checked_ids', 'checks_complete', 'exit_code'), extra=True)
    if schema_id == 'format-check-v1':
        return _object({'format_version': {'const': 'format-check-v1'},
            'files': _array({'type': 'object'}), 'changed_paths': _array({'type': 'string'}),
            'change_required': {'type': 'boolean'}, 'project_writes_performed': {'const': False},
            'approval_granted': {'const': False}})
    if schema_id == 'acceptance-read-v1':
        reasons = _array(text)
        observation = {'enum': ['absent', 'historical', 'failed', 'incomplete', 'passed']}
        verification = _object({
            'observed': _object({'professional_review': observation, 'technical': observation}),
            'status': {'enum': ['reusable', 'global_only', 'failed', 'recheck', 'not_applicable']},
            'reasons': reasons, 'actions': reasons, 'checks': _array({'type': 'object'})})
        row = _object({'relation_id': text, 'source_id': text, 'target_id': text,
            'formal_review': _object({'status': text, 'reason': text, 'actions': reasons,
                'changes': _array({'type': 'object'}), 'proof': _nullable(obj)}),
            'verification': verification})
        explanation = _object({'format_version': {'const': 'relation-explanations-v1'},
            'counts': _object({'relations': {'type': 'integer', 'minimum': 0},
                'formal_review': obj, 'verification': obj, 'professional_review': obj, 'technical': obj}),
            'rows': _array(row), 'check_inputs': _nullable(obj),
            'evaluation': {'type': 'object'}, 'original_evaluation': {'type': 'object'},
            'reasons': reasons, 'approval_granted': {'const': False},
            'test_code_executed': {'const': False}})
        endpoint = _object({'artifact_id': nonempty, 'revision': {'type': 'integer', 'minimum': 1},
            'algorithm': {'const': 'relation_context_hash-v1'}, 'artifact_sha256': sha, 'context_sha256': sha})
        advisory = _object({'evidence_id': nonempty, 'artifact_sha256': sha,
            'relation_ids': {**_array(nonempty), 'minItems': 1, 'uniqueItems': True},
            'producer': _object({'producer_type': {'const': 'ai'}, 'producer_id': nonempty}),
            'origin': nonempty, 'produced_at': nonempty, 'result': nonempty,
            'run_context': _nullable(obj), 'approval_granted': {'const': False},
            'currentness_checked': {'const': False}})
        edge = _object({'relation_id': nonempty, 'relation': obj, 'relation_sha256': sha,
            'requires_individual_resolution': boolean,
            'source': endpoint, 'target': endpoint, 'history': _array(obj),
            'status': _object({'relation_id': nonempty, 'source_id': nonempty, 'target_id': nonempty,
                'status': text, 'reason': _nullable(text), 'selected_review_id': _nullable(text),
                'matching_review_ids': strings, 'historical_review_ids': strings})})
        review_set = _object({'selection_sha256': sha, 'approval_granted': {'const': False},
            'selection': _object({'format_version': {'const': 'relation-review-selection-v1'},
                'project_id': nonempty, 'model_sources_sha256': sha, 'model_resources_sha256': sha,
                'rules': _object({'profile': obj, 'profiles': strings, 'context_algorithm': text,
                    'endpoint_exclusions': strings, 'relation_exclusions': strings}),
                'artifacts': obj, 'relations': {**_array(edge), 'minItems': 1},
                'ai_findings': _array(advisory), 'force_provenance': _array(obj)})})
        return _object({'format_version': {'const': 'acceptance-read-v1'},
            'command_id': {'enum': ['relation.status', 'baseline.show', 'baseline.verify', 'baseline.compare']},
            'observation': _object({'explanation': explanation, 'review_set': review_set},
                                   required=[], extra=True)})
    if schema_id == 'plan-step-context-v1':
        arc = _object({'source_id': nonempty, 'target_id': nonempty, 'type': nonempty,
            'direction': {'enum': ['incoming', 'outgoing']}, 'relation_id': _nullable(nonempty),
            'claim_id': nonempty, 'plan_id': nonempty, 'pointer': nonempty},
            required=['source_id', 'target_id', 'type', 'direction', 'relation_id'])
        node = _object({'id': nonempty, 'artifact_type': nonempty, 'artifact': obj,
            'source_path': nonempty, 'projection_sha256': sha, 'carrier_sha256': _nullable(sha),
            'paths': _array(arc)})
        code = _object({'id': nonempty, 'state': {'enum': ['missing', 'current', 'relocated', 'stale', 'unknown']},
            'reason': _nullable(text), 'file_sha256': _nullable(sha), 'git_commit': _nullable(text),
            'diagnostics': strings, 'new_position': _nullable(obj)})
        groups = _object({kind: strings for kind in ('requirement', 'task', 'decision', 'risk',
            'code_ref', 'verification', 'test', 'evidence')})
        context = _object({'plan_id': nonempty, 'plan_display_id': nonempty, 'entry_id': nonempty,
            'display_id': nonempty, 'progress': obj, 'groups': groups, 'missing_links': strings,
            'prerequisites': _array(_object({'owner_id': nonempty, 'plan_id': nonempty,
                'entry_id': nonempty, 'relation_id': nonempty})),
            'requirements': _array(_object({'id': nonempty, 'revision': count,
                'context_sha256': sha, 'artifact_sha256': sha})),
            'criteria': _array(_object({'id': nonempty, 'field': {'enum': ['acceptance_criteria', 'done_criteria']}})),
            'code_references': _array(code), 'open_reviews': _array(_object({
                'source_id': nonempty, 'target_id': nonempty, 'relation_id': nonempty,
                'status': {'enum': ['unreviewed', 'invalid', 'suspect']}, 'reason': _nullable(text),
                'selected_review_id': _nullable(text), 'matching_review_ids': strings, 'historical_review_ids': strings})),
            'nodes': _array(node), 'model_sha256': sha,
            'sources': _array(_object({'path': nonempty, 'sha256': sha, 'size': count})),
            'plan_carriers': _array(_object({'plan_id': nonempty, 'path': nonempty, 'sha256': sha, 'source': text})),
            'complete': {'const': True}, 'validation_scope': {'const': 'current_plan_entry_context'},
            'atomic_snapshot': {'const': False}, 'approval_granted': {'const': False},
            'write_authorized': {'const': False}})
        return _object({'format_version': {'const': schema_id}, 'context': context, 'context_sha256': sha,
            'page': _object({'offset': count, 'limit': count, 'total': count, 'node_ids': strings})})
    if schema_id == 'plan-context-v1':
        return _object({'format_version':{'const':'plan-context-v1'},
            'context':_object({
                'selection':_object({'format_version':{'const':'plan-context-request-v1'},
                    'requirement_ids':_array({'type':'string'}),'context_ids':_array({'type':'string'}),
                    'release_id':_nullable({'type':'string'}),'configuration_id':_nullable({'type':'string'})}),
                'selected_requirement_ids':_array({'type':'string'}),'candidate_ids':_array({'type':'string'}),
                'context_ids':_array({'type':'string'}),'nodes':_array({'type':'object'}),
                'relations':_array({'type':'object'}),'boundary_references':_array({'type':'object'}),
                'excluded_candidates':_array({'type':'object'}),'configuration':_nullable({'type':'object'}),
                'requirements':_array({'type':'object'}),
                'plan_carriers':_array(_object({'plan_id':{'type':'string'},'path':{'type':'string'},
                    'sha256':{'type':'string'},'source':{'type':'string'}})),
                'sources':_array(_object({'path':{'type':'string'},'sha256':{'type':'string'},
                    'size':{'type':'integer','minimum':0}})),
                'complete':{'const':True},
                'validation_scope':{'const':'complete_current_project_planning_context'},
                'atomic_snapshot':{'const':False},'approval_granted':{'const':False},'write_authorized':{'const':False}}),
            'context_sha256':{'type':'string','pattern':r'^[0-9a-f]{64}(?![\s\S])'},
            'page':_object({'offset':{'type':'integer','minimum':0},
                'limit':{'type':'integer','minimum':0},'total':{'type':'integer','minimum':0},
                'node_ids':_array({'type':'string'})})})
    if schema_id == 'plan-observation-command-v1':
        return _object({'format_version': {'const': schema_id},
            'command_id': {'enum': ['plan.progress','plan.coverage','plan.impact']}, 'observation': {'type': 'object'}})
    if schema_id == 'code-ref-check-v1':
        return _object({'format_version':{'const':schema_id}, 'id':nonempty, 'path':nonempty,
            'revision':{'type':'integer','minimum':1}, 'state':{'enum':['current','relocated','stale','missing']},
            'reason':_nullable(nonempty), 'diagnostics':_array(nonempty), 'new_position':_nullable({'type':'object'}),
            'file_sha256':_nullable({'type':'string','pattern':'^[0-9a-f]{64}$'}), 'git_commit':_nullable(nonempty)})
    if schema_id == 'native-authoring-command-v1':
        from ..authoring.native_intents import COMMANDS
        return _object({'format_version': {'const': schema_id},
            'command_id': {'enum': [*COMMANDS, 'change.apply']},
            'outcome': _object({'source_map': _source_map_report()}, required=[], extra=True)})
    if schema_id == 'plan-authoring-command-v1':
        from ..model.plan_command_ids import COMMANDS
        return _object({'format_version': {'const': 'plan-authoring-command-v1'},
            'command_id': {'enum': list(COMMANDS)}, 'outcome': {'type': 'object'}})
    if schema_id.startswith('analyzer-'):
        from ..analyzers.schemas import schema
        return schema(schema_id)
    if schema_id == 'proposal-apply-v1':
        from .proposal_apply_schema import apply_schema
        return apply_schema()
    if schema_id == 'proposal-review-v1':
        from .proposal_commands import review_schema
        return review_schema()
    if schema_id == 'proposal-review-start-v1':
        from .proposal_commands import review_start_schema
        return review_start_schema()
    if schema_id == 'proposal-check-v1':
        from .proposal_check_schema import check_schema
        return check_schema()
    if schema_id == 'proposal-validation-v1':
        from .proposal_commands import validation_schema
        return validation_schema()
    if schema_id in ('merge-plan-command-v1', 'merge-publication-plan-v1', 'merge-apply-command-v1'):
        from .merge_publication_schemas import plan_schema, apply_schema
        if schema_id == 'merge-apply-command-v1': return apply_schema()
        if schema_id == 'merge-publication-plan-v1': return plan_schema()
        from ..merge.preparation import result_schema
        return {'anyOf': [result_schema(), plan_schema()]}
    if schema_id == 'merge-preparation-v1':
        from ..merge.preparation import result_schema
        return result_schema()
    if schema_id == 'merge-resolve-command-v1':
        from .merge_commands import resolve_command_schema
        return resolve_command_schema()
    if schema_id == 'merge-conflicts-command-v1':
        from .merge_commands import conflict_command_schema
        return conflict_command_schema()
    if schema_id == 'migration-command-v1':
        from .migration_result import schema
        return schema()
    diagnostic = diagnostic_schema()
    reference = _object({"path": nonempty, "media_type": nonempty, "size": count,
                         "sha256": sha, "result_schema": nonempty})
    surface = {"command_id": nonempty, "words": strings, "aliases": _array(strings),
               "command_class": nonempty, "preflight_profile": nonempty}
    runtime = _object({name: text for name in ("implementation", "python_version", "system", "machine")})
    support = _object({"minimum_minor": text, "declared_minors": strings, "maximum_declared_minor": text,
        "tested_minors": strings, "maximum_tested_minor": _nullable(text), "fully_verified_minors": strings,
        "verification_status": text, "evidence_refs": _array(True)})
    distribution = {"distribution_kind": text, "build_id": _nullable(text), "build_sha256": _nullable(sha),
                    "build_hash_scope": _nullable(text)}
    entry = _object({"schema_id": nonempty, "version": nonempty, "stability": {"enum": ["experimental"]},
        "category": {"enum": list(CATEGORIES)}, "validation_scope": nonempty, "sha256": sha})
    work = _object({"continuation_supported": boolean,
        "external_side_effects": strings, "checkpoint_algorithms": strings,
        "minimum_step": _object({"kind": nonempty, "required_inputs": strings,
            "limits": _object({"memory_bytes": {"type": "null"}, "cpu_seconds": {"type": "null"}}),
            "limits_status": {"const": "unmeasured"}, "on_blocked": {"const": "fail_without_checkpoint"},
            "blocked_exit_code": {"const": 5}})})
    work['allOf'] = [{'anyOf': [
        {'properties': {'continuation_supported': {'const': False},
                        'external_side_effects': {'const': []}, 'checkpoint_algorithms': {'const': []}}},
        {'properties': {'continuation_supported': {'const': True},
                        'external_side_effects': {'const': ['external_work_directory']},
                        'checkpoint_algorithms': {'const': ['work-manifest-segments-v1']}}}]}]
    bound = _object({"state": {"enum": ["known", "unknown", "unlimited"]}, "value": _nullable(count)})
    process_limit = _object({"scope": {"const": "process"}, "unit": text, "source": text,
                            "soft": bound, "hard": bound})
    limits = _object({"process_address_space_bytes": process_limit, "process_cpu_seconds": process_limit,
        "host_memory_bytes": {"type": "null"}, "host_cpu_quota": {"type": "null"},
        "host_limits_status": {"const": "unknown"}, "scope": {"const": "process_limits_not_host_capacity"}})
    if schema_id == ENVELOPE_ID:
        return _object({"format_version": {"const": FORMAT_VERSION}, "command": nonempty,
            "status": {"enum": [s.value for s in ResultStatus]}, "project": _nullable(obj),
            "result": True, "result_ref": _nullable(reference), "diagnostics": _array(diagnostic),
            "summary": _object({"complete": boolean,
                "validation_status": {"enum": ["valid", "invalid", "unknown"]},
                "force": _object({"requested": boolean, "used": boolean, "reason": _nullable(nonempty),
                    "overrides": _array(_object({"gate_id": nonempty, "diagnostic_code": nonempty,
                        "subject": nonempty, "original_decision": {"enum": ["denied", "unknown"]},
                        "operation": nonempty, "observed_binding": True, "requested_binding": True,
                        "effect": nonempty}))})}, extra=True)})
    if schema_id == "help-v1":
        exits = {"type": "object", "additionalProperties": text}
        operation = {"preflight": text, "requires_project": boolean, "requires_git": boolean,
                     "effect_scope": text, "prerequisites": strings, "effects": strings, "formats": strings,
                     "output": text, "result_schema": text, "exit_codes": exits}
        parameter = {"datatype": text, "required": boolean, "repeatable": boolean, "choices": strings,
                     "description": text}
        argument = _object({**parameter, "name": text, "kind": {"const": "positional"}},
                           ("name", "kind", "datatype", "required", "choices", "description"))
        option = _object({**parameter, "flag": text, "values": strings, "excludes": strings}, ("flag",))
        topic = _object({"kind": {"enum": ["root", "group", "command"]}, "path": strings,
                         "command_id": _nullable(text), "aliases": _array(strings),
                         "children": _array(_object({"words": strings, "canonical": strings, "purpose": text})),
                         "parameters": _array(argument), "operation": _object(operation),
                         "variants": _array(_object({**operation, "selector": text, "when": obj,
                                                     "required_options": strings, "example": text})),
                         "notes": strings})
        return _object({"usage": text, "options": _array(option),
            "commands": _array(_object({k: surface[k] for k in ("command_id", "words", "aliases")})),
            "exit_codes": exits, "examples": strings, "scope": text, "topic": topic},
            ("usage", "options", "commands", "exit_codes", "examples", "scope"))
    if schema_id == 'work-command-v1':
        return _object({'format_version': {'const': 'work-command-v1'},
            'operation': {'enum': ['status', 'resume', 'prompt', 'export', 'restore', 'cancel']},
            'data': obj})

    if schema_id in ('ai-runtime-verify-v1', 'ai-runtime-extract-v1'):
        fields = {'format_version': {'const': schema_id}, 'manifest': _opening_manifest_schema(),
            'file': _object({'size': count, 'sha256': sha}),
            'validation_scope': {'const': 'ai_runtime_outbound_complete'},
            'external_hash_verified': boolean, 'runtime_source': {'const': 'standalone_pyz'},
            'runtime_workspace': nonempty,
            **{k: {'const': True, 'type': 'boolean'} for k in ('container_verified', 'full_reference_valid',
                'model_root_verified', 'closure_verified', 'runtime_binding_verified')},
            **{k: {'const': False, 'type': 'boolean'} for k in ('creator_authenticated',
                'full_semantic_validation', 'approval_granted', 'write_authorized')}}
        if schema_id == 'ai-runtime-extract-v1':
            fields.update(sandbox_root=nonempty, project_root=nonempty, bootstrap_state={'const': 'complete'},
                files=_array(_object({'path': nonempty, 'size': count, 'sha256': sha})), directories=strings)
        return _object(fields)
    if schema_id == 'bundle-extract-v1':
        normal = _object({'format_version': {'const': 'bundle-extract-v1'}, 'project_root': nonempty,
            'manifest': obj, 'file': _object({'size': count, 'sha256': sha}),
            'validation_scope': {'enum': ['closed_project_payload_model', 'partial_payload_model']},
            'bootstrap_state': {'const': 'complete'}, 'external_hash_verified': boolean,
            'files': _array(_object({'path': nonempty, 'size': count, 'sha256': sha})),
            'directories': strings, **{k: {'const': False} for k in
                ('creator_authenticated', 'approval_granted', 'full_semantic_validation')}})
        from copy import deepcopy
        forced = deepcopy(normal)
        forced['properties']['format_version'] = {'const': 'force-bundle-extract-v1'}
        forced['properties']['validation_scope'] = nonempty
        forced['properties']['force'] = _object({'requested': {'const': True},
            'used': {'const': True}, 'reason': _nullable(nonempty), 'overrides': _array(obj)})
        forced['required'].append('force')
        return {'anyOf': [normal, forced]}
    if schema_id == 'document-read-v1':
        return _object({'format_version': {'const': 'document-read-v1'},
            'operation': {'enum': ['render', 'view.render', 'diagram']}, 'data': obj,
            'rendered': _nullable(_object({'utf8': text, 'size': count, 'sha256': sha})),
            'generated': {'const': True}, **{k: {'const': False} for k in
                ('normative', 'write_authorized', 'approval_granted', 'full_semantic_validation')}})
    if schema_id == 'model-validation-v1':
        return _object({'diagnostic_format_version': {'const': 1}, 'diagnostics': _array(diagnostic),
            'checked_ids': strings, 'summary': obj, 'checks_complete': boolean,
            'status': {'enum': ['success', 'failed']}, 'exit_code': {'type': 'integer', 'minimum': 0, 'maximum': 7},
            'fail_on': {'enum': ['error', 'warning', 'info']}, 'strict_requested': boolean,
            'input_sha256': sha, 'validation_scope': nonempty, 'source_report': obj,
            **{k: {'const': False} for k in ('optional_lint_started', 'approval_granted', 'write_authorized')}})
    if schema_id == 'project-lock-v1':
        return _object({'format_version': {'const': 'project-lock-v1'}, 'record': _nullable(obj),
            'record_sha256': _nullable(sha), 'owner_state': text, 'journal_paths': strings,
            'recovery_required': boolean, 'observation_only': {'const': True},
            **{k: {'const': False} for k in ('exclusive_access_proven', 'write_authorized', 'atomic_snapshot')}})
    if schema_id == 'bundle-verify-v1':
        normal = _object({'format_version': {'const': 'bundle-verify-v1'}, 'manifest': obj,
            'file': _object({'size': count, 'sha256': sha}),
            'validation_scope': {'enum': ['closed_project_payload_model', 'partial_payload_model']},
            'container_verified': {'const': True}, 'model_root_verified': {'const': True},
            'closure_verified': {'const': True}, 'external_hash_verified': boolean,
            'creator_authenticated': {'const': False}, 'full_semantic_validation': {'const': False},
            'approval_granted': {'const': False}, 'write_authorized': {'const': False}})
        from copy import deepcopy
        forced = deepcopy(normal)
        forced['properties']['format_version'] = {'const': 'force-bundle-verify-v1'}
        forced['properties']['validation_scope'] = nonempty
        forced['properties']['force'] = _object({'requested': {'const': True},
            'used': {'const': True}, 'reason': _nullable(nonempty), 'overrides': _array(obj)})
        forced['required'].append('force')
        for field in ('container_verified', 'model_root_verified', 'closure_verified'):
            forced['properties'][field] = boolean
        return {'anyOf': [normal, forced]}
    if schema_id == 'proposal-return-export-v1':
        return _object({'format_version': {'const': 'proposal-return-export-v1'}, 'manifest': obj,
            'status': {'enum': ['created', 'no_changes']}, 'generated': boolean,
            'file': _nullable(_object({'path': nonempty, 'size': count, 'sha256': sha})),
            'normative': {'const': False}, 'approval_granted': {'const': False},
            'write_authorized': {'const': False}, 'full_semantic_validation': {'const': False},
            'source_bytes_rechecked': {'const': True}})
    if schema_id == 'bundle-create-v1':
        schema = _object({'format_version': {'const': 'bundle-create-v1'}, 'manifest': obj,
            'file': _object({'path': nonempty, 'size': count, 'sha256': sha}),
            'generated': {'const': True}, 'normative': {'const': False},
            'atomic_snapshot': {'const': False}, 'source_bytes_rechecked': {'const': True},
            'full_semantic_validation': {'const': False}, 'approval_granted': {'const': False},
            'write_authorized': {'const': False}})
        schema['properties'].update(transport=obj, runtime_profile={'const': 'python-present'})
        return schema
    if schema_id == 'exchange-export-v1':
        mapping = _object({'mapping_id': nonempty, 'mapping_version': nonempty, 'sha256': sha})
        loss_identity = {'resource_id': nonempty, 'pointer': text,
                         'reason': {'type': 'string', 'pattern': r'^[a-z][a-z0-9_]*(?![\s\S])'}}
        manifest = _object({'manifest_version': {'const': 'exchange-export-v1'},
            'format': {'enum': ['reqif', 'reqifz', 'csv', 'ndjson']},
            'format_version': {'enum': ['1.2', 'reqifz-container-v1', 'csv-profile-v1', '1.0.0', '1.1.0', 'plan-exchange-v1']},
            'mapping': mapping, 'format_profile': _nullable(mapping), 'scope_descriptor': obj,
            'boundary_references': _array(obj), 'model_root_sha256': sha, 'snapshot_at': nonempty,
            'tool_version': nonempty, 'options': _object({'include_attachments': boolean, 'fail_on_loss': boolean}),
            'included_ids': strings, 'excluded_contents': _array(_object(loss_identity)),
            'losses': _array(_object({**loss_identity, 'format_details': obj})),
            'attachments': _array(_object({'path': nonempty, 'size': count, 'media_type': nonempty,
                                          'sha256': sha, 'included': boolean})), 'output_sha256': sha})
        return _object({'format_version': {'const': 'exchange-export-publication-v1'}, 'manifest': manifest,
            'files': _array(_object({'path': nonempty, 'size': count, 'sha256': sha})),
            'manifest_path': nonempty, 'generated': {'const': True}, 'normative': {'const': False},
            'atomic_snapshot': {'const': False}, 'source_bytes_rechecked': {'const': True},
            'approval_granted': {'const': False}})
    if schema_id == 'import-plan-work-v1':
        return _object({'format_version': {'const': 'import-plan-work-v1'},
            'input_manifest_sha256': sha, 'task_manifest_sha256': sha,
            'source_scope': {'const': 'explicit_saved_model'}, 'project_files_verified': {'const': False},
            'import_plan': obj, 'import_completed': {'const': False}, 'write_authorized': {'const': False}})
    if schema_id == 'document-work-v1':
        return _object({'format_version': {'const': 'document-work-v1'},
            'input_manifest_sha256': sha, 'task_manifest_sha256': sha,
            'source_scope': {'const': 'explicit_saved_model'}, 'project_files_verified': {'const': False},
            'composition': obj, 'blocks': _array(_object({'artifact_id': nonempty, 'observation': obj}))})
    if schema_id == 'work-evaluation-v1':
        return _object({'format_version': {'const': 'work-evaluation-v1'},
            'input_manifest_sha256': sha, 'task_manifest_sha256': sha,
            'source_scope': {'const': 'explicit_saved_model'}, 'project_files_verified': {'const': False},
            'results': _array(_object({'key': nonempty, 'kind': {'enum': ['validate', 'srx']},
                'observation': obj, 'exit_code': {'enum': [0, 1]}}))})
    if schema_id == 'project-init-v1':
        return _object({'format_version': {'const': 'project-init-v1'},
            'project_root': nonempty, 'project_id': nonempty, 'primary_document_id': nonempty,
            'files': _array(_object({'path': nonempty, 'size': count, 'sha256': sha})),
            'directories': strings, 'bootstrap_state': {'const': 'complete'},
            'validation_scope': {'const': 'configuration_record_fields_and_distribution_bindings'},
            'full_semantic_validation': {'const': False}})
    if schema_id == 'project-inspect-v1':
        return _object({'format_version': {'const': '1.0.0'},
            'semantic': _object({'project_id': _nullable(nonempty), 'model_root_sha256': _nullable(sha),
                'schema_version': _nullable(nonempty),
                'active_profiles': _nullable(_array(_object({'profile_id': nonempty, 'version': nonempty}))),
                'artifact_counts': _nullable({'type': 'object', 'additionalProperties': count}),
                'migration_needed': _nullable(boolean),
                'diagnostic_summary': _nullable(_object({s: count for s in ('error', 'warning', 'info')})),
                'primary_documents': _nullable(_array(_object({'id': nonempty, 'title': nonempty})))}),
            'runtime': _object({'project_root': _nullable(nonempty), 'open_transaction': _nullable(obj),
                'writer_lock': _nullable(obj), 'consistency_state': {'enum':
                    ['consistent', 'recovery_required', 'corrupted', 'writer_active', 'unknown']}})})
    if schema_id == 'artifact-show-v1':
        def relation_view(inverse):
            return _object({'relation_id': nonempty, 'type': nonempty, 'source': nonempty,
                'target': nonempty, 'inverse': {'const': inverse}, 'stored_source': nonempty,
                'stored_relation': _object({'relation_id': nonempty, 'type': nonempty,
                                           'target': nonempty}, extra=True)})
        return _object({'format_version': {'const': '1.0.0'}, 'artifact': obj,
            'incoming': _array(relation_view(True)), 'outgoing': _array(relation_view(False)),
            'coverage': _object({'scope': {'enum': ['current_project_artifacts', 'partial_bundle_artifacts']},
                'source_count': count, 'relation_count': count, 'observation_sha256': sha,
                'validation_scope': {'enum': ['relation_references_and_canonical_storage_only', 'partial_payload_model']},
                'atomic_snapshot': {'const': False}})})
    if schema_id == 'artifact-trace-v1':
        edge = _object({'relation_id': nonempty, 'type': nonempty, 'source': nonempty,
            'target': nonempty, 'inverse': boolean, 'stored_source': nonempty,
            'stored_relation': _object({'relation_id': nonempty, 'type': nonempty,
                                       'target': nonempty}, extra=True)})
        return _with_currentness(_object({'format_version': {'const': '1.0.0'}, 'start': nonempty,
            'direction': {'enum': ['in', 'out', 'both']}, 'depth': count,
            'nodes': _array(_object({'id': nonempty, 'artifact_type': nonempty, 'distance': count})),
            'edges': _array(edge), 'coverage': _object({'scope': {'enum': ['current_project_artifacts', 'partial_bundle_artifacts']},
                'source_count': count, 'relation_count': count, 'observation_sha256': sha,
                'validation_scope': {'enum': ['relation_references_and_canonical_storage_only', 'partial_payload_model']},
                'atomic_snapshot': {'const': False}})}))
    if schema_id == 'artifact-why-v1':
        identity = _object({'id': nonempty, 'id_scheme': nonempty, 'artifact_type': nonempty, 'id_prefix': nonempty})
        path = _object({'artifacts': _array(identity),
                        'relations': _array(_object({'relation_id': nonempty, 'id_scheme': nonempty})),
                        'inverse': _array(boolean)})
        return _object({'format_version': {'const': '1.0.0'}, 'start': nonempty, 'depth': count,
            'traversal': {'const': 'stored_direction_with_symmetric_inverses'},
            'targets': _array(_object({'id': nonempty, 'artifact_type': {'enum': ['goal', 'need', 'source']},
                                      'distance': count, 'path_count': count})),
            'paths': _array(path), 'path_count': count,
            'coverage': _object({'scope': {'enum': ['current_project_artifacts', 'partial_bundle_artifacts']},
                'source_count': count, 'relation_count': count, 'observation_sha256': sha,
                'validation_scope': {'enum': ['relation_references_canonical_storage_and_hierarchies_only', 'partial_payload_model']},
                'atomic_snapshot': {'const': False}})})
    if schema_id == 'roadmap-explain-v1':
        identity = _object({'id': nonempty, 'id_scheme': nonempty, 'artifact_type': nonempty, 'id_prefix': nonempty})
        path = _object({'artifacts': _array(identity),
            'relations': _array(_object({'relation_id': nonempty, 'id_scheme': nonempty})),
            'inverse': _array(boolean)})
        stored = _object({field: True for field in ('title', 'name', 'statement', 'description',
            'objective', 'decision', 'priority', 'target_date', 'probability', 'impact',
            'risk_status', 'validation_status')}, required=())
        explanation = _object({'format_version': {'const': 'roadmap-explanation-v1'},
            'generated': {'const': True}, 'normative': {'const': False}, 'project_id': nonempty,
            'scope_descriptor': {'const': {'scope_version': 'scope-v1', 'scope_kind': 'project',
                'selector': {}, 'configuration_id': None, 'closure_profile': 'core-closure-v1',
                'boundary_policy': 'closed'}},
            'input_sha256': sha, 'model_root_sha256': sha, 'roadmap_sha256': sha,
            'artifact_id': nonempty, 'depth': count,
            'traversal_policy': {'const': 'roadmap-explanation-links-v1'},
            'context_path_semantics': {'const': 'all_shortest_membership_implementation_and_origin_paths'},
            'neighbor_path_semantics': {'const': 'direct_stored_edges_and_assignment_milestone_parent'},
            'validation_scope': {'const': 'supplied_planning_origins_risks_and_stored_relations'},
            **{key: strings for key in ('context_ids', 'goal_ids', 'requirement_ids',
                                       'assumption_ids', 'dependency_ids', 'risk_ids')},
            'open_items': _array({'enum': ['no_requirement_path_within_depth', 'no_goal_path_within_depth']}),
            'missing_planning_references': _array(_object({'artifact_id': nonempty, 'reason': {'enum':
                ['no_explicit_schedule', 'no_requirement_or_decision_implementation']}})),
            'paths': _array(_object({'purpose': {'enum': ['context', 'assignment', 'parent', 'dependency', 'risk']},
                'target_id': nonempty, 'path': path})),
            'artifacts': _array(_object({'artifact_id': nonempty, 'artifact_type': nonempty,
                'revision': {'type': 'integer', 'minimum': 1}, 'path': nonempty,
                'source_sha256': sha, 'record_sha256': sha, 'stored': stored})),
            'relations': _array(_object({'relation_id': nonempty, 'type': nonempty,
                'source_id': nonempty, 'target_id': nonempty, 'path': nonempty, 'pointer': nonempty,
                'source_sha256': sha, 'relation_sha256': sha})),
            **{name: {'const': False} for name in ('project_files_verified', 'full_validation_passed',
                'applicability_evaluated', 'done_evidence_evaluated', 'verification_evaluated',
                'release_closure_evaluated', 'release_readiness_evaluated', 'write_authorized', 'approval_granted')}})
        return _object({'format_version': {'const': '1.0.0'}, 'explanation': explanation,
            'explanation_sha256': sha, 'coverage': _object({'scope': {'const': 'configured_project_inventory'},
                'source_count': count, 'artifact_count': count, 'input_sha256': sha,
                'source_bytes_rechecked': {'const': True}, 'atomic_snapshot': {'const': False}})})
    if schema_id == 'configuration-evaluation-v1':
        identity = _object({'id': nonempty, 'id_scheme': nonempty, 'artifact_type': nonempty, 'id_prefix': nonempty})
        path = _object({'artifacts': _array(identity),
                       'relations': _array(_object({'relation_id': nonempty, 'id_scheme': nonempty})),
                       'inverse': _array({'const': False})})
        return _object({'format_version': {'const': '1.0.0'},
            'configuration': _object({'configuration_id': nonempty,
                'configuration_revision': {'type': 'integer', 'minimum': 1},
                'name': nonempty, 'dimensions': _array(obj), 'effective_values': obj, 'sha256': sha}),
            'applicable_artifact_ids': strings, 'excluded_artifact_ids': strings,
            'evaluations': _array(_object({'artifact_id': nonempty,
                'status': {'enum': ['applicable', 'excluded']},
                'reason': {'enum': ['unconditional', 'condition_true', 'condition_false']}})),
            'inconsistent_dependencies': _array(_object({'source_id': nonempty, 'target_id': nonempty,
                'distance': {'type': 'integer', 'minimum': 1}, 'path': path})),
            'consistent': boolean, 'dependency_scope': {'const': 'stored_strong_relations'},
            'source_count': count, 'relation_count': count})
    if schema_id == 'artifact-impact-v1':
        observed_field = {'anyOf': [
            _object({'state': {'const': 'present'}, 'value': nonempty}),
            _object({'state': {'enum': ['missing', 'unavailable']}})]}
        observation = _object({'artifact_id': nonempty, 'present': boolean,
            'artifact_type': _nullable(nonempty),
            'fields': _object({name: observed_field for name in ('priority', 'verification_plan_status')}),
            'verification_assessment': _object({'state': {'const': 'not_performed'}})})
        connection = _object({'relation_id': nonempty, 'source_id': nonempty, 'target_id': nonempty,
            'related_id': nonempty, 'direction': {'enum': ['incoming', 'outgoing']},
            'related_present': boolean, 'review_status': {'enum': ['unreviewed', 'current', 'suspect', 'invalid']},
            'review_reason': _nullable(nonempty), 'selected_review_id': _nullable(nonempty),
            'matching_review_ids': strings, 'historical_review_ids': strings})
        schema = _with_currentness(_object({'plan_impacts':_array({'type':'object'}), 'plan_impact':{'type':'object'},
            'format_version': {'const': '1.1.0'}, 'artifact_id': nonempty,
            'depth': {'const': 1}, 'transitive': {'const': False},
            'artifact_observations': _array(observation),
            'groups': _array(_object({'relation_type': nonempty, 'artifact_ids': strings,
                                      'connections': _array(connection)})),
            'review_groups': _object({state: _object({'relation_ids': strings, 'affected_ids': strings})
                                     for state in ('unreviewed', 'current', 'suspect', 'invalid')}),
            'coverage': _object({'scope': {'enum': ['current_project_artifacts', 'partial_bundle_artifacts']},
                'source_count': count, 'relation_count': count, 'review_record_count': count,
                'observation_sha256': sha,
                'validation_scope': {'enum': ['artifact_fields_and_relation_review_status_only', 'partial_payload_model']},
                'atomic_snapshot': {'const': False}})}))
        schema['required'] = [k for k in schema['required'] if k not in ('plan_impacts','plan_impact')]
        return schema
    if schema_id == 'artifact-query-v1':
        return _object({'items': _array(_object({'id': nonempty, 'artifact_type': nonempty}, extra=True)),
            'total': count, 'offset': count, 'limit': count, 'returned': count, 'truncated': boolean})
    if schema_id == 'artifact-diff-v1':
        pair = _object({'before_sha256': sha, 'after_sha256': sha})
        schema = _with_currentness(_object({'comparison_version': {'const': 'semantic-diff-v1'},
            'project_id': nonempty, 'input_sha256': sha,
            'before_artifacts_sha256': sha, 'after_artifacts_sha256': sha,
            'configuration_inputs': pair, 'timing_bounds': obj,
            'changed': boolean, 'categories': strings, 'changes': _array(obj),
            'project_configuration': _object({'state': {'const': 'compared'}, 'changed': boolean,
                'fields': _array(obj), 'before_sha256': sha, 'after_sha256': sha}),
            'timing': _array(obj), 'inventory_delta': _object({'scope': {'const': 'supplied_artifact_sets'},
                'added_ids': strings, 'removed_ids': strings}),
            'configuration_scope': {'anyOf': [
                _object({'state': {'const': 'not_evaluated'}}),
                _object({'state': {'const': 'evaluated'},
                    'scope': {'const': 'supplied_artifact_applicability'},
                    'before': _fields('configuration-evaluation-v1'),
                    'after': _fields('configuration-evaluation-v1'),
                    'added_ids': strings, 'removed_ids': strings, 'retained_ids': strings,
                    'membership_changed': boolean, 'configuration_changed': boolean})]},
            'evidence_currency': _object({'state': {'const': 'not_evaluated'}}),
            'validation_scope': {'const': 'supplied_artifact_fields_and_declared_semantics_only'},
            'full_semantic_validation': {'const': False}, 'approval_granted': {'const': False},
            'write_authorized': {'const': False}}), comparison=True)
        source = _object({'path': nonempty, 'byte_sha256': sha, 'size': count})
        schema['properties']['plan_sources'] = _array(_object({'plan_id': nonempty,
            'before': {'anyOf': [source, {'type': 'null'}]},
            'after': {'anyOf': [source, {'type': 'null'}]}, 'changed': boolean}))
        return schema

    if schema_id == 'config-show-v1':
        return _object({'format_version': {'const': '1.0.0'}, 'source_sha256': sha,
            'effective_configuration': obj, 'origins': obj, 'resolved_options': obj, 'option_origins': obj,
            'scope': {'const': 'project_configuration_and_resolved_options'},
            **{name: {'const': False} for name in ('profile_composition_verified', 'model_loaded',
                'full_validation_passed', 'write_authorized', 'approval_granted')}})
    if schema_id == "version-info-v1":
        return _object({"version_info_format_version": {"const": "1.0.0"}, "program_version": text,
            **distribution, "build_hash_algorithm": _nullable(text), "release_approved": boolean,
            "build_identity_status": text, "runtime": runtime, "python_support": support, "supported_schema_versions": strings,
            "supported_output_format_versions": {"type": "object", "additionalProperties": strings}})
    if schema_id == "command-description-v1":
        from .agent_contract import authorization_schema
        schema = _object({"format_version": {"const": "1.0.0"}, **surface, "budget_policy_version": _nullable(text),
            "lock_kind": {"enum": ['none', 'bootstrap', 'writer']}, "work": work,
            "authorization": authorization_schema(),
            "parameters": _array(_object({"name": text, "kind": {"const": "positional"},
                "datatype": text, "required": boolean, "choices": strings, "repeatable": boolean},
                required=("name","kind","datatype","required","choices"))),
            "options": _array(_object({"flag": text, "datatype": text, "repeatable": boolean,
                "required": boolean, "choices": strings, "excludes": strings})),
            "mutually_exclusive": _array(strings),
            "stdin": _object({"mode": {"const": "unused"}, "explicit_markers": {"const": []}}),
            "stdout": _object({"formats": strings, "default_format": text,
                "json_envelope_version": {"const": FORMAT_VERSION}, "result_schema": nonempty,
                "continuation": _object({"supported": boolean, "sarif_fallback": {"type": "null"}})}),
            "diagnostic_codes": strings, "exit_codes": _array({"type": "integer", "minimum": 0, "maximum": 8}),
            "write_effects": _object({"scope": text, "required_write_paths": strings, "external_work": strings}),
            "requires_project": boolean, "requires_git": boolean,
            "request_schema": obj, "examples": _array(obj)})
        schema['properties']['variants'] = _array(_object({**surface, 'when': obj,
            'required_options': strings, 'effect_scope': text, 'requires_git': boolean,
            'budget_policy_version': _nullable(text), 'work': work, 'operating_effects': strings,
            'result_schema': nonempty, 'required_write_paths': strings, 'example': obj,
            'request_schema': obj, 'authorization': schema['properties']['authorization']}))
        return schema
    if schema_id == "capabilities-v1":
        semantic = _object({"program_version": text, "distribution": _object(distribution),
            "capability_ids": strings, "commands": _array(_object({**surface, "output_formats": strings,
                "result_schema": text, "continuation_supported": boolean})),
            "command_groups": strings, "command_classes": strings, "output_formats": strings, "exchange_formats": strings,
            "supported_versions": {"type": "object", "additionalProperties": strings},
            "python_support": support, "work": {'anyOf': [
                _object({"engine_available": {"const": False}, "checkpoint_algorithms": {"const": []},
                         "budget_policy_version": {"type": "null"}}),
                _object({"engine_available": {"const": True},
                         "checkpoint_algorithms": {"const": ['work-manifest-segments-v1']},
                         "budget_policy_version": {"const": 'runtime-budget-v2'}})]}})
        return _object({"format_version": {"const": "1.0.0"}, "semantic": semantic,
            "runtime": _object({"interpreter": runtime, "limits": limits})})
    if schema_id == "schema-catalog-v1":
        return _object({"format_version": {"const": "1.0.0"}, "schemas": _array(entry),
                "categories": _object({name: count for name in CATEGORIES})})
    if schema_id == 'environment-v1':
        observation = {'anyOf': [_object({'value': value, 'unit': nonempty, 'source': nonempty,
            'state': {'const': state}, 'scope': nonempty})
            for state, value in (('observed', count), ('unknown', {'type': 'null'}))]}
        environment_python = _object({'implementation': nonempty, 'python_version': nonempty,
            'supported': boolean, 'system': text, 'machine': text, 'support': support},
            ('implementation', 'python_version', 'supported'))
        environment_distribution = _object({
            'distribution_kind': {'enum': ['module', 'zipapp', 'unknown']},
            'build_id': _nullable(nonempty), 'build_sha256': _nullable(sha),
            'build_identity_status': {'enum': ['recorded', 'unrecorded', 'unavailable']},
            'release_approved': boolean})
        check = _object({'check_id': nonempty, 'required': boolean,
            'state': {'enum': ['passed', 'failed', 'unknown', 'not_applicable']}, 'reason': nonempty,
            'exit_code': {'type': 'integer', 'minimum': 0, 'maximum': 7}})
        budget = _object({'value': count, 'unit': nonempty, 'origin': nonempty,
                          'limit_class': {'const': 'soft_work_target'}})
        return _object({'environment_format_version': {'const': '1.0.0'},
            'compatible': _nullable(boolean),
            'operation_readiness': {'enum': ['not_requested', 'ready', 'blocked', 'unknown']},
            'python': environment_python, 'distribution': environment_distribution, 'checks': _array(check),
            'recovery_required': _nullable(boolean),
            'resource_policy': _object({'policy_version': {'const': 'runtime-budget-v2'},
                'profile': {'enum': ['constrained', 'standard']}, 'profile_source': {'enum': ['default', 'cli']},
                'scope': {'const': 'declared_soft_work_targets'}, 'budget_engine_available': {'const': False},
                'effective_budgets': {'type': 'object', 'additionalProperties': budget},
                'classified_limits': _object({
                    'soft_work_target': obj, 'semantic_scope': obj, 'hard_safety_or_format': obj,
                    'observed_host_limit': {'type': 'object', 'additionalProperties': observation}})}),
            'observations': _object({name: observation for name in ('cpu_capacity', 'memory_limit', 'storage_capacity')}),
            'semantic_validation_performed': {'const': False}, 'target_command_id': _nullable(nonempty),
            'metadata': _nullable(obj)})
    if schema_id == "schema-document-v1":
        return _object({"format_version": {"const": "1.0.0"}, "metadata": entry,
            "schema": _object({"$schema": {"const": DIALECT}, "$id": nonempty}, extra=True)})
    if schema_id == "sarif-specroad-v1":
        # Local emitted subset, not the complete third-party SARIF metaschema.
        return _object({"version": {"const": "2.1.0"}, "$schema": text, "runs": _array(_object({
            "tool": _object({"driver": _object({"name": text, "version": text})}),
            "invocations": _array(_object({"executionSuccessful": boolean, "exitCode": count})),
            "results": _array(_object({"ruleId": text, "level": {"enum": ["note", "warning", "error"]},
                "message": _object({"text": text}), "properties": _object({"specroad": diagnostic}),
                "locations": _array(obj)}, ("ruleId", "level", "message", "properties"))),
            "properties": _object({"specroad": obj})}))})
    raise ValueError("Unknown local result schema")


def _public_fields(schema_id):
    fields = _fields(schema_id)
    if schema_id in ('proposal-apply-v1', 'proposal-review-v1', 'proposal-review-start-v1',
            'merge-apply-command-v1', 'migration-command-v1', 'proposal-authoring-v1', 'raw-import-execution-v1'):
        from .force_domain_result import schema
        return {'anyOf': [fields, schema()]}
    if schema_id == 'artifact-impact-v1':
        fields['properties']['force_provenance'] = _array({'type': 'object'})
    return fields


def result_json_schema(schema_id):
    if type(schema_id) is not str or schema_id not in RESULT_IDS:
        raise ValueError("Unknown local result schema")
    return {"$schema": DIALECT, "$id": schema_id,
        "description": "Implemented serialized field contract; producer invariants and bound file integrity are additional checks.",
        "x-specroad-validation-scope": "sarif_projection_only" if schema_id == "sarif-specroad-v1" else "result_fields_only",
        **_public_fields(schema_id)}


def validate_result_document(schema_id, value):
    validate_builtin(value, result_json_schema(schema_id))
