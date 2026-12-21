"""Replaceable human presentation. Never use its text or layout as an oracle."""

import json

from .results import CommandResult, FailureKind, ResultStatus, normalize_result
from .terminal import DisplayPolicy, TerminalWriter
from .help_display import render_help


def _detail_rows(values, indent=""):
    pairs = values.items() if isinstance(values, dict) else enumerate(values, start=1)
    for key, value in pairs:
        label = str(key).replace("_", " ")
        if isinstance(value, (dict, list)) and value:
            yield indent, label
            yield from _detail_rows(value, indent + "  ")
        else:
            if value is None or value == [] or value == {}:
                text = "none"
            elif isinstance(value, bool):
                text = "yes" if value else "no"
            else:
                text = str(value)
            yield indent, label + ": " + text


def _selection_lines(view):
    selection = view['selection']
    yield f"Review set  {selection['project_id']}  {' / '.join(selection['rules']['profiles'])}"
    for row in selection['relations']:
        edge, status = row['relation'], row['status']
        yield f"{row['relation_id']}  {edge['type']}  {status['status']}  {status['reason'] or ''}"
        if row['requires_individual_resolution']:
            yield '  Resolve individually before including this relation in a confirmation.'
        for side in ('source', 'target'):
            key = row[side]['artifact_id']
            artifact = selection['artifacts'][key]
            yield f"  {side.capitalize()}  {key}  rev {row[side]['revision']}  {artifact.get('title', '')}"
            for field in ('statement', 'description', 'body', 'text'):
                if artifact.get(field):
                    yield f"    {field}  {artifact[field]}"
        if edge.get('rationale'):
            yield '  Rationale  ' + edge['rationale']
        for decision in row['history']:
            label = 'Selected' if status['selected_review_id'] == decision['id'] else 'Historical'
            yield (f"  {label}  {decision['id']}  {decision['decision']}  {decision['reviewer']['actor_id']}  "
                   f"{decision.get('reviewed_at', decision['created_at'])}  {decision.get('reason', '')}")
    if selection['ai_findings']:
        yield 'AI observations only. Currency and verification results have not been checked here.'
        for item in selection['ai_findings']:
            yield (f"  {item['evidence_id']}  {item['producer']['producer_id']}  {item['origin']}  "
                   f"{item['produced_at']}  {item['result']}  {', '.join(item['relation_ids'])}")
    yield 'Selection SHA-256  ' + view['selection_sha256']
    yield 'Read-only. Inspect full artifact fields, provenance and hashes with --format json.'


def _relation_lines(report):
    counts = report['counts']
    yield f"{counts['relations']} relations"
    for field in ('formal_review', 'professional_review', 'technical', 'verification'):
        yield field.replace('_', ' ').capitalize() + '  ' + ', '.join(
            f"{name} {count}" for name, count in sorted(counts[field].items()))
    for reason in report['reasons']:
        yield '  ' + reason
    for row in report['rows']:
        formal, verification = row['formal_review'], row['verification']
        yield f"{row['relation_id']}  {row['source_id']} -> {row['target_id']}"
        yield f"  Formal review  {formal['status']}  {formal['reason']}"
        if formal['proof']:
            proof = formal['proof']
            actor = proof['reviewer'] or {}
            yield f"    {proof['id']}  {actor.get('actor_id', '?')}  {proof['reviewed_at']}"
        observed = verification['observed']
        yield f"  Professional review  {observed['professional_review']}  Technical  {observed['technical']}"
        yield f"  Evidence  {verification['status']}  {', '.join(verification['reasons'])}"
        for change in formal['changes']:
            yield '    ' + change['field'] + '  ' + ' -> '.join(change['path'])
        for check in verification['checks']:
            yield f"    {check['check_id']}  {check['status']}  {', '.join(check['reasons'])}"
            for proof in check['evidence']:
                yield (f"      {proof['id']}  {proof['producer']['producer_id']}  {proof['produced_at']}  "
                       f"{proof['kind']}  {proof['basis']}  {proof['result']}  {', '.join(proof['reasons'])}")
            for change in check['changes']:
                yield '      ' + change['field'] + '  ' + ' -> '.join(change['path'])
        for action in formal['actions'] + verification['actions']:
            yield '  ' + action
    yield 'Read-only comparison. No approval granted.'


