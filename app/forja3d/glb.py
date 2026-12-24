"""Read and write GLB files as plain Python + numpy. Everything Bob writes survives a round trip: nodes, pivots, clips, skins, lights, extras."""
import json, struct
import numpy as np

TIPO = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
N = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
CODIGO = {np.dtype(v): k for k, v in TIPO.items()}


class Glb:
    def __init__(self, datos):
        if datos[:4] != b'glTF': raise ValueError('not a GLB file')
        n, _ = struct.unpack_from('<II', datos, 12); self.j = json.loads(datos[20:20 + n]); q = 20 + n; b = memoryview(b'')
        if q + 8 <= len(datos): m, _ = struct.unpack_from('<II', datos, q); b = memoryview(datos)[q + 8:q + 8 + m]
        v = self.j.get('bufferViews', []); trozo = lambda i: b[v[i].get('byteOffset', 0):v[i].get('byteOffset', 0) + v[i]['byteLength']]
        self.a = []
        for a in self.j.get('accessors', []):
            if 'sparse' in a: raise ValueError('sparse accessors are not supported')
            t = np.dtype(TIPO[a['componentType']]); k = N[a['type']]
            if 'bufferView' not in a: self.a.append((np.zeros((a['count'], k), t), a.get('normalized', False), a['type'])); continue
            w = v[a['bufferView']]; o = a.get('byteOffset', 0); paso = w.get('byteStride') or t.itemsize * k; d = trozo(a['bufferView'])
            self.a.append((np.ndarray((a['count'], k), t, d, o, (paso, t.itemsize)).copy(), a.get('normalized', False), a['type']))
        self.im = [(bytes(trozo(i['bufferView'])), i.get('mimeType', 'image/png')) if 'bufferView' in i else None for i in self.j.get('images', [])]

    def dato(self, i): return self.a[i][0]

    def pon(self, x, tipo=None, normalizado=False):
        x = np.asarray(x); x = x[:, None] if x.ndim == 1 else x; tipo = tipo or {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4', 16: 'MAT4'}[x.shape[1]]
        self.a.append((x, normalizado, tipo)); return len(self.a) - 1

    def imagen(self, datos, mime, nombre):
        self.im.append((datos, mime)); self.j.setdefault('images', []).append({'name': nombre}); self.j.setdefault('textures', []).append({'source': len(self.im) - 1}); return len(self.j['textures']) - 1

    def matrices(self):
        """World matrix of every node, and its parent (-1 for roots)."""
        J = self.j['nodes']; M = [None] * len(J); P = [-1] * len(J)
        for i, n in enumerate(J):
            for h in n.get('children', []): P[h] = i
        def local(n):
            if 'matrix' in n: return np.array(n['matrix'], float).reshape(4, 4).T
            m = np.eye(4); x, y, z, w = n.get('rotation', (0, 0, 0, 1)); s = n.get('scale', (1, 1, 1))
            m[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * s
            m[:3, 3] = n.get('translation', (0, 0, 0)); return m
        def mundo(i):
            if M[i] is None: M[i] = local(J[i]) if P[i] < 0 else mundo(P[i]) @ local(J[i])
            return M[i]
        return [mundo(i) for i in range(len(J))], P

    def bytes(self):
        """Pack only what is still referenced."""
        j = json.loads(json.dumps(self.j)); B = bytearray(); V = []; A = []; mapa = {}
        def vista(d, destino=None):
            while len(B) % 4: B.append(0)
            V.append({'buffer': 0, 'byteOffset': len(B), 'byteLength': len(d), **({'target': destino} if destino else {})}); B.extend(d); return len(V) - 1
        def acc(i, destino=None, limites=False):
            if i in mapa: return mapa[i]
            x, nor, t = self.a[i]; x = np.ascontiguousarray(x); fila = x.dtype.itemsize * x.shape[1]
            if destino == 34962 and fila % 4:   # vertex attributes must start on 4 bytes
                rell = 4 - fila % 4; y = np.zeros((len(x), fila + rell), np.uint8); y[:, :fila] = np.frombuffer(x.tobytes(), np.uint8).reshape(len(x), fila); v = vista(y.tobytes(), destino); V[v]['byteStride'] = fila + rell
            else: v = vista(x.tobytes(), destino)
            e = {'bufferView': v, 'componentType': CODIGO[x.dtype], 'count': len(x), 'type': t}
            if nor: e['normalized'] = True
            if limites and len(x): e['min'] = x.min(0).tolist(); e['max'] = x.max(0).tolist()
            A.append(e); mapa[i] = len(A) - 1; return mapa[i]
        for m in j.get('meshes', []):
            for p in m['primitives']:
                p['attributes'] = {k: acc(i, 34962, k == 'POSITION') for k, i in p['attributes'].items()}
                if 'indices' in p: p['indices'] = acc(p['indices'], 34963)
                for t in p.get('targets', []): t.update({k: acc(i, 34962, k == 'POSITION') for k, i in t.items()})
        for s in j.get('skins', []):
            if 'inverseBindMatrices' in s: s['inverseBindMatrices'] = acc(s['inverseBindMatrices'])
        for c in j.get('animations', []):
            for s in c['samplers']: s['input'] = acc(s['input'], None, True); s['output'] = acc(s['output'])
        for i, x in enumerate(self.im):
            if x: j['images'][i] = {**{k: v for k, v in j['images'][i].items() if k == 'name'}, 'bufferView': vista(x[0]), 'mimeType': x[1]}
        while len(B) % 4: B.append(0)
        for k, x in (('accessors', A), ('bufferViews', V), ('buffers', [{'byteLength': len(B)}] if B else [])):
            if x: j[k] = x
            else: j.pop(k, None)
        t = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode(); t += b' ' * (-len(t) % 4)
        return struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(t) + (8 + len(B) if B else 0)) + struct.pack('<I4s', len(t), b'JSON') + t + (struct.pack('<I4s', len(B), b'BIN\0') + bytes(B) if B else b'')


def load(ruta):
    with open(ruta, 'rb') as f: return Glb(f.read())
