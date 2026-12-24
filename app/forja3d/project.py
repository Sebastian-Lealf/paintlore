"""A project is a Bob script plus a small .json next to it with the materials chosen in the studio. The studio, the MCP server and the command line all go through here."""
import json, os, re, threading, time
from . import engine, glb, paint, uv

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = [os.path.join(HERE, 'materials')] + [p for p in os.environ.get('FORJA_MATERIALS', '').split(os.pathsep) if p]
NEW = 'body = box(1.2, 0.8, 0.5, z0=0) | bevel(all, 0.04, segs=3) | mat("painted_steel", color=(0.25,0.30,0.22), roughness=0.5)\n'
DEFAULTS = {'materials': {}, 'size': 2048, 'wear': .5, 'dirt': .5, 'merge': False}


def library():
    """{name: {folder, size in metres, metal...}} of every material found."""
    r = {}
    for d in LIB:
        if not os.path.isdir(d): continue
        for f in sorted(os.listdir(d)):
            if f.endswith('.json'):
                with open(os.path.join(d, f), encoding='utf-8') as h: r.update({k: {**v, 'folder': d} for k, v in json.load(h).items() if os.path.exists(os.path.join(d, k + '_color.jpg'))})
    return r


# ---- editing the script by hand from the 3D view ----
STATEMENT = re.compile(r'^([A-Za-z]\w*)\s*=(?!=)')
NUMBER = re.compile(r'^([A-Za-z]\w*)(\s*=\s*)(-?\d+(?:\.\d+)?|-?\.\d+)(\s*(?:#.*)?)$')
fmt = lambda x: ('%.5f' % x).rstrip('0').rstrip('.') if abs(x) >= 5e-6 else '0'


def statement(lines, part):
    """First and last line of `part = ...`, with its continuation lines. None if the script does not define it at top level."""
    for i, l in enumerate(lines):
        m = STATEMENT.match(l)
        if not m or m.group(1) != part: continue
        j = i; depth = 0
        while True:
            s = re.sub(r'"[^"]*"', '""', lines[j]).split('#')[0]; depth += sum(s.count(c) for c in '([') - sum(s.count(c) for c in ')]')
            k = j + 1
            while k < len(lines) and not lines[k].strip(): k += 1
            if depth > 0 and j + 1 < len(lines): j += 1; continue
            if k < len(lines) and lines[k].lstrip().startswith('|'): j = k; continue
            return i, j
    return None


def transform(script, part, move=None, rotate=None, scale=None, center=(0, 0, 0)):
    """Write a move, turn or scale of `part` as Bob operations at the end of its statement. Two moves in a row become one."""
    lines = script.split('\n'); r = statement(lines, part)
    if not r: raise ValueError('"%s" is not defined on its own line of the script, so it cannot be moved here' % part)
    i, j = r; body, _, note = lines[j].partition('#') if '#' in re.sub(r'"[^"]*"', '', lines[j]) and '"#' not in lines[j] else (lines[j], '', ''); body = body.rstrip(); op = ''
    c = ','.join(map(fmt, center))
    if move:
        m = re.search(r'\s*\|\s*move\((-?[\d.]+),\s*(-?[\d.]+),\s*(-?[\d.]+)\)$', body)
        if m: move = [a + float(b) for a, b in zip(move, m.groups())]; body = body[:m.start()]
        if any(abs(v) >= 5e-6 for v in move): op += ' | move(%s)' % ','.join(map(fmt, move))
    if rotate and any(abs(v) >= 1e-4 for v in rotate): op += ' | rot(%s, origin=(%s))' % (','.join(map(fmt, rotate)), c)
    if scale and any(abs(v - 1) >= 1e-5 for v in scale): op += ' | move(%s) | scale(%s) | move(%s)' % (','.join(fmt(-v) for v in center), ','.join(map(fmt, scale)), c)
    lines[j] = body + op + ('  #' + note if note else '')
    if not lines[j].strip(): del lines[j]
    return '\n'.join(lines)


def parameters(script):
    """Top-level numbers of the script: the studio shows one slider for each."""
    return [{'name': m.group(1), 'value': float(m.group(3)), 'line': i} for i, l in enumerate(script.split('\n')) for m in [NUMBER.match(l)] if m]


def set_parameter(script, name, value):
    lines = script.split('\n')
    for i, l in enumerate(lines):
        m = NUMBER.match(l)
        if m and m.group(1) == name: lines[i] = m.group(1) + m.group(2) + fmt(value) + m.group(4); return '\n'.join(lines)
    raise ValueError('no number called %s' % name)


