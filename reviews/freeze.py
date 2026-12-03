"""Reconstruct the first T.10 edition from actual review evidence, before evaluation."""
from collections import Counter
from hashlib import sha256
from pathlib import Path

from .contracts import digest, require
from .evidence import item_binding
from .language_corpus import LABELS, corpus_scope, linguistic_id, text_hash
from .repository import load_repository, read_bytes, read_file


def edition(review_root):
    root = Path(review_root)
    modules, reports = load_repository(root)
    module = modules['language-corpus']
    report = next(result for result in reports if result['module_id'] == module['id'])
    require(report['review_coverage_complete'], 'Corpus has open review or permission decisions')
    items = {item['id']:item for item in module['items']}
    rows = {row['id']:row for row in report['items']}
    scope = corpus_scope(module)
    rights = items['provenance-approval']
    require(rights['section'] == 'provenance' and rights['metadata'].get('corpus_sha256') == scope,
            'Permission must bind the entire edition')
    authorizations = [d for d in rows[rights['id']]['reviews']
                      if not d['superseded'] and d['verdict'] == 'accept' and
                      d.get('review_kind') == 'owner_authorization']
    require(authorizations and all(d['license'] == 'MIT' for d in authorizations),
            'The MIT edition requires its matching owner decision')
    authorization_ids = sorted(d['review_id'] for d in authorizations)
    record_ids = set(authorization_ids)
    counts, unique = Counter(), set()
    cases = []
    for key, item in sorted(items.items()):
        if key == rights['id']:
            continue
        label = item['section']
        meta = item['metadata']
        require(linguistic_id(key) and key.startswith(label+'-') and label == meta.get('intended_language'),
                'Invalid corpus identity or label')
        part = 'long' if key.split('-')[1].startswith('L') else 'short_technical'
        require(meta.get('partition') == part, 'Invalid corpus partition')
        original = item['text']
        require(part != 'long' or 80 <= len(original) <= 500, 'Long case outside 80–500 codepoints')
        h = text_hash(original)
        require(h == meta.get('text_sha256') and (label,h) not in unique, 'Changed or duplicate corpus text')
        unique.add((label,h))
        counts[label,part] += 1
        decisions = [d for d in rows[key]['reviews'] if not d['superseded'] and d['verdict'] == 'accept']
        evidence = sorted(d['review_id'] for d in decisions)
        record_ids.update(evidence)
        cases.append(dict(id=key, language=label, partition=part, text=original, text_sha256=h,
                          item_sha256=item_binding(module,item), review_ids=evidence))
    expected = {(lang,part):n for lang in LABELS for part,n in [('long',20),('short_technical',5)]}
    require(counts == expected, 'Incomplete or unexpected population for T.10 edition 1')
    bindings = {}
    for key in sorted(record_ids):
        record = read_file(root/'results'/module['id']/(key+'.json'))
        bindings[key] = dict(kind=record.get('review_kind','human'), sha256=digest(record))
    notice_name = 'licenses/language-corpus-MIT.txt'
    notice_hash = sha256(read_bytes(root/notice_name)).hexdigest()
    return dict(format_version=1, edition='T.10-1', corpus_sha256=scope, module_sha256=digest(module),
                source=module['source'], license=dict(id='MIT', notice='reviews/'+notice_name, notice_sha256=notice_hash,
                authorization_ids=authorization_ids, item_sha256=item_binding(module,rights)),
                review_records=bindings, cases=cases)
