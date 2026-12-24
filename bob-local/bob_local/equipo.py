"""Looks at this computer (card, memory, disks) and keeps what the person chose. py equipo.py"""
import ctypes, glob, json, os, platform, shutil, subprocess, sys
FORJA = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).replace('\\', '/')
def bash():
    """Git's bash. Never plain `bash`: on Windows it can be the one of WSL. Ours, in programs, only if there is no other."""
    if os.name != 'nt': return shutil.which('bash') or 'bash'
    g = shutil.which('git'); L = [os.environ.get('GIT_BASH'), g and os.path.join(os.path.dirname(os.path.dirname(g)), 'bin', 'bash.exe'), 'C:/Program Files/Git/bin/bash.exe', os.path.expandvars('%LOCALAPPDATA%/Programs/Git/bin/bash.exe'), *glob.glob(FORJA + '/programs/git/*/bin/bash.exe')]
    return next((p for p in L if p and os.path.exists(p)), 'bash')


def refresh():
    """After installing a program: finds it without opening the window again."""
    global BASH
    BASH = bash(); os.environ['PATH'] = os.pathsep.join([d for d in glob.glob(FORJA + '/programs/ffmpeg/*/*/bin') + glob.glob(FORJA + '/programs/ollama/*') + glob.glob(FORJA + '/programs/ollama/*/bin') if d not in os.environ['PATH']] + [os.environ['PATH']]); paths()


def paths():
    """What rutas.sh says of this PC, for the window and the MCP door: they are not born from a shell script that reads it."""
    f = FORJA + '/rutas.sh'; K = ('BLENDER', 'COMFY', 'CPY', 'ESCALA', 'OLLAMA_MODELS', 'TURNOS')   # FORJA_BOB too, but it is an order, not a path
    if not os.path.exists(f) or os.environ.get('FORJA') or not os.path.exists(BASH): return
    r = subprocess.run([BASH, '-c', '. "$0"; for v in %s; do echo "$(cygpath -m "${!v}" 2>/dev/null)"; done; echo "$FORJA_BOB"' % ' '.join(K), f], env={k: v for k, v in os.environ.items() if k not in K or os.path.exists(v)}, capture_output=True, encoding='utf-8', stdin=subprocess.DEVNULL, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    os.environ.update({k: v for k, v in zip(K + ('FORJA_BOB',), r.stdout.split('\n')) if v})


refresh()
def cards():
    """Every graphics card of any brand: [{'name', 'vram' in GB, 'kind'}], the biggest first. Nothing to install."""
    r = []
    try:
        for l in subprocess.run(['nvidia-smi', '--query-gpu=name,memory.total', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=10).stdout.strip().splitlines(): n, v = l.rsplit(',', 1); r.append({'name': n.strip(), 'vram': round(float(v) / 1024, 1), 'kind': 'cuda'})
    except (OSError, ValueError, subprocess.TimeoutExpired): pass
    if os.name == 'nt':   # the driver writes the real size here; the usual Windows question (AdapterRAM) stops at 4 GB
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}') as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    try:
                        with winreg.OpenKey(k, winreg.EnumKey(k, i)) as c: n = winreg.QueryValueEx(c, 'DriverDesc')[0]; v = winreg.QueryValueEx(c, 'HardwareInformation.qwMemorySize')[0]
                    except OSError: continue
                    if 'nvidia' not in n.lower() or not r: r.append({'name': n, 'vram': round(v / 2**30, 1), 'kind': 'vulkan'})
        except OSError: pass
    elif sys.platform == 'darwin':
        try: r.append({'name': 'Apple', 'vram': round(int(subprocess.run(['sysctl', '-n', 'hw.memsize'], capture_output=True, text=True, timeout=5).stdout) / 2**30 * .7, 1), 'kind': 'metal'})   # shared with the system: about 70 % can be used
        except (OSError, ValueError, subprocess.TimeoutExpired): pass
    else:
        for f in glob.glob('/sys/class/drm/card*/device/mem_info_vram_total'):
            with open(f) as g: r.append({'name': 'AMD or Intel (%s)' % f.split('/')[4], 'vram': round(int(g.read()) / 2**30, 1), 'kind': 'vulkan'})
    return sorted(r, key=lambda c: -c['vram'])


def disks():
    """[{'root', 'free' and 'total' in GB, 'ssd': True, False or None (unknown), 'system'}]"""
    r = []
    if os.name == 'nt':
        kind = {}
        try:
            for l in subprocess.run(['powershell', '-NoProfile', '-Command', 'Get-Partition | Where-Object DriveLetter | ForEach-Object { "$($_.DriveLetter) $((Get-PhysicalDisk | Where-Object DeviceId -eq $_.DiskNumber).MediaType)" }'], capture_output=True, text=True, timeout=25, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)).stdout.splitlines(): a, _, b = l.strip().partition(' '); kind[a.upper()] = {'SSD': True, 'HDD': False}.get(b.strip())
        except (OSError, subprocess.TimeoutExpired): pass
        mask = ctypes.windll.kernel32.GetLogicalDrives(); L = [chr(65 + i) for i in range(26) if mask >> i & 1 and ctypes.windll.kernel32.GetDriveTypeW(chr(65 + i) + ':\\') == 3]; me = os.environ.get('SystemDrive', 'C:')[0].upper(); L = [(a + ':\\', kind.get(a), a == me) for a in L]
    else:
        spin = [open(f).read().strip() for f in glob.glob('/sys/block/[snv]*/queue/rotational')]; L = [(os.path.expanduser('~'), {'0': True, '1': False}.get(spin[0]) if len(set(spin)) == 1 else None, True)]
    for root, ssd, me in L:
        try: d = shutil.disk_usage(root); r.append({'root': root, 'free': round(d.free / 1e9, 1), 'total': round(d.total / 1e9, 1), 'ssd': ssd, 'system': me})
        except OSError: pass
    return r


