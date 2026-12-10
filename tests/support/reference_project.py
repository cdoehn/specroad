"""Small deterministic document graphs; increase counts only for the manual benchmark."""
from .domain import domain_value, relation
from .inspection import inspection_project
from .languages import small_restore_registry
from .records import block_value, record_value


def edge(kind, target, number, **fields):
    return {**relation(kind, target), 'relation_id': f'REL-{number:026d}', **fields}


def records(references=2, requirements=1):
    if references < 0 or requirements < 1:
        raise ValueError('Expected nonnegative references and positive requirements')
    targets = [domain_value('requirement', id=f'SR-REQ-{n:026d}') for n in range(requirements)]
    section = record_value('section')
    document = record_value('document', relations=[edge('contains', section['id'], 0, position=0)])
    blocks = []
    for n in range(references):
        block = block_value('artifact_ref')
        block['id'] = f'SR-BLOCK-{n:026d}'
        block['relations'] = [edge('references', targets[n % requirements]['id'], 2*n + 1)]
        section['relations'].append(edge('contains', block['id'], 2*n + 2, position=n))
        blocks.append(block)
    return [document, section, *blocks, *targets]


def write(root, values):
    return inspection_project(root, artifacts=values, language_registry=small_restore_registry())


def example(root, case):
    """Write valid native inputs first; change only the case's stored facts."""
    from specroad.model.canonical import canonical_json_bytes
    from specroad.model.paths import artifact_path
    values = records({'zero': 0, 'one': 1}.get(case, 2))
    write(root, values)
    changed = []
    if case in ('missing', 'multiple'):
        values[2]['relations'][0]['target'] = 'SR-REQ-' + '9' * 26
        changed.append(values[2])
    if case == 'duplicate':
        values[1]['relations'][1]['relation_id'] = values[0]['relations'][0]['relation_id']
        changed.append(values[1])
    if case == 'cycle':
        child = record_value('section', id='SR-SEC-' + '1' * 26)
        child['relations'] = [edge('contains', values[1]['id'], 801, position=0)]
        values[1]['relations'].append(edge('contains', child['id'], 800, position=2))
        changed.extend((values[1], child))
    if case in ('paragraph', 'multiple'):
        values[3].update(block_kind='prose', payload={'markdown': '# Forbidden heading'}, relations=[])
        changed.append(values[3])
    for value in changed:
        path = artifact_path(value['artifact_type'], value['id'], 'SR')
        (root / path).write_bytes(canonical_json_bytes(value))


if __name__ == '__main__':
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--references', type=int, required=True)
    parser.add_argument('--requirements', type=int, required=True)
    options = parser.parse_args()
    if options.destination.exists():
        parser.error('Choose a new project directory')
    write(options.destination, records(options.references, options.requirements))
