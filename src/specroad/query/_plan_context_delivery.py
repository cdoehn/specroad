"""Complete private result publication using the existing guarded spool owner."""
import os
from pathlib import Path
import secrets
from ..cli.results import ResultReference
from ..diagnostics.spooling import DiagnosticSpool
from ..security import SafetyViolation


def publish_context(raw,boundary,*,schema='plan-context-v1',protected=()):
    # No tempfile probe-write in a caller-selected project directory.
    parent=Path(os.environ.get('TMPDIR') or '/tmp')
    target=parent/('specroad-plan-context-'+secrets.token_hex(16))
    if not target.is_absolute():raise SafetyViolation('Absolute temporary root required')
    # Reject even a different project surrounding the requested scratch area.
    for path in (parent,*parent.parents):
        if os.path.lexists(path/'specroad.json'):
            raise SafetyViolation('Planning context scratch overlaps a project')
    spool=DiagnosticSpool(target,(boundary, *protected))
    try:
        saved=spool._write((raw,),name='context.json')
        with spool._verified_stream(saved):pass
        reference=ResultReference(str(target/saved.name),'application/json',saved.size,
                                  saved.sha256,schema)
        reference.verify()
        return reference
    finally:
        spool.close()
