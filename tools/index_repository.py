"""Index this working tree for maintainers. Print JSON without importing product code."""
import argparse
import ast
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
if __name__ == '__main__':
    sys.path.insert(0, str(ROOT / 'tools'))
from plan_location import specification_file
from verification_support.catalog import expanded_bytes, load_catalog


def command_index(lines, help_text):
    purpose = next(node.value for node in ast.parse(help_text).body if isinstance(node, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == 'PURPOSE' for t in node.targets))
    locations = {key.value: key.lineno for key in purpose.keys}
    commands = {}
    boundaries = [(i, m[1]) for i, line in enumerate(lines, 1)
                  if (m := re.match(r'^<a id="((?:cmd-|family-|option-reference)[^"]*)"', line))]
    for (start, anchor), (end, _) in zip(boundaries, boundaries[1:] + [(len(lines) + 1, '')]):
        if anchor.startswith('cmd-'):
            heading = re.fullmatch(r'#### `specroad ([^`]+)`', lines[start]) if start < len(lines) else None
            if not heading:
                raise ValueError(f'Missing command heading for {anchor}')
            name = heading[1]
            key = name.lstrip('-').replace(' ', '.')
            if name in commands:
                raise ValueError(f'Duplicate command {name}')
            commands[name] = dict(anchor=anchor, readme=[start, end - 1], help_text_line=locations[key])
    if not commands:
        raise ValueError('Missing command anchors')
    return commands


def option_index(lines):
    options = {}
    for number, line in enumerate(lines, 1):
        for anchor in re.findall(r'<a id="(opt-[^"]+)"', line):
            if anchor in options:
                raise ValueError(f'Duplicate option {anchor}')
            options[anchor] = number
    if not options:
        raise ValueError('Missing option anchors')
    return options


def imports(raw, modules):
    """Report every directly imported product area. Never infer test coverage."""
    targets = set()
    for node in ast.walk(ast.parse(raw)):
        if isinstance(node, ast.Import):
            targets.update(item.name for item in node.names)
        if isinstance(node, ast.ImportFrom) and node.module and not node.level:
            for item in node.names:
                target = node.module + '.' + item.name
                targets.add(target if target in modules else node.module)
    return {name.split('.')[1] for name in targets & modules if name.startswith('specroad.')}


def requirement_index(lines, catalog):
    requirements = {}
    locations = {}
    for number, line in enumerate(lines, 1):
        match = re.match(r'^\| (SR-REQ-[0-9]{4}) \|', line)
        if match:
            if match[1] in locations:
                raise ValueError(f'Duplicate requirement {match[1]}')
            locations[match[1]] = number
    for case in catalog.cases:
        data = case.data
        req = data['requirement_id']
        requirements[req] = dict(spec_line=locations[req],
                                 manifest='verification/requirements/' + data['test_case_id'] + '.json',
                                 test_references=len(data['test_ids']))
    if requirements.keys() != locations.keys():
        raise ValueError('Specification and catalog differ')
    return requirements


def test_topics(read):
    modules = {p.relative_to(ROOT / 'src').with_suffix('').as_posix().replace('/', '.').removesuffix('.__init__')
               for p in (ROOT / 'src/specroad').rglob('*.py')}
    topics = defaultdict(list)
    for path in sorted((ROOT / 'tests').rglob('test_*.py')):
        name = path.relative_to(ROOT).as_posix()
        for topic in imports(read(name), modules) or {'no_direct_import'}:
            topics[topic].append(name)
    return topics, sorted(modules)


def _current_catalog(spec_digest):
    catalog = load_catalog(ROOT / 'verification')
    if not catalog.complete or catalog.specification_sha256 != spec_digest:
        raise ValueError('Incomplete catalog or stale specification binding')
    return catalog


def expanded_case(case_id):
    """Validate the entire catalog before returning the requested manifest."""
    catalog = _current_catalog(sha256(specification_file(ROOT).read_bytes()).hexdigest())
    for case in catalog.cases:
        data = case.data
        if data['test_case_id'] == case_id:
            return expanded_bytes(data)
    raise ValueError(f'Unknown test case {case_id!r}')


def index(field=None):
    # A flag lookup only needs the reference, not the catalog or the test tree.
    paths, inputs = {}, {}
    result = dict(format_version=1, paths=paths, line_numbers='one-based inclusive')

    def read(name):
        raw = (ROOT / name).read_bytes()
        inputs[name] = sha256(raw).hexdigest()
        return raw.decode('utf-8')

    if field in (None, 'commands', 'options'):
        paths['reference'] = 'README.md'
        lines = read(paths['reference']).splitlines()
        if field != 'options':
            paths['help_text'] = 'src/specroad/cli/help_content.py'
            result['commands'] = command_index(lines, read(paths['help_text']))
        if field != 'commands':
            result['options'] = option_index(lines)
    if field in (None, 'requirements'):
        spec = specification_file(ROOT).relative_to(ROOT).as_posix()
        paths['specification'] = spec
        lines = read(spec).splitlines()
        catalog = _current_catalog(inputs[spec])
        result['catalog_sha256'] = inputs['catalog_sha256'] = catalog.catalog_sha256
        result['requirements'] = requirement_index(lines, catalog)
    if field in (None, 'test_topics'):
        result['test_topics'], inputs['modules'] = test_topics(read)
    result['inputs_sha256'] = sha256(json.dumps(inputs, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    lookup = parser.add_mutually_exclusive_group()
    lookup.add_argument('--command', dest='commands', help='command name, e.g. "release readiness"')
    lookup.add_argument('--option', dest='options', help='anchor or literal flag, e.g. opt-jobs or --option=--jobs')
    lookup.add_argument('--requirement', dest='requirements', help='primary requirement, e.g. SR-REQ-0281')
    lookup.add_argument('--case', help='print just the expanded test manifest, e.g. SR-TC-0001')
    lookup.add_argument('--topic', dest='test_topics', help='direct import topic, e.g. graph')
    field, key = next(((f, k) for f, k in vars(parser.parse_args()).items() if k is not None), (None, None))
    if field == 'options' and key.startswith('--'):
        key = 'opt-' + key[2:]
    try:
        if field == 'case':
            sys.stdout.buffer.write(expanded_case(key))
            return
        result = index(field)
        if field:
            if key not in result[field]:
                parser.error(f'Unknown {field} key {key!r}')
            result[field] = {key: result[field][key]}
        print(json.dumps(result, indent=2, sort_keys=True))
    except (OSError, KeyError, ValueError, SyntaxError, IndexError, TypeError, StopIteration, RecursionError) as error:
        parser.error(f'Cannot index this working tree ({error})')


if __name__ == '__main__':
    main()
