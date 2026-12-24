"""The studio's actions for an AI, over MCP stdio (JSON-RPC, one message per line). No dependencies. Bob's own server can run next to it."""
import base64, hashlib, json, os, shlex, subprocess, sys, time
from . import engine, project as P

ROOT = os.path.abspath(os.environ.get('FORJA_ROOT', os.getcwd())); PROJECTS = {}; JOBS = {}
S = lambda d, **k: {'type': 'string', 'description': d, **k}
V = lambda d: {'type': 'array', 'items': {'type': 'number'}, 'minItems': 3, 'maxItems': 3, 'description': d}
FILE = S('Bob script inside the working folder, e.g. crate/crate.pipe. It is created if missing.')
TOOLS = {
    'spec': ('Bob language reference. Call it without a topic first: solids, profiles and the other topics that exist.', {'topic': S('materials, scene, anim, rig or all')}, []),
    'read': ('The script, its numbers, the parts with size and state, the materials and the last figures.', {'file': FILE}, ['file']),
    'build': ('Save a script and build it. Returns each part or the error with its line. The open studio follows along.', {'file': FILE, 'script': S('The whole script. Omit it to rebuild the saved one.')}, ['file']),
    'transform': ('Move, turn or scale one part. The change is written in the script as Bob operations.', {'file': FILE, 'part': S('Name of the part'), 'move': V('metres'), 'rotate': V('degrees around x, y, z'), 'scale': V('factors'), 'center': V('Point to turn or scale around; the middle of the part if omitted')}, ['file', 'part']),
    'parameter': ('Change one top-level number of the script, such as height = 0.4.', {'file': FILE, 'name': S('Name of the number'), 'value': {'type': 'number'}}, ['file', 'name', 'value']),
    'materials': ('Library textures, with the size in metres they cover.', {}, []),
    'texture': ('Open UVs, paint colour, roughness, metal and relief, and write the finished GLB next to the script. No GPU and no Blender.', {'file': FILE, 'materials': {'type': 'object', 'additionalProperties': {'type': 'string'}, 'description': 'material of the script -> library texture. Materials left out keep their flat colour, with wear and grime.'}, 'size': {'type': 'integer', 'enum': [512, 1024, 2048, 4096]}, 'wear': {'type': 'number', 'minimum': 0, 'maximum': 1}, 'dirt': {'type': 'number', 'minimum': 0, 'maximum': 1}, 'merge': {'type': 'boolean', 'description': 'Join parts that never move, for fewer draw calls'}}, ['file']),
    'picture': ('Path traced picture by Bob (flat colours, no baked textures), from the script camera or from the one given.', {'file': FILE, 'position': V('camera, Z up'), 'target': V('point it looks at'), 'fov': {'type': 'number'}}, ['file']),
    'paint': ('Realistic textures by a local image AI for a finished model made anywhere: exported from Blender or made with Bob. It looks at the model from 8 sides, makes photographs of it and lays them on the surface. Every part keeps its name, pivot and shape; it gets new UVs, colour, roughness/metal and relief. Takes minutes: it answers at once, then ask with `painting`.', {'model': S('.glb, .fbx or .obj inside the working folder, or a Bob .pipe already built'), 'description': S('One or two sentences in English: what it is, materials, colours, age, dirt. Name only parts the model has.'),
               'redo': {'type': 'array', 'items': {'type': 'integer', 'minimum': 1, 'maximum': 8}, 'description': 'After looking at the comparison of `painting`: the views whose photograph is wrong. Same model and description as before'}, 'note': S('With redo: what must be seen there, in English. "The middle of the body is one plain red surface". Never name the part that should not be there'), 'strict': {'type': 'boolean', 'description': 'With redo, if it was still wrong: the image AI sees only the model, without the sample of the other photographs, so there is nothing else to copy'}}, ['model', 'description']),
    'live': ('A page on this computer where the person turns the model in 3D and sees every phase as it happens: each version of the shape, the photographs, the textures and the comparison. It opens by itself. Call it once, before the first shape, unless they do not want it.', {}, []),
    'painting': ('How the painting goes. When it is done: the path of the textured GLB, ready to import, a picture of it, and the comparison of your model with each photograph. You are the judge: look for parts that the model does not have, and use `redo` of `paint`.', {'job': S('The job that `paint` answered')}, ['job']),
}


