"""Runs the official Bob binary: the one of this program, the `bob` of the system or, on Windows without either, the one inside WSL."""
import glob, json, os, re, shlex, shutil, subprocess


def command():
    """FORJA_BOB overrides everything, e.g. `wsl.exe -e bash /home/me/bob.sh`. It must accept Bob's arguments and use the current folder."""
    if os.environ.get('FORJA_BOB'): return shlex.split(os.environ['FORJA_BOB'])
    own = next(iter(sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'programs', 'bob', '*', 'bob-windows-*.exe' if os.name == 'nt' else 'bob-linux-x86_64')), reverse=True)), None) or shutil.which('bob')
    if own: return [os.path.abspath(own)]
    if os.name == 'nt': return ['wsl.exe', '-e', 'sh', '-c', 'exec ~/.local/bin/bob "$@"', 'bob']
    return [os.path.expanduser('~/.local/bin/bob')]


def run(folder, *args, timeout=180):
    """Bob with relative paths inside `folder`. Returns its JSON report, or {'ok': False, 'error': ...}."""
    try: r = subprocess.run(command() + list(args), cwd=folder, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except subprocess.TimeoutExpired: return {'ok': False, 'error': 'Bob took more than %d s and was stopped' % timeout}
    except OSError as e: return {'ok': False, 'error': 'Bob is not installed: %s' % e}
    t = r.stdout.decode('utf-8', 'replace').replace('\0', ''); m = re.search(r'^\{.*\}\s*$', t, re.M)
    if m:
        try: return json.loads(m.group(0))
        except ValueError: pass
    return {'ok': r.returncode == 0, 'text': t, **({} if r.returncode == 0 else {'error': (r.stderr.decode('utf-8', 'replace').replace('\0', '') or t or 'Bob failed').strip()[-600:]})}


def version():
    r = run(os.getcwd(), 'version', timeout=60); m = re.search(r'bob\s+([\d.]+)', r.get('text', '')); return m.group(1) if m else None
