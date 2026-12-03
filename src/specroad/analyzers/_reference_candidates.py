"""Ordered distinct output labels of the shipped, hash-bound model.

Upstream aliases share one label; their numeric columns stay in the model.
"""

# Public detection outcomes. The full model below supplies independent evidence
# for abstaining on text that falls outside this scope.
DETECTION_LANGUAGES = ('de', 'en', 'es', 'hi', 'id', 'ja', 'pt', 'ru', 'zh')

CANDIDATES = (
    'af', 'am', 'ar', 'as', 'az', 'be', 'bg', 'bn', 'br', 'bs',
    'ca', 'cs', 'cy', 'da', 'de', 'el', 'en', 'eo', 'es', 'et',
    'eu', 'fa', 'fi', 'fr', 'fy', 'ga', 'gd', 'gl', 'gu', 'ha',
    'he', 'hi', 'hr', 'ht', 'hu', 'hy', 'id', 'ig', 'is', 'it',
    'ja', 'jv', 'ka', 'kk', 'km', 'kn', 'ko', 'ku', 'ky', 'la',
    'lg', 'ln', 'lo', 'lt', 'lv', 'mg', 'mk', 'ml', 'mn', 'mr',
    'ms', 'my', 'ne', 'nl', 'no', 'om', 'or', 'pa', 'pl', 'ps',
    'pt', 'qu', 'ro', 'ru', 'sa', 'si', 'sk', 'sl', 'so', 'sq',
    'sr', 'sv', 'sw', 'ta', 'te', 'th', 'tl', 'tr', 'ug', 'uk',
    'ur', 'uz', 'vi', 'xh', 'yo', 'zh', 'zu', 'zxx', 'ace', 'bcl',
    'dz', 'ext', 'gcf', 'gom', 'grc', 'gug', 'hbo', 'kik', 'nso', 'pcm',
    'rw', 'se', 'sn', 'st', 'an', 'ary', 'crh', 'fo', 'fuv', 'gcr',
    'guw', 'kab', 'lb', 'lij', 'ltg', 'uzs', 'wa', 'sdh', 'arz', 'ba',
    'mt', 'nn', 'oc', 'tg', 'tk', 'tt', 'vec', 'vo', 'wuu', 'yue',
)
CANDIDATES_SHA256 = '8615079518d9a525fab1158c7a94f81ad4272ce43b2e56d55a4fb4fb1f23564b'
