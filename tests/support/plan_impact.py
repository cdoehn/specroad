"""R-80 native two-plan fixture with independently selected graph edges."""
from copy import deepcopy
from support.plan_coverage import requirement, binding, pair, claim, project
from support.plan_graph import aid, edge, put_value
from support.domain import domain_value
from support.native_plan_authoring import values, files


def scenario():
    req = requirement(70)
    tasks = [domain_value('task',id=aid('TASK',n)) for n in (700,701)]
    req['relations'] = [edge(710+n,'implemented_by',t['id']) for n,t in enumerate(tasks)]
    p,a=pair(71,[req],[binding(req,71)],implemented=True)
    q,b=pair(72,[req],[],implemented=False)
    b['relations'] = [edge(720+n,'works_on',t['id']) for n,t in enumerate(tasks)]
    p['coverage_claims'] = [claim(req,71,[(p,a)])]
    return [req,*tasks,p,a,q,b]


def native(root, *, stale=True):
    data=scenario();req,t,u,p,a,q,b=data
    original=deepcopy(req)
    if stale:req['title']='Manually revised requirement without a revision increment'
    project(root,[(p,a),(q,b)],[req,t,u])
    return root, data, original
