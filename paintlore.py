"""Paintlore: realistic textures for the 3D models that your AI makes, painted by an image AI on your own computer. An MCP server with no dependencies.
py paintlore.py                         the server. Claude, Codex and the others start it by themselves
py paintlore.py install [pieces] [--yes]   what is missing and how much it weighs; with --yes it downloads it
py paintlore.py connect                 the line that connects it to your AI
py paintlore.py paint model.glb "what it is"   without any AI connected: then you are the judge of the photographs
py paintlore.py test"""
import json, os, shutil, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'app'), os.path.join(HERE, 'bob-local', 'bob_local')]


def workplace():
    """Where the models are: PAINTLORE_ROOT, or the project that is open in the AI. A desktop app starts in a system folder: then, one of ours."""
    d = os.environ.get('PAINTLORE_ROOT') or os.getcwd(); bad = os.path.normcase(os.path.abspath(d)).startswith(os.path.normcase(os.environ.get('SystemRoot', 'C:/Windows'))) or not os.access(d, os.W_OK)
    d = os.path.join(os.path.expanduser('~'), 'Paintlore') if bad else d; os.makedirs(d, exist_ok=True); return os.path.abspath(d)


import equipo; equipo.paths()
import instala
os.environ['FORJA_ROOT'] = workplace(); os.environ.setdefault('FORJA_PAINTER', '"%s" "%s/bob-local/pinta_mcp.sh"' % (equipo.BASH.replace('\\', '/'), HERE.replace('\\', '/')))
from forja3d import engine, mcp as M
GUIDES = os.path.join(HERE, 'guides'); TOPICS = sorted(f[:-3] for f in os.listdir(GUIDES) if f.endswith('.md')); OLD, JOB = M.call, {}
M.TOOLS = {
    'guide': ('How to get good textures. Read `paint` before the first `paint`; `blender` or `bob`, the one you use to make the shape.', {'topic': {'type': 'string', 'enum': TOPICS}}, ['topic']),
    'setup': ('What this computer has, what is missing and how much it weighs. With `install` it downloads those pieces in the background; call it again without anything to see how it goes. It is a big download: tell the person the size and wait for their yes first.', {'install': {'type': 'array', 'items': {'type': 'string', 'enum': list(instala.M)}}, 'agreed': {'type': 'boolean', 'description': 'The person has seen the size and said yes'}}, []),
    'paint': M.TOOLS['paint'], **M.TOOLS}


def sizes(L): return round(sum(f['gb'] for f in instala.todo(L)), 1)


def setup(a):
    L = a.get('install') or []
    if L and not (JOB.get('thread') and JOB['thread'].is_alive()):
        if not a.get('agreed'): return {'to_download_gb': sizes(L), 'pieces': {k: instala.M[k]['license'] for k in instala.wanted(L)}, 'next': 'tell the person the size and the licences' + (', and that `hands` changes the settings of the AI apps on this computer to connect them to Blender' if 'hands' in L else '') + '; if they say yes, call it again with agreed'}
        def go():
            try: instala.install(L, lambda f, d, n: JOB.update(now='%s %.2f of %.2f GB' % (f.get('name') or f['to'].rstrip('/').split('/')[-1], d / 1e9, n / 1e9))); equipo.paths(); JOB.update(now='everything is installed')
            except Exception as e: JOB.update(now='stopped: %s. Ask again and it goes on from there' % e)
        JOB.update(now='starting', thread=threading.Thread(target=go, daemon=True)); JOB['thread'].start()
    pc = equipo.computer(); v = pc['vram'] if pc['kind'] == 'cuda' else 0
    return {'card': pc['card'], 'video_memory_gb': pc['vram'], 'can_paint': v >= 7, 'advice': ('install `paint`' if instala.todo(['paint']) else 'everything to paint is installed: use `paint`') if v >= 7 else 'this card is too small for the image AI: make the shape with Bob and use `texture`, which needs no card', 'working_folder': M.ROOT, 'download': JOB.get('now'),
            'pieces': {k: {'what': m['what'] + ('. ' + m['ai'] if k == 'hands' else ''), 'installed': not instala.todo([k]), 'missing_gb': sizes([k])} for k, m in instala.M.items()}}


def call(name, a):
    if name == 'guide':
        if a['topic'] not in TOPICS: raise ValueError('topics: ' + ', '.join(TOPICS))
        with open(os.path.join(GUIDES, a['topic'] + '.md'), encoding='utf-8') as f: return f.read()
    if name == 'setup': return setup(a)
    if name == 'paint':
        if instala.todo(['paint']): raise ValueError('the piece `paint` is missing (%.1f GB): use `setup`' % sizes(['paint']))
    return OLD(name, a)


