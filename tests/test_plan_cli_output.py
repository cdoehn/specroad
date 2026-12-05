"""21.t.W: complete public inventory and semantic output; no wording/layout oracles."""
from dataclasses import replace
from io import StringIO
import json
from unittest.mock import patch
import pytest
from specroad.cli import main, presentation
from specroad.cli.application import execute, execute_request
from specroad.cli.commands import builtin_registry
from specroad.cli.requests import CommandRequest
from specroad.cli.results import CommandResult, Diagnostic, FailureKind, ResultStatus, serialize_result
from specroad.cli.presentation import PrettyRenderer
from specroad.cli.serialization import envelope_document
from support.read_only import inventory

COMMANDS=tuple(c.command_id for c in builtin_registry().commands)


@pytest.mark.parametrize('command_id',COMMANDS)
def test_every_public_command_and_variant_advertises_and_binds_both_presenters(command_id):
    from specroad.cli.self_description import describe_command
    registry=builtin_registry();command=registry.resolve(command_id)
    description=describe_command(registry,command_id)
    assert {'pretty','json'} <= set(description['stdout']['formats'])
    assert description['stdout']['json_envelope_version']=='2.1.0'
    assert {'--force','--format'} <= {o['flag'] for o in description['options']}
    for concrete in (command,*registry.variants(command)):
        example=concrete.protocol.example
        for output_format in ('pretty','json'):
            request=replace(example,options={**example.options,'--format':output_format})
            invocation=registry.bind_request(request)
            assert invocation.command.command_id==command_id
            assert invocation.options['--format']==output_format


@pytest.mark.parametrize('command_id',COMMANDS)
def test_every_command_early_usage_error_has_one_shared_result_and_no_writes(tmp_path,monkeypatch,command_id):
    import specroad.cli as cli
    monkeypatch.chdir(tmp_path)
    command=builtin_registry().resolve(command_id);before=inventory(tmp_path)
    observed=[];real=cli.execute
    def capture(*args,**kwargs):
        response=real(*args,**kwargs);observed.append(response.result);return response
    monkeypatch.setattr(cli,'execute',capture)
    received=[]
    class Presenter:
        def __init__(self,*args,**kwargs):pass
        def phase(self,*args):pass
        def finish(self,result):received.append(result)
    monkeypatch.setattr(cli,'PrettyRenderer',Presenter)
    for fmt in ('pretty','json'):
        out=StringIO();err=StringIO()
        code=main([*command.words,'--undefined-output-test','--format',fmt],stdout=out,stderr=err)
        assert code==2
        if fmt=='json':assert json.loads(out.getvalue())==observed[-1].as_dict()
    assert received==observed[:1] and observed[0].as_dict()==observed[1].as_dict()
    assert inventory(tmp_path)==before


def pretty_inputs(result, *, quiet):
    """Observe the data consumed by the real human renderer before terminal styling."""
    with (
        patch.object(presentation, 'json', wraps=json) as json_blocks,
        patch.object(presentation, 'render_help', wraps=presentation.render_help) as help_view,
        patch.object(presentation, '_detail_rows', wraps=presentation._detail_rows) as detail_view,
    ):
        PrettyRenderer(StringIO(), StringIO(), quiet=quiet).finish(result)
    blocks = [call.args[0] for call in json_blocks.dumps.call_args_list]
    pages = [call.args[2] for call in help_view.call_args_list]
    # Recursive detail rows receive an indentation argument. Keep the whole input.
    summaries = [call.args[0] for call in detail_view.call_args_list if len(call.args) == 1]
    return blocks, pages, summaries


@pytest.mark.parametrize('command_id',['help','version','capabilities','schema.list','schema.show','command.describe'])
def test_actual_self_description_results_keep_all_data_for_both_presenters(tmp_path,monkeypatch,command_id):
    monkeypatch.chdir(tmp_path)
    registry=builtin_registry();request=registry.resolve(command_id).protocol.example
    results=[execute_request(replace(request,options={**request.options,'--format':fmt}),registry=registry).result
             for fmt in ('pretty','json')]
    assert all(r.exit_code==0 for r in results)
    default_summary = envelope_document(CommandResult(command_id))['summary']
    # Runtime resources may change between calls; their observations stay present.
    for result in results:
        document = result.as_dict()
        assert document['format_version'] == '2.1.0'
        assert json.loads(serialize_result(result)) == document
        blocks, pages, summaries = pretty_inputs(result, quiet=True)
        if command_id == 'help':
            assert pages == [document['result']]
        else:
            assert document['result'] in blocks
        summary = document['summary']
        assert summary not in blocks
        assert summaries == ([] if summary == default_summary else [summary])
        assert result.as_dict() == document
    if command_id!='capabilities':assert results[0].as_dict()==results[1].as_dict()


def forced_result():
    from specroad.force import ForceDecisions,ForceRequest
    ledger=ForceDecisions(ForceRequest(True,'Explicit fixture decision'))
    ledger.decide(False,gate_id='schema:fixture',diagnostic_code='CORE_MODEL',subject='plan',
        operation='change.apply',observed_binding={'valid':False},requested_binding={'requested':True},effect='write')
    return CommandResult('change.apply',status=ResultStatus.FORCED,force=ledger.summary,validation_status='invalid',
        result={'plan_impacts':[{'id':'PLAN-fixture','affected':['entry-fixture']}], 'complete':True},
        diagnostics=(Diagnostic('CORE_MODEL','error','model','Synthetic negative finding'),))


@pytest.mark.parametrize('quiet',[False,True])
def test_forced_text_result_keeps_negative_validation_and_complete_override_data(quiet):
    result = forced_result()
    original = envelope_document(result)
    assert json.loads(serialize_result(result)) == original
    blocks, _, summaries = pretty_inputs(result, quiet=quiet)
    assert original['result'] in blocks and original['diagnostics'] in blocks
    assert summaries == [original['summary']]
    assert original['summary'] not in blocks
    assert result.as_dict()==original and result.exit_code==0
    assert original['status']=='forced' and original['summary']['validation_status']=='invalid'


@pytest.mark.parametrize('partial',[False,True])
def test_project_inspection_includes_native_plan_members_without_promoting_context(tmp_path,partial):
    from support.plan_bundles import project,selection
    from specroad.bundles import prepare_partial_bundle
    from specroad.bundles.extraction import extract_bundle
    from specroad.authoring.project_inspection import inspect_project
    root=tmp_path/'origin';project(root,partial=partial,reviewed=partial)
    if partial:
        bundle=prepare_partial_bundle(root,selection());root=tmp_path/'partial'
        extract_bundle(bundle.source_bytes,root)
    before=inventory(root);result=inspect_project(root)
    data=result.as_dict()
    assert data['result']['semantic']['artifact_counts']['implementation_plan']==1,data
    assert data['result']['semantic']['artifact_counts']['plan_entry']==1,data
    assert not data['summary']['write_authorized'] and not data['summary']['approval_granted']
    assert inventory(root)==before