def project(file):
    f = os.path.realpath(os.path.join(ROOT, file))
    if os.path.commonpath([os.path.realpath(ROOT), f]) != os.path.realpath(ROOT) or not f.endswith('.pipe'): raise ValueError('use a .pipe file inside %s' % ROOT)
    return PROJECTS.setdefault(f, None) or PROJECTS.__setitem__(f, P.Project(f)) or PROJECTS[f]


def inside(file):
    f = os.path.realpath(os.path.join(ROOT, file))
    if os.path.commonpath([os.path.realpath(ROOT), f]) != os.path.realpath(ROOT): raise ValueError('use a file inside %s' % ROOT)
    return f


def paint(model, what, redo=(), note='', strict=False):
    """FORJA_PAINTER is called as: painter <model> <folder> <description>. It leaves pintado.glb and pintado_0.png in the folder."""
    if not os.environ.get('FORJA_PAINTER'): raise ValueError('the image AI is not installed: set FORJA_PAINTER. `texture` works without it')
    f = project(model).raw if model.endswith('.pipe') else inside(model)
    if os.path.splitext(f)[1].lower() not in ('.glb', '.fbx', '.obj') or not os.path.isfile(f): raise ValueError('there is no .glb, .fbx, .obj or built .pipe called %s' % model)
    with open(f, 'rb') as h: k = hashlib.sha256(h.read() + what.encode()).hexdigest()[:8]
    job = os.path.relpath(os.path.join(os.path.dirname(inside(model)), os.path.splitext(os.path.basename(model))[0] + '_painted', k), os.path.realpath(ROOT)).replace('\\', '/'); D = inside(job)   # the same request finds what it already did
    if job in JOBS and JOBS[job][0].poll() is None or os.path.exists(os.path.join(D, 'pintado.glb')) and not redo: return painting(job)[0]
    if redo and (len(photos(D)) < 2 or not all(v in range(1, 9) for v in redo)): raise ValueError('redo is for views 1 to 8 of a painting that is already done, with the same model and description')
    env = {**os.environ, 'REHACE': ','.join(str(v - 1) for v in redo), 'NOTA': note, 'ESTRICTO': '1' if strict else ''}
    os.makedirs(D, exist_ok=True)
    with open(os.path.join(D, 'words.txt'), 'w', encoding='utf-8') as h: h.write(what)   # `redo` needs the same words
    with open(os.path.join(D, 'log.txt'), 'wb') as h: JOBS[job] = subprocess.Popen(shlex.split(os.environ['FORJA_PAINTER']) + [f.replace('\\', '/'), D.replace('\\', '/'), what], stdin=subprocess.DEVNULL, stdout=h, stderr=subprocess.STDOUT, env=env, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)), time.time()
    return {'job': job, 'state': 'working', 'next': 'call painting in about a minute'}


def photos(D): return [x for n in (1, 2) if os.path.exists(x := os.path.join(D, 'foto_%d.png' % n))]


def painting(job):
    D = inside(job); g, p = os.path.join(D, 'pintado.glb'), os.path.join(D, 'pintado_0.png')
    if os.path.exists(g) and os.path.exists(p) and not (job in JOBS and JOBS[job][0].poll() is None):
        im = [open(x, 'rb').read() for x in (p, os.path.join(D, 'mira.png')) if os.path.exists(x)]
        return {'job': job, 'state': 'done', 'glb': g, 'textures': {k: x for k in ('color', 'orm', 'normal') if os.path.exists(x := os.path.join(D, k + '.png'))}, 'photos': photos(D), 'description': open(q, encoding='utf-8').read() if os.path.exists(q := os.path.join(D, 'words.txt')) else '', 'next': 'compare each model with its photograph in the second picture. A part that the model does not have, or another side of the object, is wrong: `paint` again with the same words and `redo`. If all are right, it is finished'}, im
    if job in JOBS and JOBS[job][0].poll() is None: return {'job': job, 'state': 'working', 'seconds': round(time.time() - JOBS[job][1]), 'photos': photos(D)}, None
    if not os.path.isdir(D): raise ValueError('there is no job called %s' % job)
    with open(os.path.join(D, 'log.txt'), encoding='utf-8', errors='replace') as f: return {'job': job, 'ok': False, 'state': 'stopped', 'log': f.read()[-800:], 'next': 'call paint again with the same words: finished steps are kept'}, None


