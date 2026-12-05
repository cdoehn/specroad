"""Terminal policy and line layout, replaceable without touching domain results."""

from dataclasses import dataclass
import os
import textwrap
import unicodedata


def _is_tty(stream):
    try:
        return bool(getattr(stream, "isatty", lambda: False)())
    except (OSError, ValueError):
        return False


def _supports_symbols(stream):
    encoding = getattr(stream, "encoding", None) or "utf-8"
    try:
        "✓↻│─◌×├└".encode(encoding)
    except (UnicodeError, LookupError):
        return False
    return True


@dataclass(frozen=True)
class DisplayPolicy:
    color: bool
    width: int
    unicode: bool
    quiet: bool

    @classmethod
    def from_streams(cls, out, err, *, no_color=False, quiet=False):
        color = _is_tty(out) and not no_color and "NO_COLOR" not in os.environ
        try:
            columns = os.get_terminal_size(out.fileno()).columns if _is_tty(out) else 76
        except (AttributeError, OSError, ValueError):
            columns = 76
        return cls(color, max(32, min(100, columns)),
                   _supports_symbols(out) and _supports_symbols(err), bool(quiet))


def _safe(value):
    # Project data cannot inject terminal-control or bidi-control sequences.
    return "".join(char if char in "\n\t" or unicodedata.category(char) not in ("Cc", "Cf")
                   else "?" for char in str(value))


_COLORS = {
    "title": "1;36", "success": "1;32", "warning": "1;33", "error": "1;31",
    "muted": "2", "phase": "36",
    "help_heading": "1;38;2;255;204;136", "help_command": "1;38;2;244;183;206",
    "help_option": "1;38;2;195;203;255", "help_literal": "38;2;165;229;224",
    "help_rule": "38;2;168;132;155", "help_note": "38;2;208;177;194",
}


class TerminalWriter:
    def __init__(self, policy: DisplayPolicy):
        self.policy = policy

    def _paint(self, text, style):
        return "\033[" + _COLORS[style] + "m" + text + "\033[0m" if self.policy.color and style and text else text

    def styled_line(self, stream, parts):
        stream.write("".join(self._paint(_safe(text), style) for text, style in parts) + "\n")
        stream.flush()

    def literal(self, stream, text):
        """Keep a shell example on one physical line for copy/paste."""
        stream.write(_safe(text) + "\n")
        stream.flush()

    def line(self, stream, text="", *, style=None, prefix=""):
        width = max(12, self.policy.width - len(prefix))
        lines = _safe(text).splitlines() or [""]
        for line in lines:
            for wrapped in textwrap.wrap(line, width=width, replace_whitespace=False, drop_whitespace=False) or [""]:
                value = prefix + wrapped
                stream.write((self._paint(value, style) if style else value) + "\n")
        stream.flush()