def computer(folder='.'):
    """Memory, processor, cards and disks. Anything it cannot read stays 0 or empty, which only makes the advice more careful."""
    ram = spare = free = 0
    if os.name == 'nt':
        class S(ctypes.Structure): _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ('total', 'free', 'commit', 'commit_free', 'v', 'vf', 'x')]
        s = S(); s.n = ctypes.sizeof(S); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)); ram = s.total / 2**30; spare = s.commit_free / 2**30; free = s.free / 2**30
    elif os.path.exists('/proc/meminfo'):
        with open('/proc/meminfo') as f: m = {l.split(':')[0]: int(l.split()[1]) / 2**20 for l in f}
        ram, free = m['MemTotal'], m['MemAvailable']; spare = free + m['SwapFree']
    elif hasattr(os, 'sysconf'): ram = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2**30; spare = free = ram
    C = cards(); c = C[0] if C else {'name': '', 'vram': 0, 'kind': 'cpu'}
    return {'cpu': platform.processor(), 'cores': os.cpu_count(), 'ram': round(ram, 1), 'spare': round(spare, 1), 'free': round(free, 1), 'card': c['name'], 'vram': c['vram'], 'kind': c['kind'], 'cards': C, 'disks': disks(), 'disk': round(shutil.disk_usage(folder).free / 1e9, 1)}


# --- what the person chose. 'auto' means: decide again every time from the computer as it is now
AUTO = {'web': 'auto', 'lang': 'auto'}   # web: auto = nothing leaves the computer; yes = measures from Wikipedia


def settings(path, new=None):
    """Reads the choices, or changes some. Unknown or broken values go back to auto."""
    try: old = json.load(open(path, encoding='utf-8'))
    except (OSError, ValueError): old = {}
    u = old.get('use') if isinstance(old.get('use'), dict) else {}; c = {**{k: u.get(k, 'auto') for k in AUTO}, **(new or {})}   # the rest of the file is not ours
    if new is not None:
        with open(path + '.tmp', 'w', encoding='utf-8') as f: json.dump({**old, 'use': c}, f, indent=1)
        os.replace(path + '.tmp', path)
    return c


if __name__ == '__main__': print(json.dumps(computer(), indent=1))
