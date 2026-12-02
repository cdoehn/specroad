"""Shared byte, pending-state and original-review verification."""
import json
from reviews.contracts import digest as review_digest
from reviews.evidence import item_binding,assess
from reviews.repository import load_repository
from .files import digest,encoded,inventory,regular,require
from .review_contract import technical_module

def original_review_state(root,reports):
    """Keep the exact evidence binding, not personal records or invented decisions."""
    return dict(result_inventory_sha256=digest(encoded(inventory(root/'reviews/results'))),
        modules={r['module_id']:{**{k:r[k] for k in ('module_sha256','total','accepted','open','review_coverage_complete')},
                    'stale_count':len(r['stale']), 'release_accepted':False} for r in reports},
        use='Historical coverage only; re-evaluate originals against the final source and criteria.')



def verify_structure(directory,value):
    require(set(value)==set('format_version kind source_sha256 artifacts_sha256 review_bindings original_review_state '
        'new_review_state human_acceptance release_accepted next_after_technical_preparation human_completion_after '
        'original_review_results files'.split()),'unexpected_review_manifest_fields')
    require(value['next_after_technical_preparation']=='20.i.W' and value['human_completion_after']=='20.m.C',
            'changed_acceptance_sequence')
    artifacts=json.loads(regular(directory/'artifacts.json'))
    excluded={'artifacts.json','reviews/modules/technical-acceptance.json','reviews/README.md'}
    require(artifacts['files']=={name:row for name,row in value['files'].items() if name not in excluded},
            'artifact_inventory_mismatch')
    require(artifacts['source_sha256']==value['source_sha256'] and artifacts['tests_executed'] is False
        and artifacts['resource_measurements_executed'] is False,'fabricated_technical_execution')
    modules,reports=load_repository(directory/'reviews')
    require(all(report['accepted']==0 and report['open']==report['total'] and not report['stale']
        and all(not row['reviews'] for row in report['items']) for report in reports),'unexpected_personal_records')
    expected={name:dict(module_sha256=review_digest(module),
        item_sha256={i['id']:item_binding(module,i) for i in module['items']}) for name,module in modules.items()}
    require(expected==value['review_bindings'],'review_binding_mismatch')
    module=modules['technical-acceptance']
    require(module==technical_module(value['artifacts_sha256']),'review_criteria_changed')
    require(value['new_review_state']==assess(module,[]),'fabricated_review_coverage')
    require(set(value['original_review_state']['modules'])==set(modules)-{'technical-acceptance'},'missing_original_module')
    for key,row in value['original_review_state']['modules'].items():
        require(row['module_sha256']==review_digest(modules[key]) and row['total']==len(modules[key]['items'])
                and type(row['accepted']) is int and 0<=row['accepted']<=row['total']
                and row['open']==row['total']-row['accepted'] and type(row['stale_count']) is int and row['stale_count']>=0
                and row['review_coverage_complete']==(row['open']==0) and row['release_accepted'] is False,
                'invalid_original_review_state')
    descriptions=json.loads(regular(directory/'cli-contracts.json'))
    require(descriptions and all(key==row['command_id'] and row['examples'] and row['request_schema']
        and set(row['stdout']['formats'])>={'pretty','json'} for key,row in descriptions.items()),'incomplete_cli_contract')
