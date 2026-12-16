"""One pass over disjoint native JSON sources. No project paths are opened."""
from hashlib import sha256
import json
import os
import re
import sys
from typing import NamedTuple

from ..graph._review_projection import content_hash, context_projection
from ..languages._container_projection import active_requirement
from ..model.canonical import canonical_json_sha256
from ..model.manifest_resources import artifact_entry
from ..runtime._local_jobs import interpreter, partitions, weighted_groups
from ..runtime.children import run_child
from ..storage.json_syntax import parse_json_object
from ._model_checks import check_document, _declared_targets
from .values import ModelDocument

_BOOTSTRAP = ('import sys; sys.path.insert(0, sys.argv[1]); '
              'from specroad.validation._document_jobs import _worker; _worker()')
_cpu_count = getattr(os, 'process_cpu_count', os.cpu_count)
# Amortize interpreter startup and the private copy of the registry.
_MIN_DOCUMENTS_PER_JOB = 256
_SHA = re.compile('[0-9a-f]{64}')


class _Observation(NamedTuple):
    path: str
    identity: str
    checksum: str
    fields: str
    language: str
    prose: bool
    entry: dict
    context: str | None
    declaration: tuple | None
    targets: tuple
    relation_hashes: tuple
    links_sha256: str


def worker_count(jobs, size):
    return min(jobs, _cpu_count() or 1, size // _MIN_DOCUMENTS_PER_JOB)


def _encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode()


def _receipt(request, rows):
    digest = sha256(request)
    digest.update(_encode(rows))
    return _encode([digest.hexdigest(), rows])


def _link_binding(path, checksum, targets, hashes):
    """Keep ordered links bound to one exact source across partition assembly."""
    return sha256(_encode([path, checksum, targets, hashes])).hexdigest()


def _inspect(request):
    from ..documents.blocks import ContentBlock
    from ..documents.prose import parse_prose
    from ..languages import evaluate_language
    from ..model.language_policy import LanguagePolicy
    from ..model.language_registry import LanguageRegistry
    from ..profiles.fields import observe_profile_fields

    rows, profile, configuration, registry_text = json.loads(request)
    merge = parse_json_object(profile.encode())['merge']
    registry = None
    if registry_text is not None:
        project = parse_json_object(configuration.encode())
        binding = project['language_registry']
        registry = LanguageRegistry(registry_text.encode(), expected_sha256=binding['sha256'],
                                    expected_version=binding['registry_version'])
        policy = LanguagePolicy(project.get('language_policy', {}))

    completed = []
    for path, text, endpoint in rows:
        document = ModelDocument(path, text.encode())
        digest = sha256(document.content).hexdigest()
        data = parse_json_object(document.content, path=path)
        source = check_document(document, data)
        # Keep findings local. The parent reproduces any affected diagnostics
        # at their original stages, with the actual scope and diagnostic policy.
        _, findings = observe_profile_fields(merge, data)
        language = 'absent'
        declaration = None
        if registry is not None and 'language' in data:
            result = evaluate_language(data['language'], policy=policy, registry=registry)
            language = 'repeat' if result['diagnostics'] else 'clean'
            if active_requirement(data):
                declaration = (data['language'], result['assessment'].get('canonical'), result['comparison_key'])
        prose = data['artifact_type'] == 'content_block' and data['block_kind'] in ('prose', 'admonition')
        if prose:
            parse_prose(ContentBlock(document.content, path=path))
        context = canonical_json_sha256(context_projection(data)) if endpoint else None
        targets = tuple(_declared_targets(data))
        hashes = tuple((edge['relation_id'], content_hash(edge)) for edge in data['relations'])
        completed.append(_Observation(path, source.identity.id, digest, 'repeat' if findings else 'clean',
                                      language, prose, artifact_entry(data), context, declaration, targets, hashes,
                                      _link_binding(path, digest, targets, hashes)))
    return _receipt(request, completed)


def _worker():
    sys.stdout.buffer.write(_inspect(sys.stdin.buffer.read()))


def _partition(model, documents, values, endpoints=frozenset(), *, local=False):
    registry = model.language_registry
    request = _encode([[(d.path, d.content.decode(), values[d.path]['id'] in endpoints) for d in documents],
                       model.profile.canonical_bytes.decode(), model.configuration_bytes.decode(),
                       None if registry is None else registry.source_bytes.decode()])
    if local:
        output = _inspect(request)
    else:
        command, cwd = interpreter(_BOOTSTRAP)
        result = run_child(command, cwd=cwd, environment={'LANG': 'C.UTF-8'}, input_bytes=request)
        if result.returncode != 0:
            return None
        output = result.stdout
    _, rows = json.loads(output)
    if _receipt(request, rows) != output:
        return None
    return _confirm(model, documents, values, endpoints, rows)


def _confirm(model, documents, values, endpoints, rows):
    registry = model.language_registry
    if type(rows) is not list or len(rows) != len(documents):
        return None
    confirmed = []
    for doc, row in zip(documents, rows):
        if type(row) is not list or len(row) != len(_Observation._fields):
            return None
        path, identity, checksum, fields, language, prose, entry, context, declaration, targets, hashes, binding = row
        data = values[doc.path]
        expected = data['artifact_type'] == 'content_block' and data.get('block_kind') in ('prose', 'admonition')
        languages = ('clean', 'repeat') if registry is not None and 'language' in data else ('absent',)
        if (path != doc.path or identity != data['id']
                or checksum != sha256(doc.content).hexdigest() or fields not in ('clean', 'repeat')
                or language not in languages or prose is not expected
                or type(entry) is not dict or type(entry.get('revision')) is not int
                or type(entry.get('sha256')) is not str or not _SHA.fullmatch(entry['sha256'])
                or entry != {'kind': 'artifact', 'id': identity, 'artifact_type': data['artifact_type'],
                             'revision': data['revision'], 'sha256': entry['sha256']}):
            return None
        if identity in endpoints:
            if type(context) is not str or not _SHA.fullmatch(context):
                return None
        elif context is not None:
            return None
        if registry is not None and active_requirement(data):
            if (type(declaration) is not list or len(declaration) != 3 or declaration[0] != data['language']
                    or any(v is not None and type(v) is not str for v in declaration[1:])):
                return None
            declaration = tuple(declaration)
        elif declaration is not None:
            return None
        if (type(targets) is not list or type(hashes) is not list
                or binding != _link_binding(path, checksum, targets, hashes)
                or len(hashes) != len(data['relations'])):
            return None
        for pair, edge in zip(hashes, data['relations']):
            if (type(pair) is not list or len(pair) != 2 or pair[0] != edge['relation_id']
                    or type(pair[1]) is not str or not _SHA.fullmatch(pair[1])):
                return None
        for item in targets:
            if (type(item) is not list or len(item) != 3 or type(item[0]) is not str
                    or type(item[1]) is not str or not item[1].startswith('/')
                    or (item[2] is not None and type(item[2]) is not str)):
                return None
        confirmed.append(_Observation(path, identity, checksum, fields, language, prose, entry,
                                      context, declaration, tuple(map(tuple, targets)), tuple(map(tuple, hashes)), binding))
    return confirmed


def _endpoints(values):
    endpoints = {v['id'] for v in values.values() if v['relations']}
    endpoints.update(edge['target'] for v in values.values() for edge in v['relations'])
    return endpoints


def inspect_documents(model, values, workers):
    return _inspect_groups(model, model.documents, values, workers, _endpoints(values))


def _inspect_groups(model, documents, values, workers, endpoints):
    batches = weighted_groups(documents, workers, lambda d: len(d.content))

    def check(i):
        return _partition(model, batches[i], values, endpoints)

    groups = partitions(workers, check)
    if groups is None or any(group is None for group in groups):
        return None
    return [row for group in groups for row in group]


def reuse_documents(model, values, jobs, session):
    """Match only local facts. Rediscover current endpoints in both directions."""
    from ._cache_inputs import neighborhoods
    try:
        dependencies = neighborhoods(model.documents, values)
        if dependencies is None:
            return None
        endpoints = _endpoints(values)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError, MemoryError):
        # Unknown or ill-formed references belong to the native diagnostic path.
        return None
    session.dependencies = dependencies
    count = sum(value['id'] in endpoints for value in values.values())
    hits, missing = [], []
    for doc in model.documents:
        item = session.rows.get(doc.path)
        match = None
        if type(item) is list and len(item) == 2 and item[0] == dependencies[doc.path]:
            try:
                match = _confirm(model, (doc,), values, endpoints, [item[1]])
            except (TypeError, KeyError, ValueError, IndexError, RecursionError):
                pass
        if match:
            hits.extend(match)
        else:
            missing.append(doc)
    session.rows.clear()
    workers = worker_count(jobs, len(missing))
    active = max(workers, 1) if missing else 0
    session.begin('artifacts', len(values), active)
    session.begin('contexts', count, active if count else 0)
    try:
        if workers >= 2:
            fresh = _inspect_groups(model, missing, values, workers, endpoints)
        else:
            fresh = []
            for start in range(0, len(missing), 512):
                group = _partition(model, missing[start:start + 512], values, endpoints, local=True)
                if group is None:
                    return None
                fresh.extend(group)
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, RecursionError, MemoryError):
        # The speculative local pass cannot decide which error the CLI reports.
        return None
    if fresh is None:
        return None
    reason = ('input_changed_or_new' if session.status == 'loaded' else session.status) if missing else None
    context_hits = sum(row.context is not None for row in hits)
    session.end('contexts', count, context_hits, reason if context_hits < count else None)
    session.end('artifacts', len(values), len(hits), reason)
    by_path = {row.path: row for row in hits + fresh}
    return [by_path[doc.path] for doc in model.documents]
