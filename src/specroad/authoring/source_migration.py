"""Explicit conversion checks for the original whole-file provenance convention."""
import re

from .source_sections import SECTION, require


def migration_status(owner, mapping, digest, observed, slot, proof_changed):
    """Match one exact legacy proof and leave its bytes untouched for old readers."""
    require(owner is not None, '/source_map/migration')
    source_id, path = mapping['source_id'], mapping['path']
    proofs = []
    for proof in owner.get('provenance', []):
        if SECTION in proof.get('extensions', {}):
            continue
        locator = proof.get('locator', '')
        if proof.get('source_id') == source_id or locator.partition('#')[0] == path:
            proofs.append(proof)
    if len(proofs) != 1:
        return 'legacy_proof_missing_or_ambiguous'
    old, = proofs
    if old.get('source_id', source_id) != source_id or old.get('content_sha256') != digest:
        return 'legacy_original_changed'
    locator = old.get('locator', path)
    if locator != path:
        span = re.fullmatch(re.escape(path) + r'#L([1-9][0-9]*)-L([1-9][0-9]*)', locator)
        if not span or span.groups() != (str(observed['start_line']), str(observed['end_line'])):
            return 'legacy_location_changed'
    if slot and proof_changed:
        return 'migration_would_rebind'
    observed['migration'] = 'already_bound' if slot else 'attach'
    return None
