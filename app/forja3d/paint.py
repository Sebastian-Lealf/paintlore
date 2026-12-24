"""Bake library materials onto the atlas without Blender: colour, ORM and normal map, with grime in crevices and worn edges. numpy only, no GPU."""
import io, json, os
import numpy as np
from PIL import Image
from .uv import primitivas, indices


def raster(tris, lado):
    """Which texels each UV triangle covers. Returns texel index, triangle index and barycentric weights."""
    P = tris * lado; a = np.floor(P.min(1) - .5).clip(0, lado - 1).astype(np.int64); b = np.ceil(P.max(1) - .5).clip(0, lado - 1).astype(np.int64); w = b - a + 1; n = w[:, 0] * w[:, 1]; sal = []
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; vale = np.abs(det) > 1e-9; ids = np.nonzero(vale)[0]; corte = np.searchsorted(np.cumsum(n[ids]), np.arange(0, n[ids].sum() + 4_000_000, 4_000_000)); corte = np.unique(np.append(corte, len(ids)))
    for c0, c1 in zip(corte[:-1], corte[1:]):
        t = ids[c0:c1 + 1] if c1 < len(ids) and c0 == c1 else ids[c0:c1]
        if not len(t): continue
        r = np.repeat(t, n[t]); k = np.arange(len(r)) - np.repeat(np.cumsum(n[t]) - n[t], n[t]); x = a[r, 0] + k % w[r, 0]; y = a[r, 1] + k // w[r, 0]; dx, dy = x + .5 - P[r, 0, 0], y + .5 - P[r, 0, 1]
        v = (dx * e2[r, 1] - dy * e2[r, 0]) / det[r]; u = (e1[r, 0] * dy - e1[r, 1] * dx) / det[r]; tol = .5 / np.sqrt(np.abs(det[r])) ; d = (v >= -tol) & (u >= -tol) & (u + v <= 1 + tol)   # half a texel of slack, so thin triangles are not lost
        v, u = v[d].clip(0, 1), u[d].clip(0, 1); s = np.maximum(u + v, 1); sal.append((y[d] * lado + x[d], r[d], np.stack([1 - (u + v) / s, v / s, u / s], 1).astype(np.float32)))
    return tuple(np.concatenate(z) for z in zip(*sal))


def desenfoque(v, r):
    """Box blur, three times, along the three axes."""
    for _ in range(3):
        for e in range(3): c = np.cumsum(np.pad(v, [(r + 1, r) if i == e else (0, 0) for i in range(3)]), e, dtype=np.float32); v = (np.take(c, range(2 * r + 1, c.shape[e]), e) - np.take(c, range(0, c.shape[e] - 2 * r - 1), e)) / (2 * r + 1)
    return v


def rejilla(P, F, res=224):
    """Surface samples in a voxel grid: their local density tells edges and crevices apart."""
    lo, hi = P.min(0), P.max(0); paso = max((hi - lo).max() / (res - 16), 1e-6); lo = lo - 8 * paso; dim = np.ceil((hi - lo) / paso).astype(int) + 9
    return lo, paso, dim


def huecos(P, F, pos, nor, res=224):
    """Openness of each point, 0 (deep crevice) to 1 (free): short rays through a voxel shell of the model."""
    lo, paso, dim = rejilla(P, F, res); T = P[F]; area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; rng = np.random.default_rng(1); n = np.maximum(1, np.ceil(area / (paso * paso) * 3)).astype(int); r = np.repeat(np.arange(len(F)), n); q = np.sort(rng.random((len(r), 2)), 1); S = T[r, 0] * q[:, :1] + T[r, 1] * (q[:, 1:] - q[:, :1]) + T[r, 2] * (1 - q[:, 1:])
    V = np.zeros(dim, bool); V[tuple(((S - lo) / paso).astype(int).T)] = True
    g = rng.normal(size=(24, 3)); g /= np.linalg.norm(g, axis=1, keepdims=True); libre = np.zeros(len(pos), np.float32); peso = np.zeros(len(pos), np.float32); ini = pos + nor * paso * 1.8
    for d in g:
        s = nor @ d; dd = np.where(s[:, None] < 0, -d, d); c = np.abs(s) + .05; tapa = np.zeros(len(pos), np.float32)
        for k, dist in enumerate((1.5, 3, 5, 8, 12, 17)): i = ((ini + dd * paso * dist - lo) / paso).astype(int).clip(0, dim - 1); tapa = np.maximum(tapa, V[i[:, 0], i[:, 1], i[:, 2]] * (1 - k / 7))
        libre += (1 - tapa) * c; peso += c
    return libre / peso


