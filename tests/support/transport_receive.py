"""Explicit synthetic host authority; production authority is never inferred."""
from hashlib import sha256
from pathlib import Path
import json
from zipfile import BadZipFile, ZipFile

from support.transport_outbound import child
from support.transport_return import origin, sandbox, offline_export


def returned(root, distribution, *, subproject=False):
    host=root/'host';host.mkdir()
    handoff=origin(host,distribution,subproject=subproject)
    remote=root/'remote';remote.mkdir()
    value,proposal=sandbox(remote,distribution,handoff)
    result=offline_export(remote,distribution[1],value)
    assert result['code']==0,result
    return handoff,Path(result['outcome']['result']['file']['path']),proposal


def receive(handoff, package, distribution, *, name='receive', before='', after='', allow=True, transport_allow=True, prior_result=None, python=None):
    root=handoff['repository'].parent
    # Exercise the native bounded default. This is a semantic roundtrip,
    # not a 120-second performance or timeout acceptance test.
    options=dict(expected_sha256=sha256(package.read_bytes()).hexdigest(),
        reference=str(handoff['source']),reference_sha256=sha256(handoff['source'].read_bytes()).hexdigest(),
        repository=str(handoff['repository']),workspace=str(root/name),patchharbor_pyz=str(handoff['runtime']),
        patchharbor_pyz_sha256=sha256(handoff['runtime'].read_bytes()).hexdigest())
    if prior_result is not None:
        options.update(prior_result=str(prior_result),prior_result_sha256=sha256(Path(prior_result).read_bytes()).hexdigest())
    script='''
from pathlib import Path
import json
from specroad.changes import PublicationAuthority
from specroad.transport.return_receive import ReturnReceiver
from specroad.transport.snapshots import TransportFailure
from specroad.model.errors import ModelError
from specroad.security import SafetyViolation
options='''+repr(options)+'''
package=Path('''+repr(str(package))+''')
authority=PublicationAuthority('synthetic-local-receive-test','1',lambda request: '''+repr(allow)+''')
'''+before+'''
try:
    receiver=ReturnReceiver(package,authority=authority,authorize_transport=lambda request: '''+repr(transport_allow)+''',**options)
    result=receiver.receive()
except (TransportFailure,ModelError,SafetyViolation,OSError) as error:
    result={'status':'refused','reason':getattr(error,'reason',type(error).__name__),
            'exit_code':getattr(error,'exit_code',7)}
'''+after+'''
print(json.dumps(result))
'''
    return child(root,script,source=distribution,python=python)


def diagnostic(result):
    """Keep the native failure evidence in the assertion before tmp retention."""
    details = {key: result.get(key) for key in
               ('status', 'reason', 'patchharbor', 'receiver_failure')}
    native = result.get('patchharbor') or {}
    path = native.get('result_path')
    if path is not None:
        try:
            with ZipFile(path) as archive:
                with archive.open('logs/run.json') as stream:
                    raw = stream.read(65537)
                if len(raw) > 65536:
                    raise ValueError('native run record exceeds diagnostic limit')
                run = json.loads(raw)
                details['native_run'] = {key: run.get(key) for key in
                    ('primary_result', 'duration_seconds', 'process_exit_code',
                     'result_bundle', 'warnings')}
                if 'logs/execution.log' in archive.namelist():
                    with archive.open('logs/execution.log') as stream:
                        raw = stream.read(65537)
                    details['native_execution'] = raw[:65536].decode('utf-8', errors='replace')
                    details['native_execution_truncated'] = len(raw) > 65536
        except (OSError, ValueError, KeyError, BadZipFile, RuntimeError) as error:
            details['diagnostic_error'] = type(error).__name__ + ': ' + str(error)
    return json.dumps(details, ensure_ascii=False, sort_keys=True)
