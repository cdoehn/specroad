"""Owned original bytes and saved lexical records; never live project reads."""
from hashlib import sha256
from ..qualification.errors import require
from ..migration.plan_values import unb64
from ._plan_inputs import BLOCK

def _files(control, evidence, *, only=None):
    result = {}
    for index, row in enumerate(control['files']):
        if only is not None and index != only and row['path'] != 'specroad.json':
            continue
        pieces = []
        for offset in range(0, max(1,row['size']), BLOCK):
            key = f'capture:{index}:{offset}'
            require(key in evidence, 'plan_work_snapshot_incomplete')
            raw=unb64(evidence[key]['bytes_base64'])
            require(len(raw)==min(BLOCK,row['size']-offset)
                and sha256(raw).hexdigest()==evidence[key]['sha256'],'plan_work_block_invalid')
            pieces.append(raw)
        result[row['path']] = b''.join(pieces)
    return result


def _scan_state(tasks, done, evidence, index):
    states = [evidence[t['key']] for t in tasks[:len(done)]
              if t['phase'] == 'scan' and t['range']['file'] == index]
    return states[-1] if states else None
