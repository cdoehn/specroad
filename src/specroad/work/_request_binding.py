"""Registered request and declared source/build binding; no handler invocation."""

from ..cli.contracts import CommandClass, CommandUsageError, PreflightProfile, EffectScope
from ..cli.registry import CommandRegistry
from ..cli.requests import CommandRequest
from ._data_contract import WorkManifestError, _require, _text, _copy, _object, _hash


def _command(registry, request, *, normative=False, transport=False, planning=False):
    _require(type(registry) is CommandRegistry and type(request) is CommandRequest)
    # Read-only requests accept no guessed option projection. Transport
    # uses its own closed parser and explicit option projection.
    _require(all(type(v) is bool for v in (normative, transport, planning))
             and sum((normative, transport, planning)) <= 1
             and (normative or transport or not request.options or request.command_id in
                 ('plan.context','plan.progress','plan.coverage','plan.impact')))
    _text(request.command_id)
    plan_read = request.command_id in ('plan.context','plan.progress','plan.coverage','plan.impact')
    if plan_read:
        allowed = {'plan.context': {'--input', '--offset', '--limit'},
                   'plan.coverage': {'--configuration'},
                   'plan.progress': {'--summary'}}.get(request.command_id, set())
        _require(set(request.options) <= allowed)
    def options(value):
        return {k: list(v) if transport and k == '--profile' and type(v) is tuple else v
                for k, v in value.items()}
    _copy({'arguments': dict(request.arguments), 'options': options(request.options)})
    try:
        invocation = registry.bind_request(request)
    except CommandUsageError as error:
        raise WorkManifestError('Invalid registered work request') from error
    expected = (CommandClass.TRANSPORT_OPERATIONAL if transport else CommandClass.NORMATIVE_WRITE if normative else CommandClass.PLAN_OUTPUT if planning else CommandClass.READ_ONLY)
    _require(invocation.command.command_class is expected)
    if planning:
        _require(request.command_id in ('migrate.plan', 'merge.plan') and not request.options
                 and not request.arguments and invocation.command.words == tuple(request.command_id.split('.'))
                 and invocation.command.effect_scope is EffectScope.EXTERNAL_OUTPUT
                 and invocation.command.preflight_profile is PreflightProfile.INPUT_READ)
    if transport:
        from ..cli._transport import outbound_options
        _require(request.command_id == 'bundle.create' and outbound_options(invocation.options)
                 and invocation.command.effect_scope is EffectScope.TRANSPORT_OUTPUT)
    return {'command_id': request.command_id, 'command_class': expected.value,
            'normalized_arguments': {'arguments': dict(invocation.arguments),
                                    'options': options(invocation.options) if normative or transport or plan_read else {}}}


def _tool(value):
    _object(value, ('version', 'build_sha256', 'hash_algorithm'))
    _text(value['version']); _hash(value['build_sha256'])
    _text(value['hash_algorithm'])
    _require(value['hash_algorithm'] == 'specroad-dev-payload-v1')


def _sources(value):
    _object(value, ('project_id', 'scope', 'model_root_sha256'))
    if value['project_id'] is not None:
        _text(value['project_id'])
    _require(type(value['scope']) is list)
    for scope in value['scope']:
        _text(scope)
    _require(len(value['scope']) == len(set(value['scope'])))
    if value['model_root_sha256'] is not None:
        _hash(value['model_root_sha256'])
