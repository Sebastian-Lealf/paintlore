"""Installs only the pieces you want. Nothing is obligatory.
py instala.py                    what there is, what is missing and how much it weighs
py instala.py paint --yes        downloads those pieces and what they need (without --yes it only says how much)
py instala.py test               checks itself, without downloading"""
import glob, importlib.util, json, os, re, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, 'bob-local', 'bob_local'), os.path.join(HERE, 'app')]; import equipo, piezas; from forja3d import blender_ai
M, G = (json.load(open(os.path.join(HERE, f), encoding='utf-8')) for f in ('modulos.json', 'programas.json')); E = os.environ.get
if os.name != 'nt': G = {k: {**v, **v.get('linux', {})} for k, v in G.items()}
VERSION = open(os.path.join(HERE, 'VERSION')).read().strip(); REPO = 'Sebastian-Lealf/paintlore'


def comfy(): return os.path.join(E('COMFY', os.path.join(HERE, 'comfy')), 'ComfyUI')


def places():
    """The folders of models: ours, those of ComfyUI, and the others that ComfyUI was told about."""
    y = os.path.join(comfy(), 'extra_model_paths.yaml'); return [os.path.join(HERE, 'modelos'), os.path.join(comfy(), 'models')] + (re.findall(r'^\s+base_path:\s*(\S.*?)\s*$', open(y, encoding='utf-8').read(), re.M) if os.path.exists(y) else [])


def have(f, size, P=None):
    """Where a file is, if it is whole. The sizes of modulos.json are rounded to 0.01 GB."""
    L = [os.path.join(p, f) for p in P or places()] + ([E('ESCALA')] if f.endswith('x4plus.pth') and E('ESCALA') and not P else [])
    return next((p for p in L if os.path.exists(p) and abs(os.path.getsize(p) / 1e9 - size) < .011), None)


def system(L):
    """On Linux some things come from the system: the order that installs the ones that are missing, or nothing."""
    P = dict.fromkeys(p for f in L for p in f.get('apt', '').split() if not (importlib.util.find_spec('ensurepip') if p == 'python3-venv' else shutil.which(p))); return P and 'Something of the system is missing. Run this and try again:  sudo apt update && sudo apt install ' + ' '.join(P)


def program(k):
    if k == 'git': return os.path.exists(equipo.BASH) and not system([G[k]])
    if k == 'comfy': return os.path.exists(os.path.join(comfy(), 'main.py'))
    if k == 'bob': from forja3d import engine; c = engine.command()[0]; return bool(E('FORJA_BOB') or c != 'wsl.exe' and os.path.exists(c))
    if k == 'gguf': return any(os.path.exists(os.path.join(d, 'ComfyUI-GGUF', 'nodes.py')) for d in (os.path.join(HERE, 'nodos'), os.path.join(comfy(), 'custom_nodes')))
    return bool(E('BLENDER') and os.path.exists(E('BLENDER')) if k == 'blender' else shutil.which(k))


def newer(tell=None, stop=lambda: False):
    """The version on GitHub, if it is newer than this one: (version, what is new). With `tell` it downloads the installer and gives its path; on Linux, the address of its page."""
    r = piezas.ask('https://api.github.com/repos/%s/releases/latest' % REPO); n = lambda t: [int(x) for x in re.findall(r'\d+', t)[:3]]
    if n(r['tag_name']) <= n(VERSION): return None
    if not tell: return r['tag_name'].lstrip('v'), (r.get('body') or '').strip().split('\n')[0][:200]
    if os.name != 'nt': return r['html_url']
    a = next(a for a in r['assets'] if a['name'] == 'Framelore.exe'); return piezas.download(a['browser_download_url'], os.path.join(HERE, 'programs', 'update', 'Framelore.exe'), (a.get('digest') or '').replace('sha256:', '') or None, tell, stop)


def model(n): a, b = n.split(':'); return os.path.exists(os.path.join(E('OLLAMA_MODELS', os.path.expanduser('~/.ollama/models')), 'manifests', 'registry.ollama.ai', 'library', a, b))


def missing(k): return [f for f in M[k]['files'] if not have(*f[:2])]


def wanted(L):
    """The chosen pieces with those they need, in order and without repeating."""
    out = []
    for k in L:
        for x in wanted([n for n in M[k]['needs'] if n in M]) + [k]: x in out or out.append(x)
    return out


