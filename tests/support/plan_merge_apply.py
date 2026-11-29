"""Real merge validation, original backups and the common publication writer."""
from pathlib import Path
from specroad.merge import prepare_merge_target, plan_merge_publication, create_merge_backup
from specroad.changes import PublicationAuthority
from support.plan_merge import metadata
from support.merge_resolution import ACTOR, WHEN


def target(bound, chosen=None):
    sources,history,catalogue=bound;plan=catalogue if chosen is None else chosen
    candidate=metadata(bound,plan)
    checked=prepare_merge_target(candidate.canonical_bytes,plan.canonical_bytes,sources,history=history,
        expected_metadata_sha256=candidate.sha256,expected_plan_sha256=plan.sha256)
    return candidate,checked


def publication(folder,bound,chosen=None):
    sources,history,catalogue=bound;plan=catalogue if chosen is None else chosen
    candidate,checked=target(bound,plan)
    assert checked.target_validated,checked.data
    root=Path(sources.ours.source_root)
    published=plan_merge_publication(root,checked.canonical_bytes,candidate.canonical_bytes,
        plan.canonical_bytes,sources,history=history,expected_target_sha256=checked.sha256,
        expected_metadata_sha256=candidate.sha256,expected_plan_sha256=plan.sha256,
        change_plan_id='synthetic-plan-merge-publication',actor=ACTOR,planned_at=WHEN,
        request_id='synthetic-plan-merge-request')
    external=folder/'backups';external.mkdir()
    backup=create_merge_backup(root,published.source_bytes,expected_plan_sha256=published.sha256,
        output='before.zip',output_root=external)
    arguments={'expected_plan_sha256':published.sha256,'sources':sources,
        'transaction_id':'synthetic-plan-merge-transaction',
        'backup_descriptor':{'path':backup['file']['path'],'output_root':str(external),
            'size':backup['file']['size'],'sha256':backup['file']['sha256'],
            'source_files_sha256':backup['source_files_sha256']},
        'authority':PublicationAuthority('synthetic-plan-merge-host','1',lambda request:True)}
    return root,published,arguments,candidate,checked
