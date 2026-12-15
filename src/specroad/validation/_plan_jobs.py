"""Confirm independent Markdown carriers against the live reader's first parse."""
from copy import deepcopy
from hashlib import sha256

from ..storage.plan_markdown import parse_plan
from ._phase_jobs import _encode, confirmation, observe, worker_count

_MIN_PLAN_BYTES = 128 * 1024


def _signature(source):
    # Include physical source locations, not just projected values. A second
    # parse must agree on every section, even when two headings look alike.
    digest = sha256(source.source_bytes)
    for section in source.sections:
        spans = [section.header, section.metadata, section.body, section.title,
                 section.display_id, section.checkbox]
        digest.update(_encode([sha256(section.artifact._encoded).hexdigest(), section.indent, section.line,
                               [None if s is None else [s.start, s.end] for s in spans]]))
    return digest.hexdigest()


def inspect_plans(prefix, batch):
    return [confirmation(item, _signature(parse_plan(item[1].encode(), path=item[0], id_prefix=prefix)))
            for item in batch]


def prepare_plans(active, model):
    sources = model.plan_sources
    workers = worker_count(active.jobs, len(sources), 1)
    if workers < 2 or sum(len(s.source_bytes) for s in sources) < _MIN_PLAN_BYTES:
        return
    prefix = model.configuration.id_prefix
    items = [(s.path, s.source_bytes.decode()) for s in sources]
    verified = observe('plans', prefix, items, workers, lambda item: len(item[1]))
    if verified is None or any(verified[s.path] != _signature(s) for s in sources):
        # No entry is retained. The next ownership pass parses every carrier
        # in its original order, including any malformed input.
        return
    active.plans = {s.path: (prefix, deepcopy(s)) for s in sources}