def todo(L):
    """What has to be downloaded for these pieces, as piezas.get() wants it: programs first."""
    W = wanted(L); P = [n for n in G if any(n in M[k]['needs'] for k in W) and not program(n)]; hf = lambda u: (lambda m: m and [m[1], m[2]])(re.match(r'https://huggingface\.co/([^/]+/[^/]+)/resolve/main/(.+)', u))
    return [{**G[n], 'to': 'programs/%s/' % n, 'unpack': True} for n in P] + [{'to': 'modelos/' + f, 'gb': g, 'url': u, 'hf': hf(u), 'version': ''} for k in W for f, g, u in missing(k)] + [{'ollama': M[k]['ollama'], 'to': 'ollama/' + M[k]['ollama'], 'gb': M[k]['gb']} for k in W if 'ollama' in M[k] and not model(M[k]['ollama'])] + [{'name': 'MCP for Blender', 'to': 'blender_ai/', 'gb': .06, 'ai': True} for k in W if k == 'hands' and not blender_ai.ready()]


def ready(k): return not todo([k])


def own_python(d, pip):
    """On Linux ComfyUI comes without Python or PyTorch: they go in d/.venv. The folder only gets its real name at the end, so a half done one is done again."""
    new = glob.glob(os.path.join(d, 'ComfyUI-*'))[0]; py = os.path.join(d, '.venv', 'bin', 'python')
    for a in ([sys.executable, '-m', 'venv', os.path.join(d, '.venv')], [py, '-m', 'pip', 'install', *pip], [py, '-m', 'pip', 'install', '-r', os.path.join(new, 'requirements.txt')]): subprocess.run(a, check=True)
    os.rename(new, os.path.join(d, 'ComfyUI'))


