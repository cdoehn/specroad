"""Small native authoring inputs and an explicit test-only publication authority."""
from specroad.cli.application import execute
from specroad.cli.invocation_context import InvocationContextBuilder
from support.native_plan_authoring import ALLOW, setup
from support.plan_coverage import requirement
from support.records import record_value


def run_as_author(root, args, *, authority=ALLOW):
    argv = [*args, '--actor-type', 'human', '--actor-id', 'synthetic-author', '--format', 'json']
    return execute(argv, cwd=root, context_builder=InvocationContextBuilder(
        publication_authority=authority)).result


def editable_requirement(root):
    original = requirement(1)
    project = setup(root, with_plan=False, artifacts=[record_value('document'), original])
    edit = ['artifact', 'update', original['id'], '--expected-revision', '1',
            '--set', '/title="Published title"']
    return project, original, edit
