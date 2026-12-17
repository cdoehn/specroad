"""One output lifetime per invocation, through final result delivery."""


def _display(flags, stream):
    mode = flags.get('--progress', 'auto')
    if stream is None or flags.get('--quiet') or mode == 'off':
        return False
    return mode == 'always' or bool(getattr(stream, 'isatty', lambda: False)())


def _line(record):
    age = record['elapsed_ns'] // 1_000_000_000
    last = record['last_progress_ns']
    idle = '-' if last is None else str((record['elapsed_ns'] - last) // 1_000_000_000) + 's'
    fields = ['validate', record['state'], f'{age}s', f'jobs={record["active_jobs"]}', f'idle={idle}']
    for row in record['active']:
        field = row['phase']
        if row['total'] is not None:
            field += f' {row["done"]}/{row["total"]}'
        if 'percent' in row:
            field += f' {row["percent"]}%'
        if 'estimated_remaining_ns' in row:
            field += f' ~{(row["estimated_remaining_ns"] + 999_999_999) // 1_000_000_000}s left'
        fields.append(field)
    return '  '.join(fields) + '\n'


class ValidationOutput:
    def __init__(self, stream=None):
        self.stream = stream
        self.outcome = None
        self.delivery = None

    def start(self, invocation):
        flags = invocation.options
        display = _display(flags, self.stream)
        if not display and '--status-file' not in flags:
            return None

        from ..validation._progress_delivery import Delivery
        from ..validation._progress_file import CacheMiss, StatusFile
        from .results import FailureKind, OperationFailure

        def publish(record):
            running = record['state'] == 'running'
            if running and status is not None:
                status(record)
            if display:
                # The terminal document still has to be committed. Never
                # announce success to one sink before the other can fail.
                pending = status is not None and record['state'] == 'succeeded'
                line = _line(dict(record, state='finishing') if pending else record)
                try:
                    written = self.stream.write(line)
                    if type(written) is not int or written != len(line):
                        raise OSError('Incomplete progress output')
                    self.stream.flush()
                except Exception as error:
                    raise OSError('Cannot write validation progress') from error
            if not running and status is not None:
                status(record)

        try:
            status = StatusFile(invocation) if '--status-file' in flags else None
            delivery = Delivery(publish, on_failure=status.report_failure if status else None)
            listener = delivery.start()
        except FileExistsError as error:
            raise OperationFailure(FailureKind.CONFLICT, 'Status file already exists.') from error
        except CacheMiss as error:
            raise OperationFailure(FailureKind.SECURITY, 'Unsafe validation status target.') from error
        except (ValueError, RuntimeError) as error:
            raise OSError('Cannot start validation progress') from error
        self.delivery = delivery
        return listener

    def finish(self, code, *, interrupted=False):
        if self.delivery is None:
            return
        delivery, self.delivery = self.delivery, None
        state = 'interrupted' if interrupted else 'failed'
        if code == 0:
            state = 'succeeded' if self.outcome == 'success' else self.outcome
        try:
            delivery.finish(state, code)
        except Exception as error:
            raise OSError('Validation progress delivery failed') from error

    def abort(self, error):
        # Preserve the original interruption even if the stream has gone away.
        interrupted = isinstance(error, KeyboardInterrupt)
        try:
            self.finish(130 if interrupted else 4, interrupted=interrupted)
        except OSError:
            pass
