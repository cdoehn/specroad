"""21.x: complete native Plan/JSON/Force and PH paths on real 3.10..3.14 builds."""
import json

import pytest

from support.plan_python_matrix import small_project, plan_program, native_program
from support.plan_transport import returned
from support.transport_receive import receive, diagnostic
from support.plan_bundles import snapshot
from support.python_matrix import MINORS, runtime_evidence
from support.portable import files_under
from test_acceptance_python_matrix import matrix_runtimes, matrix_distribution


@pytest.mark.parametrize('minor', MINORS)
@pytest.mark.parametrize('route', ('module','pyz'))
def test_native_plan_json_and_force_use_actual_isolated_distribution(tmp_path,matrix_distribution,matrix_runtimes,minor,route,record_property):
    row=matrix_runtimes[minor];source=matrix_distribution[route=='pyz']
    root=tmp_path/'project';requirements,plans=small_project(root)
    cwd=tmp_path/'unrelated';cwd.mkdir()
    (cwd/'specroad.py').write_text('raise AssertionError("cwd shadow import")\n')
    original=files_under(source.parent)
    result=native_program(row,minor,source,cwd,plan_program(root,cwd,requirements,plans))
    assert result['runtime']['runtime']['python_version']==row['version']
    assert result['progress']==100 and not result['git_created']
    assert result['requirements']==sorted(r['id'] for r in requirements)
    assert result['coverage']['current_full_percent']==50
    assert files_under(source.parent)==original
    record_property('plan_python_matrix',json.dumps({'runtime':runtime_evidence(row,minor,source,cwd),
        'result':result},sort_keys=True))


@pytest.mark.parametrize('minor', MINORS)
@pytest.mark.parametrize('route', ('module','pyz'))
def test_actual_plan_transport_and_separate_host_review_use_the_selected_runtime(tmp_path,matrix_distribution,matrix_runtimes,minor,route,record_property):
    from pathlib import Path
    row=matrix_runtimes[minor];source=matrix_distribution[route=='pyz']
    handoff,package,proposal,target=returned(tmp_path,matrix_distribution,route=int(route=='pyz'),
        subproject=True,relocate=True,python=row['executable'])
    root=handoff['origin'];before=snapshot(root)
    result=receive(handoff,package,source,python=row['executable'])
    assert result['status']=='proposal_received' and result['patchharbor']['success'],diagnostic(result)
    assert not result['applied'] and not result['approval_granted']
    now=snapshot(root)
    assert {p:b for p,b in now.source_files.items() if p!=proposal.original.path}==before.source_files
    # Test-only host decisions are separate from transport. Product imports stay
    # rooted in the selected built distribution before fixture helpers are added.
    body='import json\nfrom pathlib import Path\nroot=Path('+repr(str(root))+')\nproposal_path='+repr(proposal.original.path)+'\n'
    body+='sys.path.append('+repr(str(Path(__file__).parent))+')\n'
    body+=r'''
from specroad.changes import PublicationAuthority
from specroad.proposals import ProposalOriginal,ProposalContext
from specroad.proposals.review_start import review_start_project
from specroad.proposals.scope import specification_manifest
from specroad.model.errors import ModelError
from specroad.authoring._inspection_snapshot import InspectionSnapshot
from specroad.proposals._review_control import read_review_start_observations
from specroad.proposals._decision_control import read_review_observations
from support.proposal_apply import ApplyCase
def snapshot(root):return InspectionSnapshot(root,None,include_plan_sources=True).model
class PlanCase(ApplyCase):
    def capture(self,*,start=False):
        before=self.original
        current=ProposalOriginal((self.root/before.path).read_bytes(),path=before.path)
        if start:self.controls.extend(read_review_start_observations(current,0,self.contexts[-1]))
        else:
            review,controls=read_review_observations(current,self.contexts[-1])
            self.reviews.append(review);self.controls.extend(controls)
        self.originals.append(current);self.contexts.append(ProposalContext(current,snapshot(self.root)))
model=snapshot(root);original=ProposalOriginal(model.source_files[proposal_path],path=proposal_path)
case=PlanCase.__new__(PlanCase)
case.root=root;case.originals=[original];case.contexts=[ProposalContext(original,model)]
case.reviews=[];case.controls=[];case.current_decisions=True;case.requests=[]
case.authority=PublicationAuthority('synthetic-distribution-host','1',lambda request:True)
try:case.apply()
except ModelError:pass
else:raise AssertionError('Transport invented human approval')
assert snapshot(root).source_files==model.source_files
review_start_project(root,original.data['id'],expected_revision=1,
    actor={'actor_type':'human','actor_id':'synthetic-author'},planned_at='2026-11-11T01:00:00Z',
    change_plan_id='transport-start',transaction_id='transport-start',authority=case.authority)
case.capture(start=True);case.decide();case.before=snapshot(root)
applied=case.apply();assert applied['proposal_status']=='applied' and applied['completion'] is not None
final=snapshot(root)
assert specification_manifest(final).sha256==original.data['change_plan']['expected_result']['model_root_sha256']
print(json.dumps({'target':specification_manifest(final).sha256,'plans':len(final.plan_sources),
    'runtime':sys.version.split()[0]}))
'''
    # Native original-backed synthetic host decisions need no installed pytest
    # or other third-party library in the selected interpreter.
    from support.transport_outbound import child
    from support.python_matrix import runtime_prefix
    observed=child(tmp_path,runtime_prefix(row,minor)+body,source=source,python=row['executable'])
    assert observed['runtime']==row['version'] and observed['plans']==1
    assert observed['target']==proposal.data['change_plan']['expected_result']['model_root_sha256']
    final=snapshot(root)
    assert all(final.source_files[p]==raw for p,raw in target.source_files.items())
    record_property('plan_transport_python_matrix',json.dumps({'runtime':runtime_evidence(row,minor,source,tmp_path),
        'transport':result['patchharbor'],'review':observed},sort_keys=True))