def install(L, tell=lambda f, done, total: 0, stop=lambda: False):
    """Downloads one thing at a time. Stopping halfway is fine: it goes on from there."""
    F = todo(L); s = system(F)
    if s: raise RuntimeError(s)
    for f in F:
        if 'ai' in f: tell(f, 0, 1); blender_ai.install(yes=True); tell(f, 1, 1); continue   # its own installer; the guides are copied from here
        piezas.get([f], HERE, tell, stop); n = f['to'].split('/')[1]
        if n == 'gguf':
            d = os.path.join(HERE, 'nodos', 'ComfyUI-GGUF'); shutil.rmtree(d, ignore_errors=True); shutil.move(next(iter(glob.glob(os.path.join(HERE, 'programs', 'gguf', '*', 'ComfyUI-GGUF-*')))), d)
        if 'pip' in f: tell({**f, 'name': 'PyTorch'}, 0, 1); own_python(os.path.join(HERE, 'programs', 'comfy', f['version']), f['pip'])
        if f['to'].startswith('programs/'): equipo.refresh()
        if n in ('gguf', 'comfy') and program('gguf') and program('comfy'): subprocess.run([E('CPY') or os.path.join(os.path.dirname(comfy()), 'python_embeded', 'python.exe'), '-s', '-m', 'pip', 'install', '-q', '-r', next(p for d in (os.path.join(HERE, 'nodos'), os.path.join(comfy(), 'custom_nodes')) for p in [os.path.join(d, 'ComfyUI-GGUF', 'requirements.txt')] if os.path.exists(p))], check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


def main(L, yes):
    if not L:
        for k, m in M.items(): t = todo([k]); print('%-7s %-9s %-68s %s%s' % (k, 'missing' if t else 'ready', m['what'], m['ai'], ', %.1f GB to download' % sum(f['gb'] for f in t) if t else ''))
        print('\nTo paint your own models, `paint` is enough.'); return
    bad = [k for k in L if k not in M]
    if bad: sys.exit('I do not know: %s. There are: %s' % (', '.join(bad), ', '.join(M)))
    F = todo(L); s = system(F)
    for k in wanted(L): print('%-7s %s. Licence: %s' % (k, M[k]['ai'], M[k]['license']))
    for f in F: print('  %6.2f GB  %s' % (f['gb'], f.get('name') or f['to'].split('/')[-1]))
    print('To download: %.1f GB' % sum(f['gb'] for f in F))
    if s: sys.exit(s)
    if F and not yes: print('Add --yes to download.'); return
    install(L, lambda f, d, n: print('\r%s %3.0f %%   ' % (f.get('name') or f['to'].split('/')[-1], min(100, 100 * d / max(n, 1))), end='', flush=True)); print('\nReady.')


if __name__ == '__main__':
    A = sys.argv[1:]
    if A == ['test']:
        import functools, http.server, tempfile, threading, zipfile
        assert wanted(['paint']) == ['photo', 'bigger', 'paint'] and all(n in M or n in G for m in M.values() for n in m['needs']) and all(u.startswith('https://') for m in M.values() for _, _, u in m['files'])
        real, program = program, lambda k: False; q = [f['to'] for f in todo(['photo'])]; assert q[:3] == ['programs/git/', 'programs/comfy/', 'programs/gguf/'], q; program = real
        if 'fast' in M: assert wanted(['fast']) == ['photo', 'video', 'fast'] and wanted(['sculpt', 'photo']) == ['photo', 'sculpt']
        ask, piezas.ask = piezas.ask, lambda u: {'tag_name': 'v99.0.0', 'body': 'x\ny'}; assert newer() == ('99.0.0', 'x'); piezas.ask = lambda u: {'tag_name': 'v' + VERSION}; assert newer() is None; piezas.ask = ask
        assert not system([{}]) and system([{'apt': 'no-such-program'}]).endswith('sudo apt install no-such-program')
        with tempfile.TemporaryDirectory(dir=HERE) as t:
            open(os.path.join(t, 'x.bin'), 'wb').write(b'0' * 1000); assert have('x.bin', 0, [t]) and not have('x.bin', 1, [t]) and not have('y.bin', 0, [t])
            data = bytes(range(256)) * 9000   # a cut download goes on: a small local server that knows Range
            class S(http.server.BaseHTTPRequestHandler):
                def do_GET(s): a = int((s.headers.get('Range') or 'bytes=0-')[6:-1]); D = z if s.path.endswith('.zip') else data; s.send_response(206 if a else 200); s.send_header('Content-Length', str(len(D) - a)); s.end_headers(); s.wfile.write(D[a:])
                def log_message(s, *a): pass
            with zipfile.ZipFile(os.path.join(t, 'p.zip'), 'w') as h: i = zipfile.ZipInfo('tool-1/bin/tool.exe'); i.external_attr = 0o755 << 16; h.writestr(i, 'x')
            z = open(os.path.join(t, 'p.zip'), 'rb').read(); srv = http.server.HTTPServer(('127.0.0.1', 0), S); threading.Thread(target=srv.serve_forever, daemon=True).start(); at = 'http://127.0.0.1:%d/' % srv.server_port; os.makedirs(os.path.join(t, 'modelos', 'vae')); open(os.path.join(t, 'modelos', 'vae', 'z.bin.part'), 'wb').write(data[:5000])
            piezas.get([{'to': 'modelos/vae/z.bin', 'gb': 0, 'url': at + 'z.bin'}, {'to': 'programs/tool/', 'gb': 0, 'url': at + 'p.zip', 'version': '1', 'unpack': True}, {'to': 'programs/bob/', 'gb': 0, 'url': at + 'bob-x', 'version': '1', 'unpack': True}], t); assert all(os.access(os.path.join(t, 'programs', *p), os.X_OK) for p in (('tool', '1', 'tool-1', 'bin', 'tool.exe'), ('bob', '1', 'bob-x'))); assert open(os.path.join(t, 'modelos', 'vae', 'z.bin'), 'rb').read() == data and os.path.exists(os.path.join(t, 'programs', 'tool', '1', 'tool-1', 'bin', 'tool.exe')); srv.shutdown()
            os.makedirs(os.path.join(t, 'c', 'ComfyUI-1')); run, subprocess.run, C = subprocess.run, lambda a, **k: C.append(a), []; own_python(os.path.join(t, 'c'), ['torch']); subprocess.run = run; assert len(C) == 3 and C[1][-1] == 'torch' and os.path.isdir(os.path.join(t, 'c', 'ComfyUI'))
        print('install ok')
    else: main([a for a in A if not a.startswith('--')], '--yes' in A)
