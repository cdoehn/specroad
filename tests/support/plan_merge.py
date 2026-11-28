"""Independently authored small native three-way Plan source projects."""
from copy import deepcopy
import json
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.merge import build_merge_conflicts, prepare_merge_metadata
from specroad.storage.plan_markdown import parse_plan
from support.plan_models import PLAN, ENTRY, plan, entry
from support.plan_sources import block, token
from support.merge_target import small_seed
from support.merge_relations import history_for
from support.merge_resolution import PLAN_ID
from test_merge_inventory import bind_files

PATH = 'spec/implementation-plans/'+PLAN+'.md'


def initial():
    p, e = plan(), entry()
    p.update(title='Implementation', display_id='P', description='Keep plan prose.\n\n')
    e.update(title='First task', display_id='A', description='Keep entry prose.\n')
    return {PLAN:p, ENTRY:e}


def child(number, parent=PLAN, owner=PLAN):
    value = entry()
    value.update(id='SR-PENTRY-'+token(number), parent_id=parent, plan_id=owner,
                 parent_relation_id='REL-'+token(1000+number), display_id='E'+str(number),
                 title='Task '+str(number), description='Original '+str(number)+'\n')
    return value


def carriers(values):
    result = {}
    for root in sorted(i for i,v in values.items() if v['artifact_type']=='implementation_plan'):
        pending, chunks = [(root,1)], [b'<!-- preserved preamble -->\n']
        while pending:
            identity, depth = pending.pop();value=values[identity]
            head = '#'*depth+' '+('' if depth==1 else ('[x] ' if value['implemented'] else '[ ] '))
            head += '['+value['display_id']+'] '+value['title']
            chunks.append(block(head,value,value['description']))
            pending.extend((i,depth+1) for i in reversed(value['children']))
        result['spec/implementation-plans/'+root+'.md'] = b''.join(chunks)
    return result


def bind(root, versions, *, mutate_files=None):
    original = small_seed(root/'seed')
    config=json.loads(original['specroad.json']);config['schema_version']='0.3.0'
    original['specroad.json']=jcs(config)
    variants=[]
    for role, values in zip(('base','ours','theirs'),versions):
        files={**original,**carriers(values)}
        if mutate_files is not None:mutate_files(role,files)
        variants.append(files)
    sources=bind_files(root,variants)
    history=history_for(sources)
    catalogue=build_merge_conflicts(sources,plan_id=PLAN_ID,history=history)
    return sources,history,catalogue


def metadata(bound, plan=None):
    sources,history,catalogue=bound;plan=catalogue if plan is None else plan
    return prepare_merge_metadata(plan.canonical_bytes,sources,history=history,expected_plan_sha256=plan.sha256)


def projections(candidate):
    return {p.data['id']:p.data for path,raw in candidate.files.items()
            if path.endswith('.md') for p in parse_plan(raw,path=path).projections}


def versions():
    value=initial()
    return deepcopy(value),deepcopy(value),deepcopy(value)
