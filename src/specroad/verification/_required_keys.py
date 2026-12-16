"""Shared check and slot identities, independent of evidence selection."""

KEY_FIELDS = ('subject_artifact_id', 'contract_id', 'test_id', 'check_id')


def _key(row):
    """The native comparison and ordering key, including a nullable test."""
    return tuple((row[field] or '').encode('utf-8') for field in KEY_FIELDS)


def required_subjects(key):
    """A directly linked test can be both the contract and the slot test."""
    return {key[field] for field in KEY_FIELDS[:3]} - {None}


def same_slot(left, right):
    return left['check_id'] == right['check_id'] and left['test_id'] == right['test_id']


def checks_by_subject(checks):
    """Retain the full native order, including different slots of one contract."""
    grouped = {}
    for check in checks:
        grouped.setdefault(check['subject_artifact_id'], []).append(check)
    return grouped