def call(name, a):
    if name == 'live':
        from . import live; return {'link': live.start(lambda: ROOT), 'next': 'give the person the link. It follows the newest .glb of the working folder: Bob writes it there; from Blender, export it there after every important change'}
    if name == 'paint': return paint(a['model'], a['description'], a.get('redo') or (), a.get('note', ''), a.get('strict', False))
    if name == 'painting': return painting(a['job'])
    if name == 'spec':
        r = engine.run(ROOT, 'spec', *([a['topic']] if a.get('topic', '').replace('_', '').isalnum() else [])); return r.get('text') or r.get('error')
    if name == 'materials': return {k: v.get('m', 1) for k, v in P.library().items()}
    p = project(a['file'])
    if name == 'read': return {'script': p.script(), 'numbers': P.parameters(p.script()), 'parts': p.report.get('parts') or p.build().get('parts'), 'settings': p.config, 'figures': p.stats}
    if name == 'build': return p.build(a.get('script'))
    if name == 'parameter': return p.build(P.set_parameter(p.script(), a['name'], float(a['value'])))
    if name == 'transform':
        c = a.get('center')
        if not c:
            b = (p.report.get('parts') or p.build().get('parts') or {}).get(a['part'])
            if not b: raise ValueError('no part called %s' % a['part'])
            c = [(x + y) / 2 for x, y in zip(b['bbox_min'], b['bbox_max'])]
        return p.build(P.transform(p.script(), a['part'], a.get('move'), a.get('rotate'), a.get('scale'), c))
    if name == 'texture':
        k = {x: a[x] for x in ('size', 'wear', 'dirt', 'merge') if x in a}
        if 'materials' in a:
            bad = set(a['materials'].values()) - set(P.library())
            if bad: raise ValueError('not in the library: ' + ', '.join(sorted(bad)))
            k['materials'] = a['materials']
        p.configure(**k); return {**p.texture(), 'glb': p.final}
    if name == 'picture':
        with open(p.picture((a['position'], a.get('target', (0, 0, 0)), a.get('fov', 38)) if a.get('position') else None), 'rb') as f: return f.read()
    raise ValueError('unknown tool')


def answer(m):
    q = m.get('method')
    if q == 'initialize': return {'protocolVersion': m.get('params', {}).get('protocolVersion', '2025-06-18'), 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'forja3d', 'version': '0.1.0'}, 'instructions': 'Make 3D objects with Bob: spec, then build until every part is a closed solid, picture to look at it, then texture for the finished GLB. For a model from Blender or elsewhere: export it to the working folder, paint, painting until it is done, then import the GLB it gives.'}
    if q == 'ping': return {}
    if q == 'tools/list': return {'tools': [{'name': k, 'description': d, 'inputSchema': {'type': 'object', 'properties': p, 'required': r}} for k, (d, p, r) in TOOLS.items()]}
    if q == 'tools/call':
        try: r = call(m['params']['name'], m['params'].get('arguments') or {})
        except KeyError as e: return {'content': [{'type': 'text', 'text': 'missing: %s' % e}], 'isError': True}
        except Exception as e: return {'content': [{'type': 'text', 'text': str(e)}], 'isError': True}
        r, im = r if isinstance(r, tuple) else (None, r) if isinstance(r, bytes) else (r, None); im = [{'type': 'image', 'data': base64.b64encode(x).decode(), 'mimeType': 'image/png'} for x in (im if isinstance(im, list) else [im] if im else [])]
        if r is None: return {'content': im}
        return {'content': [{'type': 'text', 'text': r if isinstance(r, str) else json.dumps(r, ensure_ascii=False)}] + im, 'isError': isinstance(r, dict) and r.get('ok') is False}
    raise LookupError(q)


def serve():
    e, s = sys.stdin.buffer, sys.stdout.buffer
    for l in e:
        try: m = json.loads(l)
        except ValueError: continue
        if not isinstance(m, dict) or 'id' not in m: continue   # notifications need no answer
        try: r = {'result': answer(m)}
        except LookupError: r = {'error': {'code': -32601, 'message': 'unknown method'}}
        s.write(json.dumps({'jsonrpc': '2.0', 'id': m['id'], **r}, ensure_ascii=False).encode() + b'\n'); s.flush()
