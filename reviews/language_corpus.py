"""Text and scope identities for the T.10 language corpus."""
from hashlib import sha256
import re

from .contracts import digest

LABELS = ('de', 'en', 'hi', 'id', 'pt', 'es', 'ru', 'ja', 'zh')


def linguistic_id(value):
    return re.fullmatch(r'(?:de|en|hi|id|pt|es|ru|ja|zh)-[LS][0-9]{2,}', value) is not None


def text_hash(value):
    return sha256(value.encode('utf-8')).hexdigest()


def corpus_scope(module):
    texts = [
        dict(id=item['id'], language=item['section'], partition=item['metadata'].get('partition'),
             text_sha256=text_hash(item['text']))
        for item in module['items'] if item['section'] != 'provenance'
    ]
    return digest(sorted(texts, key=lambda row: row['id']))