def bordes(P, F, N):
    """Convex, sharp edges of a mesh: segments that take the wear."""
    k = np.unique(np.round(P / max(np.ptp(P, 0).max(), 1e-9) * 1e5).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); f = k[F]; E = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]); V = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); t = np.tile(np.arange(len(F)), 3); s = np.sort(E, 1); o = np.lexsort((s[:, 1], s[:, 0])); s, t, V = s[o], t[o], V[o]
    par = np.nonzero((s[1:] == s[:-1]).all(1))[0]; a, b = t[par], t[par + 1]; c = P[F].mean(1); cx = np.einsum('ij,ij->i', N[a], c[b] - c[a]) < 0; ag = np.einsum('ij,ij->i', N[a], N[b]) < .87; ok = cx & ag
    return P[V[par[ok]]]


def cargar(D, k):
    a = lambda q, m: np.asarray(Image.open(os.path.join(D, '%s_%s.jpg' % (k, q))).convert(m), np.float32) / 255
    return {'color': a('color', 'RGB'), 'orm': a('orm', 'RGB'), 'alto': a('alto', 'L')[..., None]}


def muestra(im, u, v):
    """Bilinear, repeating."""
    h, w = im.shape[:2]; x = u * w - .5; y = v * h - .5; x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64); fx = (x - x0)[:, None].astype(np.float32); fy = (y - y0)[:, None].astype(np.float32); x1, y1 = (x0 + 1) % w, (y0 + 1) % h; x0 %= w; y0 %= h
    return (im[y0, x0] * (1 - fx) + im[y0, x1] * fx) * (1 - fy) + (im[y1, x0] * (1 - fx) + im[y1, x1] * fx) * fy


def ruido(p, semilla=3):
    """Smooth value noise with three octaves, 0 to 1."""
    r = np.random.default_rng(semilla).random((32, 32, 32), np.float32); s = 0
    for o in range(3):
        q = p * 2 ** o; i = np.floor(q).astype(np.int64); f = (q - i).astype(np.float32); f = f * f * (3 - 2 * f); c = 0
        for z in range(8): b = [(z >> e) & 1 for e in range(3)]; w = np.prod([f[:, e] if b[e] else 1 - f[:, e] for e in range(3)], 0); c = c + w * r[tuple((i[:, e] + b[e]) % 32 for e in range(3))]
        s = s + c * .5 ** o
    return s / 1.75


def rellenar(im, lleno, veces=8):
    """Grow each island a few texels, so mipmaps never show the background."""
    for _ in range(veces):
        s = np.zeros_like(im); n = np.zeros(lleno.shape, np.float32)
        for e, d in ((0, 1), (0, -1), (1, 1), (1, -1)): m = np.roll(lleno, d, e); s += np.roll(im, d, e) * m[..., None]; n += m
        q = ~lleno & (n > 0); im[q] = s[q] / n[q][:, None]; lleno = lleno | q
    return im


