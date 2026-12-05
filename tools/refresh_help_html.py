"""Refresh the standalone HTML from the public command registry and help renderer."""
from html import escape
from io import StringIO
import json
import os
from pathlib import Path
import re
import stat
import sys
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "src"))

from specroad.cli.application import execute
from specroad.cli.commands import builtin_registry
from specroad.cli.help_display import help_lines
from specroad.cli.help_topics import canonical_path, topics
from specroad.cli.presentation import PrettyRenderer
from specroad.cli.results import serialize_result


def make_catalog():
    registry = builtin_registry()
    entries = topics(registry.commands)
    routes = []
    pages = {}
    frame = {}
    fallback = ""
    for path in [(), *sorted(entries)]:
        canonical = canonical_path(entries, path)
        key = " ".join(canonical)
        routes.append([" ".join(path), key])
        if key in pages:
            continue
        outcome = execute((*canonical, "--help", "--format", "json"), registry=registry).result
        if outcome.exit_code != 0 or outcome.command != "help":
            raise ValueError(f"Help failed for {canonical!r}")
        machine = json.loads(serialize_result(outcome))
        if machine["project"] is not None or machine["result"]["topic"]["path"] != list(canonical):
            raise ValueError(f"Unexpected help context for {canonical!r}")
        if not path:
            out, err = StringIO(), StringIO()
            renderer = PrettyRenderer(out, err, no_color=True)
            renderer.phase("Run command")
            renderer.finish(outcome)
            lines = out.getvalue().splitlines()
            frame = {"phase": err.getvalue().rstrip("\n"), "title": lines[0], "completed": lines[-1]}
            fallback = (err.getvalue() + out.getvalue()).rstrip("\n")
        rows = []
        for row in help_lines(machine["result"]):
            line = [row.role, row.text]
            if row.prefix or row.continuation is not None:
                line.append(row.prefix)
            if row.continuation is not None:
                line.append(row.continuation)
            rows.append(line)
        pages[key] = {"machine": machine, "lines": rows}
    return {"routes": routes, "pages": pages, "frame": frame}, fallback


def embed(page, catalog, fallback):
    data = json.dumps(catalog, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    data = data.replace("<", "\\u003c")
    pattern = r'(<script type="application/json" id="help-catalog">).*?(</script>)'
    page, count = re.subn(pattern, lambda match: match[1] + data + match[2], page, flags=re.DOTALL)
    if count != 1:
        raise ValueError("Expected one embedded help catalog")
    pattern = r'(<pre id="fallback" lang="en">).*?(</pre></noscript>)'
    page, count = re.subn(pattern, lambda match: match[1] + escape(fallback, quote=False) + match[2], page, flags=re.DOTALL)
    if count != 1:
        raise ValueError("Expected one static root help")
    return page


if __name__ == "__main__":
    path = ROOT / "docs" / "help" / "SpecRoad-Hilfe.html"
    catalog, fallback = make_catalog()
    content = embed(path.read_text(encoding="utf-8"), catalog, fallback)
    # A phone or browser may read the single file while it is being refreshed.
    temp = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=".hilfe-", delete=False) as out:
            temp = Path(out.name)
            os.fchmod(out.fileno(), stat.S_IMODE(path.stat().st_mode))
            out.write(content.encode("utf-8"))
            out.flush()
            os.fsync(out.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)
    print(f"{len(catalog['routes'])} paths, {len(catalog['pages'])} distinct help pages")
