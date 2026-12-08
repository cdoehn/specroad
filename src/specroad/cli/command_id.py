"""Canonical dotted command identifiers shared by requests, contracts and results."""
import re

_WORD = r"[a-z][a-z0-9_]*(?:-[a-z][a-z0-9_]*)*"
_PATTERN = re.compile(rf"{_WORD}(?:\.{_WORD})*")


def is_command_id(value):
    return isinstance(value, str) and _PATTERN.fullmatch(value) is not None
