"""Confirm every character and one final newline, including short writes."""

from io import StringIO

_BLOCK = 65536


def _blocks(parts):
    """Batch short tokens and split large ones without collecting an entire result."""
    with StringIO() as pending:
        for part in parts:
            pos = 0
            while pos < len(part):
                pos += pending.write(part[pos:pos + _BLOCK - pending.tell()])
                if pending.tell() == _BLOCK:
                    yield pending.getvalue()
                    pending.seek(0)
                    pending.truncate()
        yield pending.getvalue() + "\n"


def write_machine_document(stream, document):
    """Honor text-stream short writes; never accept a stalled or false count.

    A failed destination may already contain a prefix. The caller reports an
    I/O failure and must not append a different result or claim full delivery.
    """
    for value in _blocks((document,) if isinstance(document, str) else document):
        offset = 0
        while offset < len(value):
            chunk = value[offset:]
            count = stream.write(chunk)
            if type(count) is not int or count <= 0 or count > len(chunk):
                raise OSError('Machine result delivery did not confirm progress')
            offset += count
    stream.flush()