def answer(m, old=M.answer):
    r = old(m)
    if m.get('method') == 'initialize': r.update(serverInfo={'name': 'paintlore', 'version': instala.VERSION}, instructions='Paintlore puts realistic textures on the 3D models you make, with an image AI on this computer. You make the shape (in Blender, or here with Bob: `spec`, `build`, `picture`), export it to the working folder as .glb and call `paint`. You are also the judge: compare each photograph with your model and ask again for the wrong ones. Start with `guide` topic `paint` and with `setup`.')
    return r


M.call, M.answer = call, answer


def connect():
    p, f = sys.executable.replace('pythonw', 'python').replace('\\', '/'), HERE.replace('\\', '/') + '/paintlore.py'
    print('Claude Code:\n  claude mcp add paintlore -- "%s" -X utf8 "%s"\n\nCodex:\n  codex mcp add paintlore -- "%s" -X utf8 "%s"\n\nClaude Desktop, Cursor and others (their MCP settings):\n%s' % (p, f, p, f, json.dumps({'mcpServers': {'paintlore': {'command': p, 'args': ['-X', 'utf8', f]}}}, indent=2)))


def paint(f, what):
    """From the command line, without an AI: waits and says where it is."""
    os.environ['FORJA_ROOT'] = M.ROOT = os.path.dirname(os.path.abspath(f)); r = call('paint', {'model': os.path.basename(f), 'description': what}); r = r[0] if isinstance(r, tuple) else r; t = time.time()
    while r.get('state') == 'working': time.sleep(2); r = call('painting', {'job': r['job']})[0]; print('\r%d s, %d of 2 photos   ' % (time.time() - t, len(r.get('photos', []))), end='', flush=True)
    print('\n' + (r['glb'] if r.get('state') == 'done' else r.get('log', ''))); return r.get('state') == 'done'


def test():
    import tempfile
    T = lambda n, **a: M.answer({'method': 'tools/call', 'params': {'name': n, 'arguments': a}}); assert M.answer({'method': 'initialize', 'params': {}})['serverInfo']['name'] == 'paintlore'
    assert list(M.TOOLS)[:3] == ['guide', 'setup', 'paint'] and all(len(T('guide', topic=k)['content'][0]['text']) > 300 for k in TOPICS) and T('guide', topic='../LICENSE')['isError'] and 'paint' in instala.M
    s = json.loads(T('setup')['content'][0]['text']); assert set(s['pieces']) == set(instala.M); real, instala.todo = instala.todo, lambda L: [{'gb': 3.5, 'to': 'x/y'}]
    r = json.loads(T('setup', install=['paint'])['content'][0]['text']); assert r['to_download_gb'] == 3.5 and 'agreed' in r['next'] and not JOB   # nothing is downloaded without a yes
    assert 'use `setup`' in T('paint', model='a.glb', description='x')['content'][0]['text']; instala.todo = lambda L: []
    with tempfile.TemporaryDirectory() as t:
        M.ROOT = t; open(os.path.join(t, 'a.glb'), 'w').close(); f = os.path.join(t, 'p.py')
        with open(f, 'w') as h: h.write("import sys,os\nm,d,w=sys.argv[1:]\n[open(os.path.join(d,n),'w').write(w+os.environ['REHACE']+os.environ['NOTA']) for n in ('foto_1.png','foto_2.png','color.png','pintado_0.png','mira.png','pintado.glb')]")
        os.environ['FORJA_PAINTER'] = '"%s" "%s"' % (sys.executable.replace('\\', '/'), f.replace('\\', '/')); r = json.loads(T('paint', model='a.glb', description='A red box')['content'][0]['text']); assert r['state'] == 'working', r
        def wait(r):
            for _ in range(100):
                time.sleep(.1); q = T('painting', job=r['job'])['content']; r = json.loads(q[0]['text'])
                if r['state'] != 'working': return r, q
        r, q = wait(r); assert r['state'] == 'done' and list(r['textures']) == ['color'] and len(r['photos']) == 2 and len(q) == 3, r
        again = dict(model='a.glb', description='A red box', redo=[1, 5], note='No cap'); r = json.loads(T('paint', **again)['content'][0]['text']); assert r['state'] == 'working', r   # the connected AI is the judge
        r, q = wait(r); assert r['description'] == 'A red box' and open(r['glb']).read() == 'A red box0,4No cap'; assert T('paint', **{**again, 'redo': [9]})['isError']; assert T('paint', model='../a.glb', description='x')['isError']
    instala.todo = real; print('paintlore ok,', len(M.TOOLS), 'tools')


if __name__ == '__main__':
    A = sys.argv[1:]
    if not A: M.serve()
    elif A[0] == 'install': instala.main([a for a in A[1:] if not a.startswith('--')], '--yes' in A)
    elif A[0] == 'connect': connect()
    elif A[0] == 'paint' and len(A) > 2: sys.exit(not paint(*A[1:3]))
    elif A[0] == 'test': test()
    else: print(__doc__)
