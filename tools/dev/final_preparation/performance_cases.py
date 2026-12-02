"""Bound operators and private native write invocation construction."""
from pathlib import Path
import shutil
from .files import encoded, inventory, require, write
from .fixtures import PRESETS, identity

from .invocation import profile_binding, resource_arguments

MIB = 1024**2


WRITE_DRIVER = '''import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from specroad.changes import PublicationAuthority
from specroad.cli.invocation_context import InvocationContextBuilder
from specroad.cli import main
root=Path(sys.argv[2]).resolve(strict=True)
assert root.name == 'project' and root.parent.name == 'scratch'
assert Path.cwd() == root.parent
builder=InvocationContextBuilder(publication_authority=PublicationAuthority(
    'owned-synthetic-benchmark','1',lambda request: True))
raise SystemExit(main(sys.argv[3:],context_builder=builder))
'''


def cases_for(preset):
    require(preset in PRESETS, 'unknown_benchmark_fixture')
    target = identity('REQ', 1)
    operators = [ ('validate', ['validate']), ('show', ['show',target]),
        ('query', ['query','--type','requirement','--limit',str(PRESETS[preset]['artifacts'])]),
        ('trace', ['trace',target,'--direction','both','--depth','3']),
        ('impact', ['impact',target]) ]
    if PRESETS[preset].get('plans'):
        operators += [('plan-'+name, ['plan',name,identity('IPLAN',1)])
                      for name in ('progress','coverage','impact')]
        operators += [('plan-parse', ['show',identity('IPLAN',1)])]
        operators += [('plan-write', ['plan','update',identity('IPLAN',1),
            '--input','{fields}','--actor-type','human','--actor-id','synthetic-benchmark'])]
    result = []
    for name, operator in operators:
        for force in (False, True):
            wall = 10 if preset == 'standard-large' and name == 'validate' else (
                2 if preset == 'standard-small' and name == 'validate' or
                preset == 'standard-large' and name in ('show','query','trace','impact') else None)
            # The normative numbers apply to the existing normal commands.
            # Additional plan/Force rows retain all metrics without inventing targets.
            limits = dict(wall_ns=int(wall*1e9) if wall is not None and not force else None,
                cpu_seconds=10 if preset == 'standard-large' and name == 'validate' and not force else None,
                rss_bytes=1024*MIB if preset == 'standard-large' and name == 'validate' and not force else None)
            result.append(dict(case_id=name+('-force' if force else '-normal'),
                operator=operator+(['--force','--force-reason','Synthetic benchmark comparison'] if force else [])+['--format','json'],
                writes=name == 'plan-write', limits=limits, resource_profile=profile_binding(operator, 'standard')))
    return result


def command_for(python, workspace, distribution, case, directory):
    """Prepare private write inputs before the timed child, never warm the Core."""
    workspace, directory = Path(workspace), Path(directory)
    target = workspace/'distribution'/('module' if distribution == 'module' else 'specroad.pyz')
    project = workspace/'fixture/project'
    operator = case['operator']
    prefix = [str(python),'-I','-B',str(target)]
    cwd = directory
    if case['writes']:
        cwd = directory/'scratch'; cwd.mkdir()
        shutil.copytree(project,cwd/'project')
        require(inventory(cwd/'project') == inventory(project), 'write_copy_changed')
        project = cwd/'project'
        write(cwd,'fields.json',encoded(dict(title='Measured synthetic plan write')))
        operator = [str(cwd/'fields.json') if v == '{fields}' else v for v in operator]
        prefix = [str(python),'-I','-B','-c',WRITE_DRIVER,str(target),str(project)]
    return [*prefix,*operator,'--project',str(project),*resource_arguments(operator,'standard')],cwd
