"""UV unwrapping for Bob's GLBs: one shared atlas, no overlaps, even texel density. Node names, pivots, clips and skins are kept."""
import numpy as np, xatlas


def primitivas(g):
    """Every triangle primitive with the first node that shows it: (mesh, primitive index, node matrix)."""
    M, _ = g.matrices(); visto = {}
    for i, n in enumerate(g.j.get('nodes', [])):
        if 'mesh' in n: visto.setdefault(n['mesh'], i)
    return [(m, k, M[i]) for m, i in sorted(visto.items()) for k, p in enumerate(g.j['meshes'][m]['primitives']) if p.get('mode', 4) == 4 and 'POSITION' in p['attributes']]


def indices(g, p): return g.dato(p['indices'])[:, 0].astype(np.uint32).reshape(-1, 3) if 'indices' in p else np.arange(len(g.dato(p['attributes']['POSITION'])), dtype=np.uint32).reshape(-1, 3)


def unwrap(g, lado=2048, margen=4, saltar=()):
    """Adds TEXCOORD_0 to every primitive whose material is not in `saltar`. Returns figures for the report."""
    at = xatlas.Atlas(); L = []
    for m, k, W in primitivas(g):
        p = g.j['meshes'][m]['primitives'][k]
        if p.get('material') in saltar: continue
        x = (g.dato(p['attributes']['POSITION']).astype(float) @ W[:3, :3].T).astype(np.float32); f = indices(g, p); nor = p['attributes'].get('NORMAL')
        n = (g.dato(nor).astype(float) @ np.linalg.inv(W[:3, :3])) if nor is not None else None
        at.add_mesh(x, f, None if n is None else (n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)).astype(np.float32)); L.append((p, x, f))
    if not L: return {'charts': 0, 'fill': 0, 'islands': 0}
    c = xatlas.ChartOptions(); c.max_iterations = 2; q = xatlas.PackOptions(); q.resolution = lado; q.padding = margen; q.bilinear = True; q.create_image = False
    at.generate(chart_options=c, pack_options=q); hojas = max(1, at.atlas_count)
    if hojas > 1:   # it did not fit in one sheet: let xatlas pick the density for a single one
        q.resolution = 0; q.texels_per_unit = 0; at.generate(chart_options=c, pack_options=q)
    dens = []; hecho = {}
    for i, (p, x, f) in enumerate(L):
        v, nf, uv = at[i]; uv = np.asarray(uv, np.float32); nf = np.asarray(nf, np.uint32)
        for a in list(p['attributes']):
            if a in ('TEXCOORD_0', 'TANGENT'): del p['attributes'][a]; continue
            d, nz, t = g.a[p['attributes'][a]]; clave = (p['attributes'][a], i); hecho[clave] = hecho.get(clave) or g.pon(d[v], t, nz); p['attributes'][a] = hecho[clave]
        for t in p.get('targets', []):
            for a in t: d, nz, tt = g.a[t[a]]; t[a] = g.pon(d[v], tt, nz)
        p['attributes']['TEXCOORD_0'] = g.pon(uv); p['indices'] = g.pon(nf.reshape(-1).astype(np.uint16 if len(uv) < 65535 else np.uint32))
        P = x[v][nf]; U = uv[nf]; a3 = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); e1, e2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0]; a2 = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]); ok = a3 > a3.max() * 1e-7; dens.append(np.stack([np.sqrt(a2[ok] / a3[ok]) * lado, a3[ok]], 1))
    d = np.concatenate(dens); o = np.argsort(d[:, 0]); ac = np.cumsum(d[o, 1]); ac /= ac[-1]; pct = lambda q: float(d[o, 0][np.searchsorted(ac, q)])
    return {'charts': int(at.chart_count), 'fill': round(float(at.utilization), 3), 'px_per_m': round(pct(.5), 1), 'density_p5_p95': [round(pct(.05) / pct(.5), 3), round(pct(.95) / pct(.5), 3)], 'sheets_first_try': hojas}
