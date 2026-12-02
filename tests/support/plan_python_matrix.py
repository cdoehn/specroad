"""Small complete native Plan project; real isolated distribution consumers."""
import json

from support.domain import domain_value
from support.records import record_value
from support.plan_coverage import requirement, binding, pair, project
from support.python_matrix import runtime_prefix
from support.network_isolation import NETWORK_ISOLATION
from support.security_boundary import CORE_GUARD
from support.processes import run_python


def small_project(root):
    requirements = [requirement(n) for n in (1, 2)]
    plans = [pair(10, requirements, [binding(requirements[0], 10, full=True)]),
             pair(11, requirements, [binding(requirements[0], 11, full=True)], implemented=True)]
    project(root, plans, requirements, bundled=False,
            artifacts=[record_value('document'), domain_value('goal')], compact=True)
    return requirements, plans


def native_program(row, minor, source, cwd, body):
    program = (NETWORK_ISOLATION + runtime_prefix(row, minor) + CORE_GUARD
        + 'import json\nfrom pathlib import Path\n'
        + 'sys.path.insert(0,' + repr(str(source)) + ')\n'
        + 'import specroad\nassert str(specroad.__file__).startswith(' + repr(str(source) + '/') + ')\n'
        + body)
    process = run_python(['-I', '-S', '-B', '-c', program], cwd,
                         python=row['executable'], capture=True)
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


PLAN_PROGRAM = r'''
import base64
from hashlib import sha256
from specroad.cli.application import execute, execute_request
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.changes import PublicationAuthority, prepare_resource_plan
from specroad.authoring.native_plan import author_plan
from specroad.query.plan_readiness import read_plan_readiness
from specroad.query.plan_progress import read_plan_progress
from specroad.query.plan_coverage import read_plan_coverage
from specroad.model.paths import artifact_path
from specroad.force import ForceRequest
from specroad.runtime.identity import version_info
def files():
    return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file()}
before = files()
for command in ('progress', 'coverage', 'impact'):
    raw = execute(['plan',command,plan_id,'--project',str(root),'--format','json'],cwd=cwd).result
    structured = execute_request({'command_id':'plan.'+command,'arguments':{'target':plan_id},
        'options':{'--project':str(root),'--format':'json'}},cwd=cwd).result
    assert raw.exit_code == structured.exit_code == 0, (raw.as_dict(),structured.as_dict())
    assert raw.as_dict() == structured.as_dict()
    assert raw.as_dict()['format_version'] == '2.1.0'
assert files() == before
coverage = read_plan_coverage(root, [plan_id, other_plan])
assert coverage['selected_requirement_ids'] == sorted(requirement_ids)
assert coverage['total_requirements'] == 2 and coverage['counts']['assigned'] == 1
assert coverage['counts']['overlaps'] == 1 and coverage['current_full_percent'] == 50
assert coverage['counts']['implemented_full'] == 1 and not coverage['verification_evaluated']
assert read_plan_progress(root,plan_id)['percent'] == 0
assert read_plan_readiness(root,entry_id)['ready']
actor={'actor_type':'human','actor_id':'synthetic-matrix-author'}
allow=PublicationAuthority('synthetic-matrix-host','1',lambda request:True)
intent={'command_id':'plan.entry.check','target':entry_id}
preview=author_plan(root,intent,actor=actor,dry_run=True)
assert preview['audit']['write_state']=='not_committed' and files()==before
written=author_plan(root,intent,actor=actor,authority=allow,request_id='matrix-check')
assert written['write_state']=='committed' and written['completion'] is not None
assert read_plan_progress(root,plan_id)['percent']==100
path=artifact_path('implementation_plan',plan_id,'SR')
assert all(files()[p]==raw for p,raw in before.items() if p!=path)
assert not (root/'.git').exists()
valid=(root/path).read_bytes()
def resource_request(raw,identity):
    request=ForceRequest(True,'Explicit invalid-fixture/correction operation')
    plan=prepare_resource_plan(operations=[{'op':'resource_replace','path':path,
        'observed_byte_sha256':sha256((root/path).read_bytes()).hexdigest(),
        'target':{'bytes_base64':base64.b64encode(raw).decode('ascii')},
        'reason':'Explicit isolated matrix operation','force':request.data}],
        project_id=json.loads((root/'specroad.json').read_bytes())['project_id'],actor=actor,
        request_id=identity,planned_at='2026-12-02T00:00:00Z',change_plan_id=identity,
        force=True,reason=request.reason)
    target=cwd/(identity+'.json');target.write_bytes(plan.source_bytes)
    return {'command_id':'change.apply','arguments':{'plan_file':str(target)},
        'options':{'--project':str(root),'--actor-type':'human','--actor-id':actor['actor_id'],
            '--request-id':identity,'--format':'json'},'force_reason':request.reason}
broken=b'# Deliberately invalid native plan\n'
request=resource_request(broken,'matrix-invalid')
protected=files()
normal=execute_request({k:v for k,v in request.items() if k!='force_reason'},cwd=cwd,
    context_builder=InvocationContextBuilder(publication_authority=allow)).result
assert normal.exit_code!=0 and files()==protected,normal.as_dict()
forced=execute_request({**request,'force':True},cwd=cwd,
    context_builder=InvocationContextBuilder(publication_authority=allow)).result
assert forced.exit_code==0 and forced.as_dict()['status']=='forced',forced.as_dict()
assert forced.as_dict()['summary']['force']['used'] and forced.as_dict()['diagnostics']
assert forced.as_dict()['summary']['validation_status']!='valid'
assert (root/path).read_bytes()==broken and not forced.result['outcome']['approval_granted']
assert all(files()[p]==raw for p,raw in protected.items() if p!=path)
diagnosed=execute_request({'command_id':'plan.progress','arguments':{'target':plan_id},
    'options':{'--project':str(root),'--format':'json'}},cwd=cwd).result
assert diagnosed.exit_code!=0 and (root/path).read_bytes()==broken
correct=resource_request(valid,'matrix-correct')
fixed=execute_request({**correct,'force':True},cwd=cwd,
    context_builder=InvocationContextBuilder(publication_authority=allow)).result
assert fixed.exit_code==0 and (root/path).read_bytes()==valid,fixed.as_dict()
assert read_plan_progress(root,plan_id)['percent']==100
assert not fixed.result['outcome']['approval_granted']
print(json.dumps({'runtime':version_info(),'requirements':sorted(requirement_ids),
    'progress':100,'coverage':coverage,'normal_code':normal.exit_code,
    'forced':forced.as_dict(),'corrected':fixed.as_dict(),
    'plan_sha256':sha256(valid).hexdigest(),'git_created':(root/'.git').exists()}))
'''


def plan_program(root, cwd, requirements, plans):
    return ('root=Path('+repr(str(root))+')\ncwd=Path('+repr(str(cwd))+')\n'
        + 'plan_id='+repr(plans[0][0]['id'])+'\nother_plan='+repr(plans[1][0]['id'])+'\n'
        + 'entry_id='+repr(plans[0][1]['id'])+'\nrequirement_ids='+repr([r['id'] for r in requirements])+'\n'
        + PLAN_PROGRAM)
