"""One-hop dependencies of reusable local checks in the live inventory.

Global membership, reachability, review and evidence decisions are always
computed from the complete current inputs. There is no cached graph closure.
"""
from hashlib import sha256
import json

from ._model_checks import _declared_targets


def neighborhoods(documents, values):
    """Fingerprint each incidence list, including missing and incoming links.

    Traverse sources in native order. Hash a neighbor once and include its
    binding per edge. A high-degree vertex never expands into a clique.
    """
    sources, links, relations = {}, {}, {}
    for doc in documents:
        data = values[doc.path]
        key = data['id']
        if key in sources:
            return None
        sources[key] = (doc.path, sha256(doc.content).hexdigest())
        links[key] = sha256()
        for edge in data['relations']:
            name = edge['relation_id']
            if name in relations:
                return None
            relations[name] = (key, edge['target'])

    def connect(left, label, right):
        # The same ordered tuple distinguishes both directions, including
        # when only the other endpoint changed its path or contents.
        payload = json.dumps([left, sources[left], label, right, sources.get(right)],
                             ensure_ascii=False, separators=(',', ':')).encode()
        mark = sha256(payload).digest()
        links[left].update(mark)
        if right in links:
            links[right].update(mark)

    for data in values.values():
        key = data['id']
        for edge in data['relations']:
            connect(key, ['relation', edge['relation_id']], edge['target'])
        for target, pointer, kind in _declared_targets(data):
            connect(key, ['field', pointer, kind], target)
        if data['artifact_type'] == 'relation_review':
            for endpoint in relations[data['relation_id']]:
                connect(key, ['review', data['relation_id']], endpoint)
    return {path: links[key].hexdigest() for key, (path, _) in sources.items()}