def _release_lines(report):
    """Bound the terminal summary independently of the size of the JSON inventory."""
    from itertools import pairwise
    from ..planning._readiness_index import ScopePathIndex
    view = report['explanation']
    yield f"{report['release_id']}  {report['status']}"
    if 'external_runs' in report:
        external = report['external_runs']
        count = sum(row['machine_verified'] for row in external['assignments'])
        yield f"External runs  {external['status']}  {count} machine-verified assignments"
        if external['superseded']:
            yield f"  {len(external['superseded'])} superseded assignments retained for audit"
        if external['reasons']:
            yield '  ' + ', '.join(external['reasons'])
    if view['provisional']:
        yield "Provisional work list  " + ", ".join(view["provisional_reasons"])
    if view['scope_error'] is not None:
        error = view['scope_error']
        yield 'No scope path available  ' + error['reason']
        diagnostic = error['diagnostic']
        for field in ('source_id', 'relation_id', 'target_id', 'configuration_id', 'pointer'):
            if diagnostic.get(field):
                yield f"  {field}  {diagnostic[field]}"
    paths = ScopePathIndex(view['scope_paths'])

    def path(subject):
        chain = paths.to_artifact(subject)
        if not chain:
            return 'unresolved'
        steps = [f"{parent['id']} ({child['via']} {child['relation_type'] or child['pointer']})"
                 for parent, child in pairwise(chain)]
        steps.append(subject)
        return ' / '.join(steps)

    for name in ('approvals', 'relations', 'risks', 'checks', 'other'):
        group = view['groups'][name]
        summary = ', '.join(f"{key} {count}" for key, count in sorted(group['by_status'].items()))
        yield f"{name.capitalize()}  {group['open_count']} open  {summary}".rstrip()
        shown = 0
        for row in group['items']:
            if not row['open']:
                continue
            subject = row['subject_id']
            yield f"  {row['id']}  {row['status']}"
            if name == 'relations':
                yield f"    {subject}  {row['relation_type']}  {row['target_id']}"
                if row['external_dependency']:
                    yield '    Dependency outside release seeds'
                if row['review_in_scope'] is False:
                    yield '    Review outside release scope'
            elif name == 'risks':
                impact = row['impact'] if row['impact'] is not None else 'unspecified'
                yield f"    Impact {impact}  Mitigations {len(row['mitigation_ids'])}  Checks {len(row['check_ids'])}"
                yield "    Residual risk  " + (row['acceptance_rationale'] or 'no acceptance rationale')
            elif name == 'checks':
                key = row['key']
                yield f"    {key['contract_id']}  {key['check_id']}  Test {key['test_id'] or 'none'}"
            elif name == 'other':
                yield "    Gate  " + row['gate_id']
                shown_reviews = 0
                for review in row['profile_reviews']:
                    if review['status'] == 'confirmed':
                        continue
                    if shown_reviews == 3:
                        yield '    See JSON for further reviews'
                        break
                    yield f"    {review['kind']}  {review['review_id']}  {review['status']}"
                    shown_reviews += 1
            proof = row.get('review')
            if proof:
                actor = proof['reviewer'] or {}
                label = 'History' if proof.get('selected') is False else 'Recorded'
                yield f"    {label}  {proof['decision']}  {actor.get('actor_id', 'unknown')}"
                if proof.get('reason'):
                    yield '    ' + proof['reason']
            if subject:
                yield "    Scope  " + path(subject)
            yield "    " + ", ".join(row['reasons'])
            yield f"    {row['required_actor']}  {row['next_action']}"
            shown += 1
            if shown == 3:
                break
        if group['open_count'] > shown:
            yield f"  {group['open_count'] - shown} more open"
    yield 'Use --explain --format json for all items. This view grants no approval.'


