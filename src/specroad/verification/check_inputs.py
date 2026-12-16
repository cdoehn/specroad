"""Named product inputs for future checks. Never infer old inputs from current files."""
from collections import defaultdict, deque
from hashlib import sha256

from ..graph._review_projection import context_projection, content_hash
from ..model.canonical import canonical_json_sha256 as digest
from ..model.errors import ModelError
from ..storage.json_syntax import parse_json_object
from ._required_keys import _key
from ._subject_binding import subject_context_sha256

PATH = 'specroad-checks-v1.json'
VERSION = 'specroad-check-inputs-v1'
KEY_FIELDS = ('subject_artifact_id', 'contract_id', 'test_id', 'check_id')


def _rules(model):
    # No result, ledger, evaluation, reservation or plan inventory as a stand-in
    # for rules. External inputs consumed by the runner remain manifest entries.
    return digest(dict(project=sha256(model.configuration_bytes).hexdigest(),
        profile=model.profile.binding(), packages=[p.binding() for p in model.language_packages],
        resources=[dict(path=f.path, sha256=sha256(f.content).hexdigest()) for f in model.resource_files],
        forced=list(model.force_provenance), projections=['relation_context_hash-v1',
                                                         'verification_context_hash-v1']))


def build_inputs(model, records, required):
    """Resolve each obligation from native data, independently of any descriptor."""
    pairs, graph = defaultdict(list), defaultdict(list)
    for identity, value in records.items():
        for edge in value.get('relations', ()):
            target = edge['target']
            if edge['type'] == 'verified_by':
                pairs[identity, target].append(edge)
            elif edge['type'] != 'produces':
                graph[identity].append((target, edge))
                if edge['type'] in ('constrains', 'conflicts_with', 'duplicates', 'supersedes'):
                    graph[target].append((identity, edge))
    rules = _rules(model)
    hashes = {}
    checks = []
    for key in required['required_checks']:
        subject, contract, test = (key[field] for field in KEY_FIELDS[:3])
        edges = pairs[subject, contract]
        if len(edges) != 1:
            raise ModelError('verification_relation_ambiguous')
        edge, = edges
        root = [edge['relation_id']]
        parts = []

        def add(field, path, sha):
            parts.append(dict(field=field, path=path, sha256=sha))

        add('relation', root, content_hash(edge))
        add('rules', root, rules)
        add('configuration', root, digest(required['configuration_hash']))
        add('slot', root + [contract], digest(key))
        queue = deque((item, root + [item]) for item in dict.fromkeys((subject, contract, test))
                      if item is not None)
        visited, seen_edges = set(), set()
        while queue:
            identity, path = queue.popleft()
            if identity in visited:
                continue
            visited.add(identity)
            value = records[identity]
            if identity not in hashes:
                hashes[identity] = (digest(context_projection(value)), subject_context_sha256(value))
            review, verification = hashes[identity]
            add('context', path, review)
            add('verification_context', path, verification)
            for field in ('oracle', 'preconditions', 'verification_waiver'):
                if field in value:
                    add(field, path, digest(value[field]))
            for target, link in sorted(graph[identity], key=lambda pair: pair[1]['relation_id']):
                if link['relation_id'] in seen_edges:
                    continue
                seen_edges.add(link['relation_id'])
                step = path + [link['relation_id'], target]
                add('prerequisite', step, content_hash(link))
                if target not in visited:
                    queue.append((target, step))
        checks.append({**{name: key[name] for name in KEY_FIELDS}, 'relation_id': root[0],
                       'components': sorted(parts, key=lambda p: (p['path'], p['field']))})
    return dict(format_version=VERSION, project_id=required['project_id'], checks=checks)


def read_inputs(raw, project_id, selection):
    """An old slice can relax only this one named input, never another file."""
    error = ModelError('check_inputs_invalid')
    data = parse_json_object(raw)
    if (set(data) != {'format_version', 'project_id', 'checks'}
            or data['format_version'] != VERSION or data['project_id'] != project_id
            or type(data['checks']) is not list or not data['checks']
            or len(data['checks']) != len(selection)):
        raise error
    checks = {}
    keys = sorted(selection)
    for position, entry in enumerate(data['checks']):
        if (type(entry) is not dict or set(entry) != {*KEY_FIELDS, 'relation_id', 'components'}
                or type(entry['relation_id']) is not str
                or type(entry['components']) is not list or not entry['components']
                or any(type(entry[k]) is not str and not (k == 'test_id' and entry[k] is None)
                       for k in KEY_FIELDS)):
            raise error
        key = _key(entry)
        if key != keys[position] or entry['test_id'] == '':
            raise error
        seen = set()
        for part in entry['components']:
            if (type(part) is not dict or set(part) != {'field', 'path', 'sha256'}
                    or type(part['field']) is not str or type(part['path']) is not list
                    or not part['path'] or part['path'][0] != entry['relation_id']
                    or any(type(v) is not str for v in part['path'])
                    or type(part['sha256']) is not str or len(part['sha256']) != 64
                    or any(c not in '0123456789abcdef' for c in part['sha256'])):
                raise error
            identity = part['field'], tuple(part['path'])
            if identity in seen:
                raise error
            seen.add(identity)
        checks[key] = entry
    return checks
