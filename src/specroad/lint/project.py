"""Current whole-project lint using native Core, SRX and literal contracts."""
from ..authoring._inspection_snapshot import InspectionSnapshot
from ..changes._target_materialization import validation_resources
from ..migration.model_inputs import records
from ..model.errors import ModelError
from ..diagnostics import Diagnostic, assess_diagnostics
from .nonliteral import lint_core
from .core import lint_literals
from .values import Glossary, LiteralPolicy
from ._matching import _occurrences

# Only explicit prose fields are Core placeholder subjects. Extension data,
# actors, identifiers, paths, evidence and control metadata remain passive.
_PROSE = frozenset(('title', 'statement', 'description', 'rationale', 'definition',
    'success_criterion', 'outcome', 'preconditions', 'postconditions', 'exceptions',
    'main_flow', 'trigger', 'context', 'decision', 'alternatives', 'consequences',
    'validation_method', 'reevaluation_condition', 'done_criteria', 'response',
    'scope', 'object', 'timing', 'thresholds', 'deviation_conditions', 'text',
    'purpose', 'contract', 'expected_result', 'procedure', 'steps'))


def text_fields(value):
    pending = [('/' + key.replace('~', '~0').replace('/', '~1'), child)
        for key, child in value.items() if key in _PROSE]
    result = []
    while pending:
        pointer, child = pending.pop()
        if type(child) is str:
            result.append((pointer, child))
        elif type(child) is list:
            pending.extend((pointer + '/' + str(i), item) for i, item in enumerate(child))
        elif type(child) is dict:
            pending.extend((pointer + '/' + key.replace('~', '~0').replace('/', '~1'), item)
                for key, item in child.items())
    return tuple(sorted(result))


def lint_model(model, *, selected_ids=None, fail_on='error', strict=False, allow_empty_selection=False):
    sources = records(model)
    core = lint_core(sources, selected_ids=selected_ids, profile=model.profile,
        fail_on=fail_on, strict=strict, allow_empty_selection=allow_empty_selection)
    selected = core['checked_ids']
    from ..validation.production import profile_lint_findings
    findings = list(core['diagnostics'])
    findings.extend(profile_lint_findings(sources, selected, model.profile.data,
        validation_resources(model), legacy=getattr(model, 'legacy_manifest', None)))
    from ..storage.domain_artifact import DomainArtifact
    glossary = Glossary(tuple(DomainArtifact(r.source_bytes, path=r.path, expected_type='term')
        for r in sources if r.identity.artifact_type == 'term'))
    from ..languages.packages import compose_language_packages
    literal_observations, language_observations = [], {}
    for record in sources:
        value = record.data
        if record.identity.id not in selected:
            continue
        fields = text_fields(value)
        if value['maturity'] == 'approved':
            for pointer, text in fields:
                for literal in ('TBD', 'TODO', 'FIXME'):
                    for start, end in _occurrences(text, literal):
                        findings.append(dict(code='SRV033', severity='error', reason='open_placeholder',
                            artifact_id=record.identity.id, path=record.path, pointer=pointer,
                            literal=literal, start=start, end=end, offset_unit='unicode_codepoint'))
        if 'language' not in value:
            continue
        language = value['language']
        if language not in language_observations:
            language_observations[language] = compose_language_packages(language,
                activated=model.configuration.data.get('language_packages', []),
                resources=tuple(model.language_packages)).data
        composition = language_observations[language]
        for rule in composition['literal_rules']:
            observed = lint_literals(value, glossary=glossary,
                policy=LiteralPolicy.from_value(rule['definition']), path=record.path)
            literal_observations.append(observed)
            findings.extend(observed['diagnostics'])
    # The complete observations remain available; normalized diagnostics carry
    # the native path/subject and explicit language unavailability to JSON/SARIF.
    diagnostics = []
    seen = set()
    for item in findings:
        key = (item['code'], item.get('artifact_id'), item.get('path'), item.get('pointer'),
            item.get('start'), item.get('reason'), item.get('rule_id'))
        if key in seen:
            continue
        seen.add(key)
        diagnostics.append(Diagnostic(item['code'], item.get('severity', 'error'), 'lint',
            item.get('reason', 'Lint finding'), artifact_id=item.get('artifact_id'),
            path=item.get('path'), rule_id=item.get('rule_id'), rationale=item.get('reason')))
    for language, report in sorted(language_observations.items()):
        for item in report['diagnostics']:
            diagnostics.append(Diagnostic(item['code'], item['severity'], 'lint', item['reason'],
                rationale=language + ': ' + item['reason']))
    assessment = assess_diagnostics(diagnostics, checked_ids=selected, complete=True,
        fail_on=fail_on, strict=strict)
    return assessment, dict(format_version='native-lint-v1', **assessment.as_dict(),
        core=core, native_findings=findings, literal_checks=literal_observations,
        language_capabilities=language_observations, optional_analyzers_started=False,
        full_model_validation=False)