class PrettyRenderer:
    """Narrow, append-only phases, progress, diagnostics and final summaries.

    Progress is supplied by actual work, never a fabricated percentage. This
    presenter neither executes commands nor changes their outcomes.
    """

    def __init__(self, out, err, *, no_color=False, quiet=False):
        self.out = out
        self.err = err
        policy = DisplayPolicy.from_streams(out, err, no_color=no_color, quiet=quiet)
        self.width = policy.width
        self.unicode = policy.unicode
        self.quiet = policy.quiet
        self._terminal = TerminalWriter(policy)

    def _line(self, stream, text="", *, style=None, prefix=""):
        self._terminal.line(stream, text, style=style, prefix=prefix)

    def phase(self, label):
        if not self.quiet:
            mark = "◌" if self.unicode else ">"
            self._line(self.err, label, style="phase", prefix=mark + " ")

    def progress(self, completed, total=None, *, label="Work"):
        if self.quiet:
            return
        if type(completed) is not int or completed < 0:
            return
        if total is None:
            message = f"{label}: {completed} units completed"
        elif type(total) is int and total >= completed and total > 0:
            message = f"{label}: {completed}/{total} units ({100 * completed // total}%)"
        else:
            message = f"{label}: {completed} units completed"
        self.phase(message)

    def finish(self, outcome: CommandResult):
        # Immutable semantic data is projected, never modified for display.
        document = outcome.as_dict()
        payload = document["result"]
        # Operational failures without a result document are stderr messages.
        # Actual domain results (including failed policy reports) remain stdout.
        operational = (outcome.status is ResultStatus.FAILED
                       and outcome.failure is not FailureKind.POLICY
                       and payload is None and outcome.result_ref is None)
        stream = self.err if operational else self.out
        is_help = outcome.command == "help" and isinstance(payload, dict) and "topic" in payload
        if not self.quiet:
            self._line(stream, "SpecRoad  /  " + outcome.command, style="help_heading" if is_help else "title")
            length = min(88, self.width) if is_help else self.width
            self._line(stream, ("─" if self.unicode else "-") * length, style="help_rule" if is_help else "muted")
        if is_help:
            render_help(self._terminal, stream, payload)
        elif (outcome.command == 'release.readiness' and isinstance(payload, dict)
              and 'explanation' in payload):
            for line in _release_lines(payload):
                self._line(stream, line)
        elif (outcome.command == 'relation.status' and isinstance(payload, dict)
              and 'review_set' in payload.get('observation', {})):
            for line in _selection_lines(payload['observation']['review_set']):
                self._line(stream, line)
        elif (outcome.command == 'relation.status' and isinstance(payload, dict)
              and 'explanation' in payload.get('observation', {})):
            for line in _relation_lines(payload['observation']['explanation']):
                self._line(stream, line)
        elif payload is not None:
            self._line(stream, json.dumps(payload, ensure_ascii=True, indent=2, allow_nan=False))
        if document['project'] is not None:
            self._line(stream, "Project", style="title")
            self._line(stream, json.dumps(document['project'], ensure_ascii=True, indent=2, allow_nan=False))
        if outcome.result_ref is not None:
            reference = outcome.result_ref.as_dict()
            self._line(stream, "Complete external result", style="title")
            for name, value in reference.items():
                self._line(stream, f"{name}: {value}", prefix="  ")
        if document['diagnostics']:
            self._line(stream, "Diagnostics", style="title")
            self._line(stream, json.dumps(document['diagnostics'], ensure_ascii=True, indent=2, allow_nan=False))
        # The machine envelope retains every field. Show meaningful additional
        # state directly to the operator, including force and validation evidence.
        summary = document["summary"]
        if (summary.keys() - {"complete", "validation_status", "force"}
                or not outcome.complete or outcome.validation_status != "unknown"
                or outcome.force["requested"] or outcome.force["used"]):
            self._line(stream, "Details", style="title")
            for indent, line in _detail_rows(summary):
                self._line(stream, line, prefix=indent)
        if outcome.partial_scope is not None:
            self._line(stream, "Explicit partial scope: " + outcome.partial_scope, style="warning")
        if outcome.continuation is not None:
            claim = outcome.continuation.claim
            self.progress(claim.completed_units, claim.total_units)
            self._line(stream, "Checkpoint: " + claim.checkpoint)
            self._line(stream, "Next action: work.resume; work_dir=" + claim.work_dir)
        if not self.quiet or outcome.status in (ResultStatus.FAILED, ResultStatus.FORCED, ResultStatus.CONTINUATION_REQUIRED):
            states = {
                ResultStatus.SUCCESS: ("success", "✓" if self.unicode else "+", "Completed"),
                ResultStatus.FORCED: ("warning", "!", "Forced execution; validation remains separate"),
                ResultStatus.PARTIAL: ("warning", "!", "Completed explicit partial scope"),
                ResultStatus.FAILED: ("error", "×" if self.unicode else "X", "Failed"),
                ResultStatus.CONTINUATION_REQUIRED: ("warning", "↻" if self.unicode else ">", "Continuation required"),
            }
            style, symbol, label = states[outcome.status]
            if outcome.failure is not None:
                label += " / " + outcome.failure.name.lower()
            counts = {severity: sum(item.severity == severity for item in outcome.diagnostics)
                      for severity in ("error", "warning", "info")}
            self._line(self.out)
            self._line(stream, label + f"  |  {counts['error']} errors, {counts['warning']} warnings",
                       prefix=symbol + " ", style=style)


def render(status: int, out, err) -> None:
    """Compatibility entry for the original bootstrap presenter."""
    PrettyRenderer(out, err).finish(normalize_result(status, "help" if status == 0 else "unknown"))
