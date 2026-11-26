"""Small real Markdown/JSON projects with explicit, independent graph oracles."""
from specroad.model.canonical import canonical_json_bytes as jcs
from specroad.model.paths import artifact_path
from support.plan_models import plan, entry
from support.plan_sources import block, token
from support.native_plan_authoring import setup
from support.domain import domain_value
from support.model import put


def aid(kind, number):
    return 'SR-' + kind + '-' + token(number)


def edge(number, kind, target, **extra):
    return dict(relation_id='REL-'+token(number), id_scheme='random128-v1', type=kind,
        target=target, external_identities=[], extensions={}, **extra)


def carrier(root, number, rows, *, prerequisites=()):
    p=plan(); p.update(id=aid('IPLAN', number), display_id='P'+str(number),
        prerequisites=list(prerequisites))
    chunks=[block('# [P'+str(number)+'] Plan', p)]
    for row in rows:
        e=entry(); e.update(id=aid('PENTRY', row['n']), parent_relation_id='REL-'+token(1000+row['n']))
        e.update({k:v for k,v in row.items() if k not in ('n','level','label')})
        chunks.append(block('#'*row.get('level',2)+' ['+('x' if e['implemented'] else ' ')+'] ['+
            row.get('label','E'+str(row['n']))+'] Work', e))
    path=artifact_path('implementation_plan', p['id'], 'SR');put(root,path,b''.join(chunks))
    return path


def put_value(root,value):
    path=artifact_path(value['artifact_type'],value['id'],'SR');put(root,path,jcs(value));return path


def project(root):
    setup(root,with_plan=False)
    tasks=[domain_value('task',id=aid('TASK',n)) for n in (20,21)]
    req=domain_value('requirement',id=aid('REQ',22))
    release=domain_value('release',id=aid('REL',23))
    for v in [*tasks,req,release]: put_value(root,v)
    binding={'relation_id':'REL-'+token(103), 'requirement_id':req['id'],
        'requirement_revision':1, 'requirement_context_sha256':'a'*64}
    path=carrier(root,10,[{'n':1,'relations':[edge(100,'works_on',tasks[0]['id']),
        edge(101,'works_on',tasks[1]['id']),edge(102,'scheduled_for',release['id'])],
        'requirement_bindings':[binding]}, {'n':2,'relations':[edge(104,'works_on',tasks[0]['id'])]}])
    return path,tasks,req
