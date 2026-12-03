"""Rebuild the one contracted reference set; exercise rejection on two tiny items."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import pytest

from reviews.contracts import ReviewError
from reviews.freeze import edition
from test_corpus_review_kinds import evidence, small_corpus
from test_repository_reviews import store


ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / 'verification/fixtures/language_corpus_t10.json'


def test_frozen_originals_match_the_reviewed_evidence_and_full_language_inventory():
    frozen = json.loads(FROZEN.read_bytes())
    assert FROZEN.with_suffix('.sha256').read_text() == sha256(FROZEN.read_bytes()).hexdigest()+'  '+FROZEN.name+'\n'
    assert edition(ROOT/'reviews') == frozen
    rows = frozen['cases']
    assert len(rows) == len({row['id'] for row in rows}) == 225
    scope = []
    kinds = Counter()
    for row in rows:
        h = sha256(row['text'].encode('utf-8')).hexdigest()
        assert h == row['text_sha256']
        scope.append(dict(id=row['id'], language=row['language'], partition=row['partition'], text_sha256=h))
        kinds.update({frozen['review_records'][rid]['kind'] for rid in row['review_ids']})
        if row['partition'] == 'long':
            assert 80 <= len(row['text']) <= 500
    raw = json.dumps(sorted(scope,key=lambda row:row['id']),ensure_ascii=False,
                     sort_keys=True,separators=(',',':')).encode('utf-8')
    assert sha256(raw).hexdigest() == frozen['corpus_sha256']
    assert Counter((r['language'],r['partition']) for r in rows) == {
        (label,part):count for label in ('de','en','hi','id','pt','es','ru','ja','zh')
        for part,count in [('long',20),('short_technical',5)]}
    assert kinds == {'human':25,'ai_language':200}
    assert frozen['license']['id'] == 'MIT'
    assert all(frozen['review_records'][rid]['kind']=='owner_authorization'
               for rid in frozen['license']['authorization_ids'])


def test_linguistic_review_without_permission_cannot_freeze(tmp_path):
    module = small_corpus()
    root = store(tmp_path/'reviews', module, [evidence(module,'ai_language')])
    with pytest.raises(ReviewError, match='open review or permission'):
        edition(root)


def test_complete_reviews_of_an_undersized_corpus_cannot_freeze(tmp_path):
    module = small_corpus()
    root = store(tmp_path/'reviews', module,
                 [evidence(module,'ai_language'),evidence(module,'owner_authorization',2)])
    with pytest.raises(ReviewError, match='population'):
        edition(root)