class Project:
    def __init__(self, path):
        self.path = os.path.abspath(path); self.folder = os.path.dirname(self.path); self.name = os.path.splitext(os.path.basename(self.path))[0]; self.lock = threading.RLock()
        os.makedirs(self.folder, exist_ok=True); self.report = {}; self.rev = 0; self.textured = None; self.stats = {}; self.built = None
        if not os.path.exists(self.path): self.write(NEW)
        self.config = dict(DEFAULTS)
        if os.path.exists(self.conf_path):
            with open(self.conf_path, encoding='utf-8') as f: self.config.update(json.load(f))

    conf_path = property(lambda s: os.path.join(s.folder, s.name + '.forja.json'))
    raw = property(lambda s: os.path.join(s.folder, '.forja', s.name + '.glb'))
    final = property(lambda s: os.path.join(s.folder, s.name + '.glb'))

    def script(self):
        with open(self.path, encoding='utf-8') as f: return f.read()

    def write(self, text):
        t = self.path + '.new'
        with open(t, 'w', encoding='utf-8', newline='\n') as f: f.write(text)
        os.replace(t, self.path)

    def configure(self, **k):
        with self.lock:
            bad = set(k) - set(DEFAULTS)
            if bad: raise ValueError('unknown setting: ' + ', '.join(bad))
            if 'size' in k and k['size'] not in (512, 1024, 2048, 4096): raise ValueError('size must be 512, 1024, 2048 or 4096')
            self.config.update(k)
            with open(self.conf_path, 'w', encoding='utf-8') as f: json.dump(self.config, f, indent=1, ensure_ascii=False)

    def build(self, script=None):
        """Script to solid parts. On an error the last good model stays."""
        with self.lock:
            if script is not None: self.write(script)
            os.makedirs(os.path.join(self.folder, '.forja'), exist_ok=True); s = self.script(); r = engine.run(self.folder, 'eval', '--json', '--scene', '--out', '.forja/%s.new.glb' % self.name, os.path.basename(self.path)); self.report = r; self.built = s
            if r.get('ok'): os.replace(self.raw[:-4] + '.new.glb', self.raw); self.rev += 1; self.textured = None
            m = re.match(r'line (\d+)(?: col (\d+))?', str(r.get('error', '')))
            if m: r['line'] = int(m.group(1)); r['col'] = int(m.group(2) or 1)
            return r

    def texture(self):
        """UVs, baked textures and the finished GLB."""
        with self.lock:
            if not os.path.exists(self.raw) or self.built != self.script():
                r = self.build()
                if not r.get('ok'): raise ValueError(r.get('error'))
            t = time.time(); g = glb.load(self.raw); skip = {i for i, m in enumerate(g.j.get('materials', [])) if any(m.get('emissiveFactor', (0,))) or m.get('alphaMode') == 'BLEND' or 'KHR_materials_transmission' in m.get('extensions', {})}
            self.stats = uv.unwrap(g, self.config['size'], saltar=skip); self.stats['uv_seconds'] = round(time.time() - t, 1); t = time.time(); L = library()
            ims, done, used = paint.bake(g, {k: v for k, v in self.config['materials'].items() if v in L}, LIB, self.config['size'], self.config['wear'], self.config['dirt'], skip); paint.apply(g, ims, done)
            if self.config['merge']: self.stats['merged'] = paint.merge(g)
            d = g.bytes(); self.stats.update(bake_seconds=round(time.time() - t, 1), kb=len(d) // 1024, triangles=int(sum(len(g.dato(p['indices'])) // 3 for m in g.j['meshes'] for p in m['primitives'])), draw_calls=sum(len(g.j['meshes'][n['mesh']]['primitives']) for n in g.j['nodes'] if 'mesh' in n), materials=used)
            with open(self.final + '.new', 'wb') as f: f.write(d)
            os.replace(self.final + '.new', self.final); self.textured = self.rev; return self.stats

    def picture(self, camera=None, size=(960, 600), spp=64):
        """Path traced picture by Bob, from the script's camera or from (position, target, fov) in Bob's axes."""
        with self.lock:
            f = '.forja/%s.view.pipe' % self.name; s = self.script()
            if camera: p, q, fov = camera; s = re.sub(r'(?m)^\s*camera\(.*\)\s*$', '', s) + '\ncamera((%s), (%s), fov=%s)\n' % (','.join(map(fmt, p)), ','.join(map(fmt, q)), fmt(fov))
            with open(os.path.join(self.folder, f), 'w', encoding='utf-8', newline='\n') as h: h.write(s)
            r = engine.run(self.folder, 'eval', '--json', '--render', '.forja/%s.png' % self.name, '--size', '%dx%d' % size, '--spp', str(spp), f, timeout=300)
            if not r.get('ok'): raise ValueError(r.get('error'))
            return os.path.join(self.folder, '.forja', self.name + '.png')

    def material_names(self):
        return [m.get('name', '') for m in glb.load(self.raw).j.get('materials', [])] if os.path.exists(self.raw) else []
