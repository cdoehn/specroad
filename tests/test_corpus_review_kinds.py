"""One corpus text and one permission item cover both trust boundaries."""
from copy import deepcopy
import uuid

import pytest

from reviews import reviewlib as review
from reviews.language_corpus import corpus_scope, text_hash
from test_repository_reviews import module_value, record, store


def small_corpus():
    module = module_value()
    module['id'] = 'language-corpus'
    item, rights = module['items']
    for section, row, key, label in zip(module['sections'], (item, rights),
                                        ('en-L01', 'provenance-approval'), ('en', 'provenance')):
        row.update(id=key, section=label)
        section['id'] = label
    item['text'] = 'The reader must retain the original value and report the stored version when the record is reopened.'
    item['metadata'] = dict(intended_language='en', partition='long', text_sha256=text_hash(item['text']))
    rights['metadata']['corpus_sha256'] = corpus_scope(module)
    return module


def evidence(module, kind, number=1, **change):
    item = module['items'][1] if kind == 'owner_authorization' else module['items'][0]
    decision = dict(item_id=item['id'], item_sha256=review.item_binding(module, item), verdict='accept',
                    note='A finding from the synthetic review fixture.', proposed_text='')
    data = dict(format_version=2, id=str(uuid.UUID(int=number)), module_id=module['id'],
                module_sha256=review.digest(module), created_at=f'2026-12-01T10:00:{number:02d}Z',
                review_kind=kind, decisions=[decision])
    if kind == 'ai_language':
        data.update(model='Fixture model', method='original_text_without_detector')
        decision.update(reviewed_text=item['text'], observed_language=item['section'])
    else:
        data.update(issuer_role='project_owner', source_statement='Synthetic input for this fixture only',
                    license='MIT', corpus_sha256=corpus_scope(module))
    decision.update(change)
    return data


def test_typed_contributions_round_trip_with_separate_identity_and_scope(tmp_path):
    module = small_corpus()
    records = [evidence(module, 'ai_language'), evidence(module, 'owner_authorization', 2)]
    modules, (report,) = review.load_repository(store(tmp_path / 'reviews', module, records))
    assert set(modules) == {'language-corpus'} and report['accepted'] == 2 and not report['release_accepted']
    assert [r['reviews'][0]['review_kind'] for r in report['items']] == ['ai_language', 'owner_authorization']
    assert 'reviewer' not in report['items'][0]['reviews'][0]


@pytest.mark.parametrize('bad', ['rights', 'foreign-module', 'wrong-text', 'wrong-language', 'missing-reason', 'personal-flag'])
def test_model_cannot_claim_an_unreviewed_or_personal_approval(bad):
    module = small_corpus()
    model = evidence(module, 'ai_language')
    decision = model['decisions'][0]
    if bad == 'rights':
        item = module['items'][1]
        decision.update(item_id=item['id'], item_sha256=review.item_binding(module, item))
    elif bad == 'foreign-module':
        model['module_id'] = module['id'] = 'other-review'
    elif bad == 'wrong-text':
        decision['reviewed_text'] += ' changed'
    elif bad == 'wrong-language':
        decision['observed_language'] = 'de'
    elif bad == 'missing-reason':
        decision['note'] = ' '
    else:
        model['personal_review'] = True
    with pytest.raises(review.ReviewError):
        review.assess(module, [model])


def test_changed_text_invalidates_model_and_owner_even_with_old_permission_metadata():
    module = small_corpus()
    records = [evidence(module, 'ai_language'), evidence(module, 'owner_authorization', 2)]
    item = module['items'][0]
    item['text'] += ' revised'
    item['metadata']['text_sha256'] = text_hash(item['text'])
    report = review.assess(module, records)
    assert report['open'] == 2
    assert {row['item_id'] for row in report['stale']} == {'en-L01', 'provenance-approval'}


def test_one_model_cannot_fill_quorum_or_supersede_a_person():
    module = small_corpus()
    module['minimum_reviewers'] = 2
    a = evidence(module, 'ai_language')
    b = evidence(module, 'ai_language', 2)
    b['model'] = b['model'].upper()
    human = record(module, number=3)
    assert review.assess(module, [a, b])['items'][0]['approvals'] == 1
    assert review.assess(module, [a, b, human])['accepted'] == 1
    objection = deepcopy(human)
    objection['decisions'][0].update(verdict='correct', note='The value is ambiguous.')
    assert review.assess(module, [a, b, objection])['items'][0]['status'] == 'changes_requested'
    later = evidence(module, 'ai_language', 4)
    later['decisions'][0]['supersedes'] = [human['id']]
    with pytest.raises(review.ReviewError):
        review.assess(module, [objection, later])


def test_foreign_observed_language_can_explain_a_rejection():
    module = small_corpus()
    result = evidence(module, 'ai_language', observed_language='fr', verdict='reject',
                      note='The language observed by the reviewer differs from the intended label.')
    row = review.assess(module, [result])['items'][0]
    assert row['status'] == 'changes_requested'
    assert row['reviews'][0]['observed_language'] == 'fr'
