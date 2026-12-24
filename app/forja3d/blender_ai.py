"""Blender for your AI. Two things made by others, each one with its licence:
- MCP for Blender (GPL-3.0, github.com/ahujasid/mcp-for-blender): lets Claude, Codex and others work inside the Blender that is open. Here only its own installer is called.
- Blender Agent Skills (MIT, github.com/EL4CTEO/blender-skills): 28 guides of modelling, materials, light, rigging and animation. They are in blender_skills.

py blender_ai.py                     what there is and what is missing
py blender_ai.py install [--yes]     installs what is missing (--yes: connects every AI app it finds, without asking)"""
import glob, json, os, re, shutil, subprocess, sys
SKILLS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'blender_skills'); NAMES = sorted(os.path.basename(d) for d in glob.glob(os.path.join(SKILLS, 'blender-*')))
MINE = re.compile(r'(mcp-for-blender|blender-mcp)')


def home(*p): return os.path.join(os.path.expanduser('~'), *p)


def read(p):
    try: return open(p, encoding='utf-8', errors='replace').read()
    except OSError: return ''


def connected():
    """The AI apps that already have it."""
    out = []; roaming = os.environ.get('APPDATA', home('.config'))
    for n, p in (('Claude Code', home('.claude.json')), ('Claude Desktop', os.path.join(roaming, 'Claude', 'claude_desktop_config.json')), ('Cursor', home('.cursor', 'mcp.json'))):
        try: d = json.loads(read(p) or '{}').get('mcpServers') or {}
        except (ValueError, AttributeError): d = {}
        if MINE.search(json.dumps(d)): out.append(n)
    if re.search(r'(?m)^\s*(command|args)\s*=.*' + MINE.pattern, read(home('.codex', 'config.toml'))): out.append('Codex')
    return out


def folders():
    """Where each AI app that is here looks for skills: (where to put them, where else they may already be)."""
    return [(home('.claude', 'skills'), [])] * os.path.isdir(home('.claude')) + [(home('.agents', 'skills'), [home('.codex', 'skills')])] * os.path.isdir(home('.codex'))


def lacking(): return [(n, to) for to, also in folders() for n in NAMES if not any(os.path.isdir(os.path.join(d, n)) for d in [to] + also)]


def blender(*p): return os.path.join(os.environ.get('APPDATA', home('.config')), *(('Blender Foundation', 'Blender') if os.name == 'nt' else ('blender',)), *p)


def addon(): return bool(glob.glob(blender('*', 'scripts', 'addons', 'blender_mcp*')) + glob.glob(blender('*', 'extensions', '*', '*mcp*')))


def state(): return {'mcp_for_blender_in': connected(), 'addon_in_blender': addon(), 'skills': len(NAMES), 'skills_missing': len(lacking()), 'ai_apps_with_skills': len(folders())}


def ready(): return bool(connected()) and addon() and not lacking()


def copy():
    """Never on top of one that is there: the person may have changed it."""
    L = lacking()
    for n, to in L: shutil.copytree(os.path.join(SKILLS, n), os.path.join(to, n), ignore=shutil.ignore_patterns('__pycache__'))
    return len(L)


def uvx(): return shutil.which('uvx') or next((p for p in (home('.local', 'bin', 'uvx.exe' if os.name == 'nt' else 'uvx'), os.path.join(os.environ.get('LOCALAPPDATA', ''), 'Microsoft', 'WinGet', 'Links', 'uvx.exe')) if os.path.exists(p)), None)


def install(yes=False):
    n = copy(); q = {'stdin': subprocess.DEVNULL, 'stdout': subprocess.PIPE, 'stderr': subprocess.STDOUT, 'creationflags': getattr(subprocess, 'CREATE_NO_WINDOW', 0)} if yes else {}
    if connected() and addon(): return n
    if not uvx():
        if not shutil.which('winget'): raise RuntimeError('uv is missing. Install it from https://docs.astral.sh/uv/ and ask again')
        subprocess.run(['winget', 'install', '--id=astral-sh.uv', '-e', *(['--accept-source-agreements', '--accept-package-agreements'] if yes else [])], timeout=600, **q)
    if not uvx(): raise RuntimeError('uv was installed: close this, open it again, and ask once more')
    r = subprocess.run([uvx(), 'mcp-for-blender', 'setup', *(['--yes'] if yes else [])], env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PATH': os.path.dirname(os.environ.get('BLENDER', '')) + os.pathsep + os.environ.get('PATH', '')}, timeout=900 if yes else None, **q)
    if connected() and not addon(): raise RuntimeError('your AI is connected, but the part that goes inside Blender is missing. Open Blender once, close it, and ask again')
    if r.returncode: raise RuntimeError('the installer of MCP for Blender stopped: ' + (r.stdout or b'').decode('utf-8', 'replace')[-400:])
    return n


def test():
    import tempfile
    global home
    real, env = home, dict(os.environ)
    with tempfile.TemporaryDirectory() as t:
        home = lambda *p: os.path.join(t, *p); os.environ['APPDATA'] = t; put = lambda p, s: (os.makedirs(os.path.dirname(home(p)), exist_ok=True), open(home(p), 'w').write(s))
        try:
            assert len(NAMES) == 28 and all(read(os.path.join(SKILLS, n, 'SKILL.md')).startswith('---') for n in NAMES) and 'MIT' in read(os.path.join(SKILLS, 'LICENSE'))
            assert not folders() and not connected() and not ready(); put('.claude.json', '{"history": "blender-mcp"}'); assert not connected()
            put('.claude/skills/blender-core/SKILL.md', 'mine'); put('.codex/skills/blender-core/SKILL.md', 'mine'); assert copy() == 27 * 2 and not lacking() and read(home('.claude', 'skills', 'blender-core', 'SKILL.md')) == 'mine' and copy() == 0
            put('.claude.json', '{"mcpServers": {"blender": {"command": "uvx", "args": ["mcp-for-blender"]}}}'); put('.codex/config.toml', '[mcp_servers.blender]\ncommand = "uvx"\nargs = ["blender-mcp"]\n'); assert connected() == ['Claude Code', 'Codex'] and not ready(); put(os.path.relpath(blender('5.1', 'scripts', 'addons', 'blender_mcp.py'), t), 'x'); assert ready()
        finally: home = real; os.environ.clear(); os.environ.update(env)
    print('blender_ai ok, %d skills' % len(NAMES))


if __name__ == '__main__':
    A = sys.argv[1:]
    if A[:1] == ['test']: test()
    elif A[:1] == ['install']:
        try: print('%d skills copied. Close your AI app completely and open it again, and open Blender.' % install('--yes' in A))
        except RuntimeError as e: sys.exit(str(e))
    else: print(json.dumps(state(), indent=1))
