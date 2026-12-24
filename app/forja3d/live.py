"""The live view: a page on this computer where the person turns the model in 3D while it is being made. It only looks at the files of a folder, so it is the same with Bob, with Blender or with anything that writes a .glb.
py -m forja3d.live <folder>      py -m forja3d.live test"""
import glob, json, mimetypes, os, re, secrets, sys, threading, time, urllib.parse, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'web'); OPEN = {}
when = lambda f: os.path.getmtime(f) if os.path.exists(f) else 0


def find(root):
    """The model of now and the files of each phase. 0 the shape, 1 the photographs, 2 the textures, 3 finished."""
    g = lambda *P: [f for p in P for f in glob.glob(os.path.join(glob.escape(root), *p.split('/')))]
    shapes = (g('model.glb') if g('pintura/') else []) or [f for f in g('*.glb', '.forja/*.glb', 'objetos/*.glb') if not f.endswith('.new.glb')]; shape = max(shapes, key=when, default=None)
    jobs = {d: max([when(f) for f in glob.glob(os.path.join(glob.escape(d), '*'))] or [0]) for d in g('*_painted/*/', 'pintura/')}; D = max(jobs, key=jobs.get, default=None)
    if not D or shape and when(shape) > jobs[D]: return {'name': os.path.splitext(os.path.basename(shape))[0] if shape else '', 'phase': 0 if shape else -1, 'words': '', 'again': []}, {'shape': shape} if shape else {}
    own = os.path.basename(os.path.dirname(os.path.normpath(D))); name = own[:-8] if own.endswith('_painted') else re.sub(r'^\d{6}_\d{6}_', '', os.path.basename(os.path.normpath(root))).replace('_', ' '); shape = next((f for f in g('.forja/%s.glb' % name, '%s.glb' % name) if os.path.exists(f)), shape)
    at = lambda n: os.path.join(D, n); L = lambda n: open(at(n), encoding='utf-8').read() if os.path.exists(at(n)) else ''
    F = {'shape': shape, 'final': at('pintado.glb'), **{k: at(k + '.png') for k in ('foto_1', 'foto_2', 'color', 'orm', 'normal', *('%s%d' % (a, i) for a in 'vs' for i in range(8)))}}
    phase = 3 if os.path.exists(F['final']) else 2 if os.path.exists(at('foto_2_x2.png')) else 1
    return {'name': name, 'phase': phase, 'words': L('words.txt') or L('idea.txt'), 'again': [int(x) for x in L('malas.txt').split()] if phase == 1 and os.path.exists(F['foto_2']) else []}, {k: f for k, f in F.items() if f and os.path.exists(f)}


def make(root, port=0):
    key = secrets.token_urlsafe(18)

    class H(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass

        def send(self, code, body, kind='application/json', cache='no-store'):
            self.send_response(code); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body))); self.send_header('Cache-Control', cache); self.send_header('X-Content-Type-Options', 'nosniff'); self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'self' blob: data:; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'"); self.end_headers(); self.wfile.write(body)

        def do_GET(self):
            if (self.headers.get('Host') or '').rsplit(':', 1)[0] not in ('127.0.0.1', 'localhost'): return self.send(403, b'"this computer only"')   # stops DNS rebinding
            u = urllib.parse.urlparse(self.path); p = urllib.parse.unquote(u.path)
            if p == '/' or p.startswith('/web/'):
                f = os.path.normpath(os.path.join(WEB, 'live.html' if p == '/' else p[5:]))
                if not f.startswith(WEB + os.sep) or not os.path.isfile(f): return self.send(404, b'"not found"')
                kind, cache = 'text/javascript' if f.endswith('.js') else mimetypes.guess_type(f)[0] or 'application/octet-stream', 'max-age=3600' if 'vendor' in p else 'no-store'
            else:
                if not secrets.compare_digest(urllib.parse.parse_qs(u.query).get('k', [''])[0], key): return self.send(403, b'"open it from the link"')
                s, F = find(root() if callable(root) else root)
                if p == '/state': return self.send(200, json.dumps({**s, 'files': {k: int(when(f) * 1000) for k, f in F.items()}}).encode())
                f = F.get(p[1:]); kind, cache = 'model/gltf-binary' if f and f.endswith('.glb') else 'image/png', 'no-store'   # only the names of find(): no path comes from the page
                if not f: return self.send(404, b'"not found"')
            try:
                with open(f, 'rb') as h: d = h.read()
            except OSError: return self.send(404, b'"not ready"')   # it is being written
            self.send(200, d, kind, cache)

    s = ThreadingHTTPServer(('127.0.0.1', port), H); s.daemon_threads = True; return s, 'http://127.0.0.1:%d/?k=%s' % (s.server_address[1], key)


def start(root, show=True):
    """One page for each program, opened in the browser the first time."""
    if not OPEN: s, OPEN['link'] = make(root); threading.Thread(target=s.serve_forever, daemon=True).start(); show and not os.environ.get('FORJA_NO_BROWSER') and webbrowser.open(OPEN['link'])
    return OPEN['link']


def test():
    import tempfile, urllib.error, urllib.request
    with tempfile.TemporaryDirectory() as t:
        put = lambda n, dt: (os.makedirs(os.path.dirname(os.path.join(t, n)), exist_ok=True), open(os.path.join(t, n), 'w').write(n), os.utime(os.path.join(t, n), (time.time() + dt,) * 2)); look = lambda: find(t)[0]['phase']
        assert look() == -1; put('.forja/a.glb', 0); assert look() == 0; put('a_painted/x/v0.png', 1); assert look() == 1; put('a_painted/x/foto_2.png', 2); put('a_painted/x/malas.txt', 2); open(os.path.join(t, 'a_painted/x/malas.txt'), 'w').write('0 4'); assert find(t)[0]['again'] == [0, 4]
        put('a_painted/x/foto_2_x2.png', 3); assert look() == 2; put('a_painted/x/pintado.glb', 4); assert look() == 3 and find(t)[0]['name'] == 'a'; put('b.glb', 9); assert look() == 0 and find(t)[0]['name'] == 'b'; put('261224_104924_old_pump/pintura/v0.png', 1); assert find(os.path.join(t, '261224_104924_old_pump', ''))[0]['name'] == 'old pump'
        s, link = make(t); threading.Thread(target=s.serve_forever, daemon=True).start(); b, k = link.split('?')
        def get(u, **h):
            try: return urllib.request.urlopen(urllib.request.Request(b + u, headers=h)).read()
            except urllib.error.HTTPError as e: return e.code
        assert json.loads(get('state?' + k))['phase'] == 0 and get('shape?' + k) == b'b.glb' and get('state') == 403 and get('state?' + k, Host='evil.com') == 403 and get('b.glb?' + k) == 404 and get('web/../live.py') == 404 and b'<canvas' in get(''); s.shutdown(); print('live ok')


if __name__ == '__main__':
    if sys.argv[1:] == ['test']: test()
    else: s, link = make(os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')); print(link, flush=True); s.serve_forever()
