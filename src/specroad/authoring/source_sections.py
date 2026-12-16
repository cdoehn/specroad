"""Resolve declared byte ranges once, independently of any project mutation."""
from hashlib import sha256

from ..changes.request_ids import AuthoringError

FORMAT = 'specroad-source-map-v1'
INVENTORY = 'specroad.source-inventory'
SECTION = 'specroad.section'


def require(condition, pointer='/source_map'):
    if not condition:
        raise AuthoringError('invalid_source_map', pointer=pointer)


def _text(value):
    return type(value) is str and bool(value.strip()) and not any(c in value for c in '\r\n\0')


def validate(mapping):
    """The importer names context explicitly. There is no implicit document grammar."""
    require(type(mapping) is dict and set(mapping) - {'migration'} == {
        'format_version', 'source_id', 'path', 'method', 'regions', 'entries'})
    require(mapping['format_version'] == FORMAT and _text(mapping['source_id']) and _text(mapping['path']))
    if 'migration' in mapping:
        require(mapping['migration'] == 'file-sha256-v1', '/source_map/migration')
    method = mapping['method']
    require(type(method) is dict and set(method) == {'name', 'version'} and all(map(_text, method.values())),
            '/source_map/method')
    regions, entries = mapping['regions'], mapping['entries']
    require(type(regions) is dict and regions and type(entries) is dict and entries)
    for name, region in regions.items():
        require(_text(name) and type(region) is dict and set(region) in ({'start'}, {'start', 'end'})
                and all(map(_text, region.values())), '/source_map/regions')
    targets = {}
    used = set()
    for key, entry in entries.items():
        require(_text(key) and type(entry) is dict and {'target', 'region'} <= entry.keys()
                and not entry.keys() - {'target', 'region', 'parents', 'dependencies'}
                and _text(entry['target']) and entry['target'] not in targets
                and _text(entry['region']), '/source_map/entries')
        targets[entry['target']] = key
        used.add(entry['region'])
        for field in ('parents', 'dependencies'):
            names = entry.get(field, [])
            require(type(names) is list and all(map(_text, names)) and len(names) == len(set(names))
                    and entry['region'] not in names, '/source_map/entries/' + field)
            used.update(names)
    require(used == regions.keys(), '/source_map/regions')
    return targets


def _positions(lines, regions):
    """Trie of UTF-8 prefixes. Keep at most two matches even for common prefixes."""
    trie = {}
    matches = {}
    for region in regions.values():
        for marker in region.values():
            node = trie
            for byte in marker.encode('utf-8'):
                node = node.setdefault(byte, {})
            node[None] = marker
            matches[marker] = []
    for index, line in enumerate(lines):
        node = trie
        for byte in line:
            node = node.get(byte)
            if node is None:
                break
            if None in node:
                hits = matches[node[None]]
                if len(hits) < 2:
                    hits.append(index)
    return matches


def resolve(raw, regions):
    """Hash original inclusive lines, including their actual terminators."""
    try:
        raw.decode('utf-8')
    except UnicodeDecodeError as error:
        raise AuthoringError('source_map_utf8_required', exit_code=3) from error
    lines = raw.splitlines(keepends=True)
    matches = _positions(lines, regions)
    result = {}
    for name, region in regions.items():
        start, end = matches[region['start']], matches[region.get('end', region['start'])]
        if not start or not end:
            result[name] = 'missing_anchor'
        elif len(start) != 1 or len(end) != 1:
            result[name] = 'ambiguous_anchor'
        elif end[0] < start[0]:
            result[name] = 'reversed_range'
        else:
            digest = sha256(b''.join(lines[start[0]:end[0] + 1])).hexdigest()
            result[name] = (dict(name=name, **region, sha256=digest), start[0] + 1, end[0] + 1)
    return result


def observe(mapping, regions, key):
    """Line numbers belong only to the report. Parent order is significant."""
    entry = mapping['entries'][key]
    name = entry['region']
    parents = entry.get('parents', [])
    dependencies = sorted(entry.get('dependencies', []))
    row = dict(entry=key, target=entry['target'])
    for ref in (name, *parents, *dependencies):
        if type(regions[ref]) is str:
            return dict(row, status='needs_review', reason=regions[ref], region=ref), None
    content, first, last = regions[name]
    if any(regions[p][1] > first for p in parents):
        return dict(row, status='needs_review', reason='parent_after_entry'), None
    binding = dict(format_version=FORMAT, entry=key, method=mapping['method'], region=content,
                   parents=[regions[p][0] for p in parents], dependencies=[regions[d][0] for d in dependencies])
    return dict(row, start_line=first, end_line=last), binding
