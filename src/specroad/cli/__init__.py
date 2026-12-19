"""Shared console, module and portable-distribution entry point."""

import sys

def execute(*args, **kwargs):
    """Load execution only when requested; importing the CLI is inert."""
    from .application import execute as run
    return run(*args, **kwargs)


def PrettyRenderer(*args, **kwargs):
    """Presentation is a replaceable dependency, not part of machine execution."""
    from .presentation import PrettyRenderer as renderer
    return renderer(*args, **kwargs)


def main(argv: list[str] | None = None, *, stdout=None, stderr=None, context_builder=None) -> int:
    """Keep machine documents separate from a replaceable human presenter."""
    from contextlib import ExitStack
    with ExitStack() as lifetime:
        return _main(argv, stdout, stderr, context_builder, lifetime)


def _main(argv, stdout, stderr, context_builder, lifetime):
    from .application import _error_options
    from .results import FailureKind, OperationFailure, ResultContractError, serialize_result

    arguments = sys.argv[1:] if argv is None else argv
    if isinstance(arguments, (list, tuple)):
        arguments = tuple(arguments)
    out = sys.stdout if stdout is None else stdout
    err = sys.stderr if stderr is None else stderr
    from ._validation_progress import ValidationOutput
    progress = ValidationOutput(err)
    display_options = _error_options(arguments)
    output_format = display_options.get("--format", "pretty")
    try:
        presenter = PrettyRenderer(out, err, no_color=display_options.get("--no-color", False),
                                   quiet=display_options.get("--quiet", False)) if output_format == "pretty" else None
        # validate owns its own stderr policy, including --progress off.
        if presenter is not None and not (isinstance(arguments, tuple) and arguments[:1] == ('validate',)):
            presenter.phase("Run command")
        response = execute(arguments, context_builder=context_builder, _progress=progress, _lifetime=lifetime)
        outcome = response.result
        output_format = response.options.get("--format", "pretty")
        if output_format == "pretty" and presenter is None:
            presenter = PrettyRenderer(out, err, no_color=response.options.get("--no-color", False),
                                       quiet=response.options.get("--quiet", False))

        def prepare_delivery(result):
            code = result.exit_code
            if output_format == "json" and result.command == "release.readiness":
                from .serialization import readiness_json_parts
                return code, readiness_json_parts(result)
            if output_format in ("json", "sarif"):
                return code, serialize_result(result, output_format)
            presenter.finish(result)
            return code, None

        try:
            code, machine = prepare_delivery(outcome)
        except (OperationFailure, ResultContractError) as error:
            kind = error.kind if isinstance(error, OperationFailure) else FailureKind.INTERNAL
            from ._delivery_failure import delivery_failure
            outcome = delivery_failure(outcome, kind)
            code, machine = prepare_delivery(outcome)
        if output_format in ("json", "sarif"):
            from ._machine_delivery import write_machine_document
            write_machine_document(out, machine)
    except (OSError, UnicodeError, ValueError):
        code = 5
    except BaseException as error:
        progress.abort(error)
        raise
    try:
        progress.finish(code)
    except OSError:
        return 5
    return code
