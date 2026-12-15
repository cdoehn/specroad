"""Disjoint profile rules over an identical, complete SRX environment."""
from types import SimpleNamespace

from ..graph.relations import SourceRelations
from ..model.configuration import ProjectConfiguration
from ._inventory import current_inventory
from ._phase_jobs import _encode, confirmation, observe, worker_count

_MIN_RULE_SUBJECTS = 256
_MAX_SOURCE_COPIES = 128 * 1024 * 1024


def inspect_rules(common, batch):
    from .production import profile_lint_findings
    records, subjects, project, limits, selected = common
    sources = tuple(SourceRelations(raw.encode(), path=path) for path, raw in records)
    resources = SimpleNamespace(configuration=ProjectConfiguration(project))
    if any(rule['rule_id'] != identity for identity, rule in batch):
        raise ValueError('lint rule input mismatch')
    rules = [rule for _, rule in batch]
    profile = {'merge': {'lint_rules': rules, 'hard_limits': limits}}
    issues = profile_lint_findings(sources, subjects, profile, resources, configuration=selected)
    repeat = {issue['rule_id'] for issue in issues}
    return [confirmation(item, 'repeat' if item[0] in repeat else 'clean') for item in batch]


def remaining(context, profile, resources):
    """Replay findings through the original diagnostic boundary in rule order."""
    active = current_inventory()
    rules = profile['merge']['lint_rules']
    if active is None or active.jobs < 2 or context.legacy_manifest is not None or len(rules) < 2:
        return rules
    sources = context.source_records
    # Each interpreter needs the entire graph, unlike disjoint artifact jobs.
    size = sum(len(source.source_bytes) for source in sources)
    workers = min(worker_count(active.jobs, len(rules), 1), 4,
                  _MAX_SOURCE_COPIES // max(1, size),
                  len(rules) * len(context.subjects) // _MIN_RULE_SUBJECTS)
    if workers < 2:
        return rules
    common = [[(r.path, r.source_bytes.decode()) for r in sources], context.subjects,
              resources.configuration.data, profile['merge']['hard_limits'], context.configuration_data]
    items = [(rule['rule_id'], rule) for rule in rules]
    observed = observe('lint', common, items, workers, lambda item: len(_encode(item[1]['program'])))
    if observed is None:
        return rules
    return [rule for rule in rules if observed[rule['rule_id']] != 'clean']
