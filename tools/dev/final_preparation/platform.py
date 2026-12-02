"""Observed Linux benchmark conditions; unknown fields never become a pass."""
import json
import os
from pathlib import Path
import platform
import subprocess
import time

from .files import digest, regular


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def command_json(command):
    try:
        result = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, check=False,
                                env=dict(os.environ,LC_ALL='C',TZ='UTC'))
        return json.loads(result.stdout) if result.returncode == 0 else None
    except (OSError,ValueError):
        return None


def runtime(python):
    value = command_json([str(python),'-I','-B','-c',
        'import json,platform,sys; print(json.dumps(dict(implementation=sys.implementation.name,'
        'version=platform.python_version(),build=list(platform.python_build()))))'])
    return dict(executable_sha256=digest(regular(python)), observed=value)


def capture(project, python, build, fixture):
    project = Path(project)
    cpuinfo = read('/proc/cpuinfo') or ''
    cpus = [dict(line.split(':',1) for line in block.splitlines() if ':' in line) for block in cpuinfo.split('\n\n') if block]
    cpus = [{k.strip():v.strip() for k,v in cpu.items()} for cpu in cpus]
    meminfo = dict(line.split(':',1) for line in (read('/proc/meminfo') or '').splitlines() if ':' in line)
    mount = command_json(['findmnt','--json','--target',str(project),'--output','SOURCE,FSTYPE,OPTIONS,TARGET'])
    fs = mount['filesystems'][0] if mount and len(mount.get('filesystems',[])) == 1 else None
    block = command_json(['lsblk','--json','--output','PATH,TYPE,ROTA',str(fs['source'])]) if fs and str(fs['source']).startswith('/dev/') else None
    ram = meminfo.get('MemTotal','').split()
    return dict(format_version=1, kind='specroad-benchmark-platform', system=platform.system(),machine=platform.machine(),
        cpu=[{k:cpu.get(k) for k in ('vendor_id','model name','stepping','microcode')} for cpu in cpus],
        physical_cores=len({(c['physical id'],c['core id']) for c in cpus}) if cpus and all('physical id' in c and 'core id' in c for c in cpus) else None,
        logical_cores=len(cpus),ram_bytes=int(ram[0])*1024 if len(ram) == 2 and ram[1] == 'kB' and ram[0].isdigit() else None,
        ram_clock_mhz=None, ram_clock_reason='not_available_without_platform_specific_privileged_probe',
        kernel=dict(name=platform.system(),version=platform.release()), distribution=read('/etc/os-release'),
        filesystem=fs, block_devices=block, same_filesystem=(project.stat().st_dev == (project/'.specroad').stat().st_dev),
        governors=governors(), power_supplies=power_supplies(),
        runtime=runtime(python), specroad_build=build, fixture_sha256=fixture)


def governors():
    paths = sorted(Path('/sys/devices/system/cpu').glob('cpu[0-9]*/cpufreq/scaling_governor'))
    return {str(p):read(p) for p in paths}


def power_supplies():
    directory = Path('/sys/class/power_supply')
    if not directory.is_dir(): return None
    return {p.name:dict(type=read(p/'type'), present=read(p/'present'), status=read(p/'status'))
            for p in sorted(directory.iterdir())}


def power_reasons(value):
    if value is None or any(not row.get('type') for row in value.values()):
        return ['battery_condition_unknown']
    batteries = [row for row in value.values() if row['type'] == 'Battery']
    if any(row['present'] != '0' and (row['present'] != '1' or row['status'] not in ('Charging','Full'))
           for row in batteries):
        return ['battery_power_or_unknown']
    return []


def processes():
    result = {}
    for path in Path('/proc').glob('[0-9]*/stat'):
        try:
            raw = path.read_text(); fields = raw.rsplit(')',1)[1].split()
            # /proc stat fields: ppid=4, utime=14, stime=15, starttime=22.
            result[int(path.parent.name)] = dict(parent=int(fields[1]),ticks=int(fields[11])+int(fields[12]),start=int(fields[19]))
        except (OSError,ValueError,IndexError):
            continue
    return result


def sample():
    thermal = sorted(Path('/sys/devices/system/cpu').glob('cpu[0-9]*/thermal_throttle/*throttle_count'))
    return dict(monotonic_ns=time.monotonic_ns(),swap=read('/proc/swaps'),
        governors=governors(), power_supplies=power_supplies(),
        throttle={str(p):read(p) for p in thermal}, processes=processes())


def window_reasons(before, after, observer, child=None):
    reasons = []
    if not before['governors'] or any(not v for v in before['governors'].values()) or before['governors'] != after['governors']:
        reasons.append('unknown_or_changed_governor')
    for value in (before,after):
        reasons.extend(power_reasons(value.get('power_supplies')))
        if value['swap'] is None or len(value['swap'].splitlines()) != 1:
            reasons.append('swap_active_or_unknown')
    if not before['throttle'] or before['throttle'] != after['throttle'] or any(v is None for v in before['throttle'].values()):
        reasons.append('throttling_or_unknown')
    # Exempt only this observer, its ancestors and the measured child tree.
    all_processes = dict(before['processes']); all_processes.update(after['processes'])
    allowed = {observer}; current = observer
    while current in all_processes:
        current = all_processes[current]['parent']
        if current in allowed or not current:
            break
        allowed.add(current)
    descendants = {child} if child is not None else set()
    changed = True
    while changed:
        old = len(descendants)
        descendants.update(pid for pid,value in all_processes.items() if value['parent'] in descendants)
        changed = len(descendants) != old
    allowed.update(descendants)
    for pid,value in after['processes'].items():
        old = before['processes'].get(pid)
        if pid not in allowed and (old is None and value['ticks'] > 0 or old is not None and
                (old['start'] != value['start'] or value['ticks'] > old['ticks'])):
            reasons.append('concurrent_cpu_activity')
            break
    return sorted(set(reasons))


def platform_reasons(value):
    reasons = []
    if not value.get('governors') or any(not v for v in value['governors'].values()): reasons.append('unknown_governor')
    reasons.extend(power_reasons(value.get('power_supplies')))
    if value['system'] != 'Linux' or value['machine'] != 'x86_64': reasons.append('unsupported_reference_platform')
    if value['logical_cores'] < 4 or not value['ram_bytes'] or value['ram_bytes'] < 8*1024**3: reasons.append('reference_capacity')
    if not value['cpu'] or not value['physical_cores'] or any(any(v is None for v in cpu.values()) for cpu in value['cpu']): reasons.append('unknown_cpu')
    if not value['distribution'] or not value['filesystem'] or not value['same_filesystem']: reasons.append('unknown_or_split_filesystem')
    devices = value['block_devices']
    if not devices or not devices.get('blockdevices') or any(d.get('rota') not in (False,0)
            or d.get('type') not in ('disk','part','crypt','lvm') for d in devices['blockdevices']):
        reasons.append('local_ssd_unproven')
    observed = value['runtime']['observed']
    if not observed or observed.get('implementation') != 'cpython' or '.'.join(observed.get('version','').split('.')[:2]) not in ('3.10','3.11','3.12','3.13','3.14'):
        reasons.append('unsupported_runtime')
    return reasons
