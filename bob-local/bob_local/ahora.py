"""Which AI is working right now, so that the window can show it. In any script: import ahora; ahora.di('wan', 'shot 2', folder)
Only a note on disk: if it cannot be written, the work goes on the same. py ahora.py test"""
import atexit, json, os, time
FILE = os.environ.get('FORJA_NOW') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'salida', 'ahora.json')


def read():
    try:
        with open(FILE, encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {}


def write(s):
    try:
        t = '%s.%d' % (FILE, os.getpid())
        with open(t, 'w', encoding='utf-8') as f: json.dump(s, f, ensure_ascii=False)
        os.replace(t, FILE)
    except OSError: pass


def job(d):
    """The project a folder belongs to: the closest request above it, or else the closest story or script."""
    d = os.path.abspath(d); up = [d]
    while os.path.dirname(up[-1]) != up[-1]: up.append(os.path.dirname(up[-1]))
    for names in (('encargo.json',), ('historia.json', 'guion.json')):
        for x in up:
            if any(os.path.exists(os.path.join(x, n)) for n in names): return x.replace('\\', '/')
    return d.replace('\\', '/')


def shot(path):
    """What is being made, from its path: '#2' for shot 2, or the name of the object."""
    p = os.path.abspath(path).replace('\\', '/').split('/'); return '#' + p[p.index('tomas') + 1] if 'tomas' in p[:-1] else os.path.splitext(p[-1])[0].replace('_foto', '')


def di(step, what='', folder='.', count=None):
    """step: llm, flux, trellis, skin, blender, photo, wan, vace, esrgan, bob. count: [pattern of files, how many there will be]"""
    fin(); s = read(); j = job(folder); write({'job': j, 'step': step, 'what': str(what)[:80], 't': time.time(), 'pid': os.getpid(), 'count': count, 'done': s.get('done', [])[-60:] if s.get('job') == j else []})


def fin():
    s = read()
    if s.get('pid') != os.getpid() or 'end' in s: return
    s['end'] = time.time(); d = s['done']; n = round(s['end'] - s['t'])
    if d and d[-1][:2] == [s['step'], s['what']]: d[-1][2] += n
    else: d.append([s['step'], s['what'], n])
    write(s)


atexit.register(fin)

if __name__ == '__main__':
    import sys, tempfile
    with tempfile.TemporaryDirectory() as t:
        FILE = os.path.join(t, 'now.json'); os.makedirs(t + '/film/hero'); open(t + '/film/guion.json', 'w').close()
        di('flux', 'bus', t + '/film/hero'); assert read()['job'].endswith('/film') and 'end' not in read(); di('wan', 'shot 1', t + '/film'); s = read(); assert s['step'] == 'wan' and s['done'][0][:2] == ['flux', 'bus']; fin(); assert len(read()['done']) == 2
        di('llm', '', t); assert read()['done'] == [], 'another project starts clean'; fin()
    assert shot('x/tomas/2/fiel/50.png') == '#2' and shot('x/objetos/bus_foto.png') == 'bus'; print('ahora ok')
