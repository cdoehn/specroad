"""Iterative canonical-value traversal; no hashing, I/O or presentation."""

from io import BytesIO

from .errors import ModelError
from ._jcs_scalars import _number, _string, _key

# One escaped control character takes up to six bytes. Leave room for quotes
# and separators within 64 KiB, even for one large key or string value.
_STRING_STEP = 8192


def _child(pointer, name):
    return pointer + "/" + str(name).replace("~", "~0").replace("/", "~1")


def _children(item, pointer):
    """Produce one container's tokens lazily, preserving array order."""
    if type(item) is list:
        for index, element in enumerate(item):
            if index:
                yield ("bytes", b",", None)
            yield ("value", element, _child(pointer, index))
    else:
        keys = sorted(item, key=lambda key: _key(key, pointer))
        for index, key in enumerate(keys):
            if index:
                yield ("bytes", b",", None)
            if len(key) <= _STRING_STEP:
                yield ("bytes", _string(key, pointer) + b":", None)
            else:
                yield ("value", key, pointer)
                yield ("bytes", b":", None)
            yield ("value", item[key], _child(pointer, key))


def _chunks(value):
    """Internal traversal; no external writer sees an incomplete document.

Frames advance one child at a time, avoiding Python recursion and a separate
work item for every descendant. Cycle detection follows the active ancestry,
not a global seen set, so independent shared subobjects remain valid JSON.
The caller owns the input and must not concurrently mutate it.
    """
    work = [("value", value, "")]
    active = set()
    while work:
        action, item, pointer = work.pop()
        if action == "bytes":
            yield item
            continue
        if action == "children":
            iterator, identity, closing = item
            try:
                child = next(iterator)
            except StopIteration:
                active.remove(identity)
                yield closing
            else:
                work.append((action, item, pointer))
                work.append(child)
            continue
        kind = type(item)
        if item is None:
            yield b"null"
        elif kind is bool:
            yield b"true" if item else b"false"
        elif kind in (int, float):
            yield _number(item, pointer).encode("ascii")
        elif kind is str and len(item) <= _STRING_STEP:
            yield _string(item, pointer)
        elif kind is str:
            # JCS escapes scalars independently. Split on code points before
            # escaping and keep just one pair of quotes for the whole string.
            yield b'"'
            for start in range(0, len(item), _STRING_STEP):
                yield _string(item[start:start + _STRING_STEP], pointer)[1:-1]
            yield b'"'
        elif kind in (list, dict):
            identity = id(item)
            if identity in active:
                raise ModelError("cyclic_json", pointer=pointer)
            active.add(identity)
            yield b"[" if kind is list else b"{"
            closing = b"]" if kind is list else b"}"
            work.append(("children", (_children(item, pointer), identity, closing), pointer))
        else:
            raise ModelError("unsupported_json_type", pointer=pointer)


def canonical_json_bytes(value):
    """Return complete JCS UTF-8 or fail without changing any external state.

Only exact built-in JSON types are accepted. For external JSON object bytes,
use canonical_object_bytes to preserve and check original numeric tokens.
This in-memory API does not authorize or perform a file write.
    """
    # join(generator) retains every small token until the last one arrives.
    # A private buffer discards consumed tokens. On error nothing escapes.
    with BytesIO() as output:
        output.writelines(_chunks(value))
        return output.getvalue()