def lineal(c): return np.where(c <= .04045, c / 12.92, ((np.maximum(c, 0) + .055) / 1.055) ** 2.4)
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def bake(g, assign=None, library=None, lado=2048, wear=.5, dirt=.5, saltar=()):
    """`assign`: {material name in the GLB: library material}. Without one, the flat colour is kept, with wear and grime on top."""
    asignar, uso, suciedad = assign or {}, wear, dirt; info = {}
    for D in library or []:
        for f in sorted(os.listdir(D)):
            if f.endswith('.json'): info.update({k: (D, v) for k, v in json.load(open(os.path.join(D, f), encoding='utf-8')).items()})
    mats = g.j.get('materials', []); L = [(m, k, W) for m, k, W in primitivas(g) if 'TEXCOORD_0' in g.j['meshes'][m]['primitives'][k]['attributes'] and g.j['meshes'][m]['primitives'][k].get('material') not in saltar]
    if not L: raise ValueError('nothing to bake: run the UV step first')
    X, NN, U, F, MT, base = [], [], [], [], [], 0
    for m, k, W in L:
        p = g.j['meshes'][m]['primitives'][k]; x = g.dato(p['attributes']['POSITION']) @ W[:3, :3].T + W[:3, 3]; f = indices(g, p).astype(np.int64); q = x[f]; fn = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-20)
        if 'NORMAL' in p['attributes']: n = g.dato(p['attributes']['NORMAL']).astype(float) @ np.linalg.inv(W[:3, :3])
        else: n = np.zeros_like(x); [np.add.at(n, f[:, e], fn) for e in range(3)]; p['attributes']['NORMAL'] = g.pon(((n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)) @ W[:3, :3]).astype(np.float32))
        X.append(x); NN.append(n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)); U.append(g.dato(p['attributes']['TEXCOORD_0'])); F.append(f + base); MT.append(np.full(len(f), p.get('material', -1))); base += len(x)
    P, N, UV, F, MT = map(np.concatenate, (X, NN, U, F, MT)); tx, tr, w = raster(UV[F], lado); _, prim = np.unique(tx, return_index=True); tx, tr, w = tx[prim], tr[prim], w[prim]
    pos = np.einsum('ij,ijk->ik', w, P[F[tr]]); nor = np.einsum('ij,ijk->ik', w, N[F[tr]]); nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-12); tam = np.ptp(P, 0).max()
    # tangent frame per triangle, averaged per vertex
    q, u = P[F], UV[F]; e1, e2, d1, d2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0], u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; det = np.where(np.abs(det) < 1e-14, 1e-14, det)[:, None]; tan = (e1 * d2[:, 1:] - e2 * d1[:, 1:]) / det; signo = np.sign(det[:, 0]); VT = np.zeros_like(P); tan /= np.maximum(np.linalg.norm(tan, axis=1, keepdims=True), 1e-20); VS = np.zeros(len(P))
    for e in range(3): np.add.at(VT, F[:, e], tan); np.add.at(VS, F[:, e], signo)
    VT -= N * np.einsum('ij,ij->i', VT, N)[:, None]; VT /= np.maximum(np.linalg.norm(VT, axis=1, keepdims=True), 1e-20); VS = np.where(VS < 0, -1., 1.); T = np.einsum('ij,ijk->ik', w, VT[F[tr]]); T -= nor * np.einsum('ij,ij->i', T, nor)[:, None]; T /= np.maximum(np.linalg.norm(T, axis=1, keepdims=True), 1e-20)
    # glTF: V grows downwards, so the bitangent on the picture is cross(N, T) * sign with sign for +V down
    S = -VS[F[tr, 0]]; Bt = np.cross(nor, T) * S[:, None]
    # crevices are smooth: a quarter of the texels is enough
    red = np.arange(0, len(tx), 6 if len(tx) > 600_000 else 1); ab = huecos(P, F, pos[red], nor[red]); libre = np.interp(np.arange(len(tx)), red, ab).astype(np.float32)
    z = ruido(pos / tam * 14); z2 = ruido(pos / tam * 60, 9)
    col = np.zeros((len(tx), 3), np.float32); rug = np.zeros(len(tx), np.float32); met = np.zeros(len(tx), np.float32); nn = nor.copy(); usados = {}
    for m in np.unique(MT):
        s = np.nonzero(MT[tr] == m)[0]
        if not len(s): continue
        M = mats[m] if m >= 0 else {}; nombre = M.get('name', ''); pbr = M.get('pbrMetallicRoughness', {}); k = asignar.get(nombre)
        if k in info:
            D, c = info[k]; im = cargar(D, k); esc = c.get('m', 1.) ; pes = np.abs(nor[s]) ** 6; pes /= pes.sum(1, keepdims=True); C = 0; O = 0; gr = np.zeros((len(s), 3)); usados[nombre] = k
            for e, (a, b) in enumerate(((2, 1), (0, 2), (0, 1))):
                uu, vv = pos[s, a] / esc, -pos[s, b] / esc; q = pes[:, e:e + 1].astype(np.float32); C = C + lineal(muestra(im['color'], uu, vv)) * q; O = O + muestra(im['orm'], uu, vv) * q; h = 1 / im['alto'].shape[0]; al = lambda x, y: muestra(im['alto'], x, y)[:, 0]
                gr[:, a] += (al(uu + h, vv) - al(uu - h, vv)) * q[:, 0]; gr[:, b] -= (al(uu, vv + h) - al(uu, vv - h)) * q[:, 0]
            gr -= nor[s] * np.einsum('ij,ij->i', gr, nor[s])[:, None]; n = nor[s] - gr * c.get('n', .3) * 2.2; nn[s] = n / np.linalg.norm(n, axis=1, keepdims=True); col[s] = C; rug[s] = O[:, 1]; met[s] = c.get('met', 0)
            occ = O[:, 0]
        else:
            col[s] = np.asarray(pbr.get('baseColorFactor', (1, 1, 1, 1))[:3]) * (.88 + .24 * z[s, None]); met[s] = pbr.get('metallicFactor', 1); rug[s] = np.clip(pbr.get('roughnessFactor', 1) + (z2[s] - .5) * .22, .04, 1); occ = 1
        col[s] *= np.asarray(occ).reshape(-1, 1) if np.ndim(occ) else 1
    # worn edges: distance from each texel to the sharp convex edges around it
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-20); gasto = np.zeros(len(tx), np.float32)
    if uso > 0:
        E = bordes(P, F, fn); ancho = tam * .0045
        if len(E):
            lar = np.linalg.norm(E[:, 1] - E[:, 0], axis=1); n = np.minimum(np.ceil(lar / (ancho * .6)), 400).astype(int) + 1; r = np.repeat(np.arange(len(E)), n); t = (np.arange(len(r)) - np.repeat(np.cumsum(n) - n, n)) / np.maximum(n[r] - 1, 1); Q = E[r, 0] + (E[r, 1] - E[r, 0]) * t[:, None]
            lo = P.min(0) - ancho * 2; dim = (np.ptp(P, 0) / ancho).astype(np.int64) + 5; clave = lambda p: (lambda i: (i[:, 0] * dim[1] + i[:, 1]) * dim[2] + i[:, 2])(((p - lo) / ancho).astype(np.int64)); kk = clave(Q); o = np.argsort(kk); kk, Q = kk[o], Q[o]; mejor = np.full(len(tx), 9., np.float32)
            for dx in range(-1, 2):
                for dy in range(-1, 2):
                    for dz in range(-1, 2):
                        c = clave(pos + np.array([dx, dy, dz]) * ancho); i = np.searchsorted(kk, c); hay = np.nonzero((i < len(kk)) & (kk[np.minimum(i, len(kk) - 1)] == c))[0]; i = i[hay]
                        for paso in range(3): j = np.minimum(i + paso, len(kk) - 1); vale = kk[j] == c[hay]; dd = np.linalg.norm(Q[j] - pos[hay], axis=1) / ancho; mejor[hay] = np.where(vale, np.minimum(mejor[hay], dd), mejor[hay])
            gasto = np.clip((1 - mejor) * 1.3 - (1 - z2) * 1.1 + .15 * uso, 0, 1) * np.clip(uso * 1.6, 0, 1) * np.clip(z * 1.8 - .3, 0, 1)
    pint = met < .5; claro = np.where(pint[:, None], np.array([.42, .41, .39]), np.minimum(col * 1.5 + .06, 1)); g1 = gasto[:, None]; col = col * (1 - g1) + claro * g1; met = np.where(pint, np.maximum(met, (gasto > .45) * 1.), met); rug = rug * (1 - gasto) + .38 * gasto
    mugre = np.clip((1 - libre) * 1.6 - .25 + (z - .5) * .5, 0, 1) * suciedad; col = col * (1 - mugre[:, None] * .75) + np.array([.055, .045, .034]) * mugre[:, None] * .75; rug = np.clip(rug + mugre * .3, .04, 1); met = met * (1 - mugre * .7)
    tn = np.stack([np.einsum('ij,ij->i', nn, T), np.einsum('ij,ij->i', nn, -Bt), np.einsum('ij,ij->i', nn, nor)], 1); tn /= np.linalg.norm(tn, axis=1, keepdims=True)
    lleno = np.zeros(lado * lado, bool); lleno[tx] = True; lleno = lleno.reshape(lado, lado)
    def hoja(v, fondo): im = np.empty((lado * lado, 3), np.float32); im[:] = fondo; im[tx] = v; return Image.fromarray((np.clip(rellenar(im.reshape(lado, lado, 3), lleno), 0, 1) * 255 + .5).astype(np.uint8))
    ims = {'color': hoja(srgb(col), srgb(col.mean(0))), 'orm': hoja(np.stack([np.clip(.25 + .75 * libre, 0, 1), rug, met], 1), (1, .6, 0)), 'normal': hoja(tn * .5 + .5, (.5, .5, 1))}
    i = 0; vt4 = np.concatenate([VT, -VS[:, None] * -1], 1)
    for m, k, W in L:
        p = g.j['meshes'][m]['primitives'][k]; n = len(g.dato(p['attributes']['POSITION'])); t = vt4[i:i + n].copy(); t3 = t[:, :3] @ np.linalg.inv(W[:3, :3]).T; t[:, :3] = t3 / np.maximum(np.linalg.norm(t3, axis=1, keepdims=True), 1e-20); p['attributes']['TANGENT'] = g.pon(t.astype(np.float32)); i += n
    return ims, L, usados


def apply(g, ims, L, calidad=92):
    """One shared material for everything baked."""
    t = {}
    for k, im in ims.items(): b = io.BytesIO(); im.save(b, 'PNG' if k == 'normal' else 'JPEG', **({} if k == 'normal' else {'quality': calidad, 'subsampling': 0})); t[k] = g.imagen(b.getvalue(), 'image/png' if k == 'normal' else 'image/jpeg', k)
    g.j['materials'].append({'name': 'forja', 'pbrMetallicRoughness': {'baseColorTexture': {'index': t['color']}, 'metallicRoughnessTexture': {'index': t['orm']}}, 'occlusionTexture': {'index': t['orm']}, 'normalTexture': {'index': t['normal']}})
    for m, k, _ in L: g.j['meshes'][m]['primitives'][k]['material'] = len(g.j['materials']) - 1


def merge(g):
    """Join the parts that never move by themselves: same parent, same material, no children, no clip or skin. A hinge or a turret keeps its node. Returns how many parts were joined."""
    J = g.j; quietos = {c['target'].get('node') for a in J.get('animations', []) for c in a['channels']}; _, P = g.matrices(); grupos = {}; escena = J['scenes'][J.get('scene', 0)]
    for i, n in enumerate(J['nodes']):
        if 'mesh' not in n or n.get('children') or 'skin' in n or i in quietos or any(k in n for k in ('translation', 'rotation', 'scale', 'matrix')): continue
        for p in J['meshes'][n['mesh']]['primitives']:
            if 'targets' not in p and 'indices' in p: grupos.setdefault((P[i], p.get('material')), []).append((i, p))
    juntos = {}
    for (padre, mat), L in grupos.items():
        if len(L) < 2: continue
        llaves = set.intersection(*(set(p['attributes']) for _, p in L)); base = np.cumsum([0] + [len(g.dato(p['attributes']['POSITION'])) for _, p in L]); ix = np.concatenate([g.dato(p['indices'])[:, 0].astype(np.uint32) + b for (_, p), b in zip(L, base)])
        q = {'attributes': {a: g.pon(np.concatenate([g.dato(p['attributes'][a]) for _, p in L]), g.a[L[0][1]['attributes'][a]][2], g.a[L[0][1]['attributes'][a]][1]) for a in sorted(llaves)}, 'indices': g.pon(ix.astype(np.uint16) if base[-1] < 65535 else ix)}
        if mat is not None: q['material'] = mat
        juntos.setdefault(padre, []).append((q, [i for i, _ in L], [id(p) for _, p in L]))
    fuera = {k for v in juntos.values() for _, _, ids in v for k in ids}; n0 = 0
    usos = {}
    for n in J['nodes']:
        if 'mesh' in n: usos[n['mesh']] = usos.get(n['mesh'], 0) + 1
    if any(usos[n['mesh']] > 1 for v in juntos.values() for _, nodos, _ in v for n in (J['nodes'][i] for i in nodos)): fuera = set(); return 0   # shortcut: scenes with instanced parts are left as they are; split them per node when someone needs it
    for padre, v in juntos.items():
        nombre = (J['nodes'][padre].get('name') if padre >= 0 else 'model') + '_mesh'; J['meshes'].append({'name': nombre, 'primitives': [q for q, _, _ in v]}); partes = sorted({J['nodes'][i].get('name', '') for _, nodos, _ in v for i in nodos}); J['nodes'].append({'name': nombre, 'mesh': len(J['meshes']) - 1, 'extras': {'parts': partes}}); n0 += len(partes)
        (J['nodes'][padre].setdefault('children', []) if padre >= 0 else escena['nodes']).append(len(J['nodes']) - 1)
    for m in J['meshes']: m['primitives'] = [p for p in m['primitives'] if id(p) not in fuera]
    # drop the empty meshes and their nodes, then renumber
    vivos = [i for i, m in enumerate(J['meshes']) if m['primitives']]; mm = {a: b for b, a in enumerate(vivos)}; quita = {i for i, n in enumerate(J['nodes']) if 'mesh' in n and n['mesh'] not in mm}; nv = [i for i in range(len(J['nodes'])) if i not in quita]; nn = {a: b for b, a in enumerate(nv)}
    J['meshes'] = [J['meshes'][i] for i in vivos]; J['nodes'] = [J['nodes'][i] for i in nv]
    for n in J['nodes']:
        if 'mesh' in n: n['mesh'] = mm[n['mesh']]
        if 'children' in n:
            n['children'] = [nn[c] for c in n['children'] if c in nn]
            if not n['children']: del n['children']
    for s in J['scenes']: s['nodes'] = [nn[c] for c in s.get('nodes', []) if c in nn]
    for s in J.get('skins', []):
        s['joints'] = [nn[c] for c in s['joints']]
        if 'skeleton' in s: s['skeleton'] = nn[s['skeleton']]
    for a in J.get('animations', []):
        for c in a['channels']:
            if 'node' in c['target']: c['target']['node'] = nn[c['target']['node']]
    return n0
