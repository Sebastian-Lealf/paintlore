"""Pinta con la IA de imagen un modelo que hizo otro (Bob, Claude, Codex, Blender): lo mira por 8 lados, FLUX.2 fotografia una hoja con cuatro vistas (de ahi salen los materiales y su color) y despues cada vista sola, y el programa pega las ocho sobre la malla.
Fórmula del juego (foto_textura): la luz del render se conoce y se divide, la foto se amplía con Real-ESRGAN y la vista cuya silueta no coincide no se usa.
Si FLUX cambia la forma, `mide` lo dice (salida 1) y pinta.sh repite la foto con Z-Image y la silueta amarrada (profundidad y bordes), como en las cabinas del juego.
py -I pinta.py hojas|muestra|mide|pega|amplia|funde <carpeta> [lado=2048] [luz=0.7] [minimo=5]     entre las dos, pinta.sh pide las fotos: foto_1.png y foto_2.png"""
RAIZ = __import__('os').path.abspath(__file__).replace('\\', '/').rsplit('/', 2)[0]
import json, os, sys, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, (RAIZ + '/app')); D = sys.argv[2]; K = dict(x.split('=') for x in sys.argv[3:]); W, H = 768, 512; r = lambda n: os.path.join(D, n)
if sys.argv[1] == 'hojas':
    for h in (0, 1):
        s = Image.new('RGB', (2 * W, 2 * H)); [s.paste(Image.open(r('v%d.png' % (4 * h + i))).convert('RGB'), (i % 2 * W, i // 2 * H)) for i in range(4)]; s.save(r('hoja_%d.png' % (h + 1)))
    Z = np.load(r('malla.npz'))['Z']; t = open(r('que.txt'), encoding='utf-8').read().strip() if os.path.exists(r('que.txt')) else ''
    for h in (0, 1):   # lo mismo en el formato de rapida.py: color, profundidad (cerca = blanco) y máscara
        z = np.concatenate([np.concatenate(list(Z[4 * h + 2 * j:4 * h + 2 * j + 2]), 1) for j in (0, 1)]); m = z > 0; a, b = z[m].min(), z[m].max(); Image.fromarray(np.where(m, 255 - 215 * (z - a) / max(b - a, 1e-6), 0).astype(np.uint8)).convert('RGB').save(r('h%d_prof.png' % (h + 1))); Image.open(r('hoja_%d.png' % (h + 1))).save(r('h%d_base.png' % (h + 1))); np.save(r('h%d_tono.npy' % (h + 1)), np.dstack([np.zeros((*z.shape, 3), np.float32), m.astype(np.float32)]))
    json.dump({'ia': {'prompt': t, 'fuerza': .55, 'control': [.6, .5], 'canny': [.06, .2], 'pasos': 8, 'semilla': 7, 'fondo': [200, 200, 200]}, 'vistas': [{'nombre': 'h1'}, {'nombre': 'h2'}]}, open(r('ia.json'), 'w', encoding='utf-8')); raise SystemExit
BIEN = .85   # medido con dos generadores: las vistas fieles dan .86 o mas; las giradas, o con una rueda de mas, .83 o menos
def mueve(im, k, x, y, e=1): w, h = im.size; return im.transform((w, h), Image.AFFINE, (1 / k, 0, w / 2 * (1 - 1 / k) + x * e / k, 0, 1 / k, h / 2 * (1 - 1 / k) + y * e / k), Image.BICUBIC, fillcolor=im.getpixel((2, 2)))
def gorda(m, n=5):
    for e in (0, 1): m = np.any([np.roll(m, i, e) for i in range(-n, n + 1)], axis=0)
    return m
def calce(chica, m0):
    """Cuanto se parece la silueta de la foto a la del modelo, y como hay que moverla: FLUX corre y agranda un poco el objeto. Un borde fino no cuenta: el barro engorda ruedas y tubos. Los huecos por dentro tampoco: un lado blanco se confunde con el fondo claro. La sombra del piso (el mismo gris del fondo, mas oscuro y sin detalle) no es del objeto."""
    fondo = np.median(chica[~m0], axis=0); luz = Image.fromarray((chica.mean(-1) * 255).astype(np.uint8)); liso = (np.asarray(luz.filter(ImageFilter.MaxFilter(7))).astype(int) - np.asarray(luz.filter(ImageFilter.MinFilter(7)))) < 14; q = chica / np.maximum(fondo, .05)
    s0 = (np.abs(chica - fondo).max(-1) > .09) & ~(liso & (np.ptp(q, axis=-1) < .07) & (q.mean(-1) > .35) & (q.mean(-1) < 1.1)); im = Image.fromarray(s0.astype(np.uint8) * 255); M = np.conj(np.fft.rfft2(m0.astype(np.float32))); mejor = (-1, 1, 0, 0)
    for k in (1, .98, 1.02, .96, 1.04, .94, 1.06):
        g = np.asarray(mueve(im, k, 0, 0)) > 127; c = np.fft.irfft2(np.fft.rfft2(g.astype(np.float32)) * M, m0.shape); c[25:-24] = -1; c[:, 25:-24] = -1; y, x = np.unravel_index(c.argmax(), c.shape); u = c[y, x] / max(g.sum() + m0.sum() - c[y, x], 1)
        if u > mejor[0] + .005: mejor = (u, k, (x + W // 2) % W - W // 2, (y + H // 2) % H - H // 2)
    g = np.asarray(mueve(im, *mejor[1:])) > 127; o = np.maximum.accumulate; g = g | m0 & o(g, 0) & o(g[::-1], 0)[::-1] & o(g, 1) & o(g[:, ::-1], 1)[:, ::-1]; return 1 - ((g & ~gorda(m0)).sum() + (m0 & ~gorda(g)).sum()) / max((g | m0).sum(), 1), mejor[1:]
AJENO = .11   # medido con un surtidor y dos generadores: las vistas fieles dan .08 o menos; las que repiten un reloj o una manguera donde no hay, .12 o mas
def celda(h, v): i = v % 4; return h.convert('RGB').resize((2 * W, 2 * H), Image.LANCZOS).crop((i % 2 * W, i // 2 * H, (i % 2 + 1) * W, (i // 2 + 1) * H))
def lee(f): return [int(v) for v in open(r(f)).read().split()] if os.path.exists(r(f)) else []
def juzga():
    """Por vista: si sirve, como hay que moverla, su silueta y su parte ajena: donde la foto muestra el color de otra pieza. En una caja todas las siluetas se parecen, y FLUX le pone el frente a los lados lisos."""
    Z = np.load(r('malla.npz'))['Z']; L = []
    for v in range(8):
        f, b = (celda(Image.open(r('%s_%d.png' % (n, v // 4 + 1))), v) for n in ('foto', 'hoja')); m = Z[v] > 0; q, va = calce(np.asarray(f, np.float32) / 255, m)
        b = np.asarray(b).astype(int) // 24; L.append((q, va, m, np.asarray(mueve(f, *va).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255, b[..., 0] * 121 + b[..., 1] * 11 + b[..., 2]))
    U0, n = np.unique(np.concatenate([c[m] for _, _, m, _, c in L]), return_counts=True); U0 = U0[n > .01 * n.sum()]; fuera = [int(v) for v in K.get('rehace', '').split(',') if v]; ya = [v for v in lee('buenas.txt') if v not in fuera]; ok = ya or [v for v in range(8) if L[v][0] > BIEN]
    for vez in range(1 if ya else 2):   # la segunda vez, la vara son solo las que pasaron la primera
        tono = [np.concatenate([L[v][3][L[v][2] & (L[v][4] == u)] for v in ok or range(8)]) for u in U0]; U = [u for u, t in zip(U0, tono) if len(t)]; tono = np.array([np.median(t, axis=0) for t in tono if len(t)]); R = []
        for v, (q, va, m, g, c) in enumerate(L):
            d = np.linalg.norm(g[:, :, None] - tono, axis=-1); aqui = np.stack([gorda(c == u, 8) for u in U], -1); suyo = np.where(aqui, d, 9).min(-1)
            for i, u in enumerate(U):   # la misma pintura sale mas clara en una foto que en otra: en las zonas grandes tambien vale el tono de esta foto
                if (z := m & (c == u)).sum() > .05 * m.sum(): suyo = np.where(aqui[..., i], np.minimum(suyo, np.linalg.norm(g - np.median(g[z], axis=0), axis=-1)), suyo)
            k = m & (suyo < 9); x = float((k & (suyo - d.min(-1) > .12)).sum() / max(k.sum(), 1)); R.append((v not in fuera and bool(v in ya or q > BIEN and x < AJENO), va, q, x))
        ok = [v for v in range(8) if R[v][0]]
    return R
def hoja():
    """Las vistas de la hoja que calzan, ya acomodadas. FLUX confunde cuatro vistas juntas (repite el frente, cambia piezas de lado), pero acierta materiales y color: la hoja es solo la muestra, y cada vista se fotografia sola."""
    Z = np.load(r('malla.npz'))['Z']; h = Image.open(r('muestra.png')); C = {v: calce(np.asarray(celda(h, v), np.float32) / 255, Z[v] > 0) for v in range(4)}; return {v: (celda(h, v), va) for v, (q, va) in C.items() if q > BIEN} or {v: (celda(h, v), (1, 0, 0)) for v in C}
def telas(J):
    """Recortes lisos de cada material. Con el objeto entero de muestra, FLUX copiaba tambien sus piezas (una cadena, un reloj)."""
    Z = np.load(r('malla.npz'))['Z']; V = {}; caja = lambda a, s: (lambda q: (q[s:, s:] - q[:-s, s:] - q[s:, :-s] + q[:-s, :-s]) / s ** 2)(np.pad(a.astype(np.float64), ((1, 0), (1, 0))).cumsum(0).cumsum(1)); M = []
    for v, (f, va) in J.items(): b = np.asarray(celda(Image.open(r('hoja_%d.png' % (v // 4 + 1))), v), np.float32) / 255; V[v] = (b / (b.sum(-1, keepdims=True) + .05), np.abs(np.diff(b, axis=0, append=b[-1:])).max(-1) + np.abs(np.diff(b, axis=1, append=b[:, -1:])).max(-1) + 9 * (Z[v] <= 0), mueve(f, *va))
    for s in (96, 64, 44, 30):   # primero los recortes grandes; cada material nuevo entra con el mayor que le cabe
        L = []
        for v, (t, e, _) in V.items(): q = caja(e, s)[::8, ::8]; y, x = np.nonzero(q < .02); L += [(q[j, i], v, j * 8, i * 8, V[v][0][j * 8:j * 8 + s, i * 8:i * 8 + s].mean((0, 1))) for j, i in zip(y, x)]
        for _, v, y, x, t in sorted(L, key=lambda l: l[0]):
            m = next((m for m in M if np.abs(m['t'] - t).max() < .07), None)
            if m is None and len(M) < 4: M.append(m := {'t': t, 's': s, 'L': []})
            if m and m['s'] == s and len(m['L']) < 4 and all(v != a for a, _, _ in m["L"]): m['L'].append((v, y, x))
    if not M: return None
    T = Image.new('RGB', (4 * 200, len(M) * 200)); [T.paste(V[v][2].crop((x, y, x + m['s'], y + m['s'])).resize((200, 200), Image.LANCZOS), (i * 200, k * 200)) for k, m in enumerate(M) for i in range(4) for v, y, x in [m['L'][i % len(m['L'])]]]; return T
if sys.argv[1] == 'prueba':   # una caja con un reloj solo al frente: la foto fiel pasa; la que repite el reloj en los lados lisos, no
    m = np.zeros((H, W), bool); m[60:450, 280:480] = True; caja = np.full((H, W, 3), 200, np.uint8); caja[m] = (215, 200, 150); frente = caja.copy(); frente[100:220, 320:440] = (30, 30, 34); caja[400:450, 280:480] = frente[400:450, 280:480] = (70, 70, 72)
    np.savez(r('malla.npz'), Z=np.repeat(m[None].astype(np.float32), 8, 0)); hoja_ = np.vstack([np.hstack([frente, caja]), np.hstack([caja, caja])]); mala = np.vstack([np.hstack([frente, frente]), np.hstack([caja, caja])])
    for h in (1, 2): Image.fromarray(hoja_).save(r('hoja_%d.png' % h)); Image.fromarray(hoja_ if h == 1 else mala).save(r('foto_%d.png' % h))
    J = [x[0] for x in juzga()]; assert J == [True] * 5 + [False] + [True] * 2, J; Image.fromarray(hoja_).save(r('muestra.png')); t = np.asarray(telas(hoja())).astype(int); assert t.shape[1] == 800 and (np.abs(t - (215, 200, 150)).max(-1) < 12).any() and (np.abs(t - (200, 200, 200)).max(-1) < 3).mean() < .01, t.shape; print('pinta ok'); raise SystemExit
if sys.argv[1] == 'muestra':   # la foto de la primera hoja da los materiales; el sitio de las fotos empieza con la maqueta
    (telas(hoja()) or Image.open(r('muestra.png'))).save(r('cara.png')); [Image.open(r('hoja_%d.png' % h)).convert('RGB').save(r('foto_%d.png' % h)) for h in (1, 2)]; raise SystemExit
if sys.argv[1] == 'pega':   # las vistas repetidas una por una vuelven a su sitio en la hoja
    flojas = set(lee('flojas.txt'))
    for h in (1, 2):
        f = Image.open(r('foto_%d.png' % h)).convert('RGB'); w, a = f.width // 2, f.height // 2
        for i in range(4):
            if os.path.exists(n := r('s%d.png' % (4 * h - 4 + i))):
                (flojas.add if 'arranca' in K else flojas.discard)(4 * h - 4 + i)   # las que parten de la maqueta calzan, pero salen limpias: solo rellenan
                f.paste(Image.open(n).convert('RGB').resize((w, a), Image.LANCZOS), (i % 2 * w, i // 2 * a)); os.remove(n)
        f.save(r('foto_%d.png' % h))
    open(r('flojas.txt'), 'w').write(' '.join(map(str, flojas))); raise SystemExit
if sys.argv[1] == 'mide':   # deja en malas.txt las vistas que hay que repetir una por una
    J = juzga(); print('siluetas', ' '.join('%.2f' % x[2] for x in J), '| ajeno', ' '.join('%.2f' % x[3] for x in J)); [open(r(f), 'w').write(' '.join(str(v) for v, x in enumerate(J) if x[0] == b)) for f, b in (('malas.txt', False), ('buenas.txt', True))];   # la buena se queda: si la vara cambia con cada foto nueva, repite las que ya servian
    raise SystemExit(0 if sum(x[0] for x in J) >= int(K.get('minimo', 5)) else 1)
if sys.argv[1] == 'amplia':
    sys.path.insert(0, (RAIZ + '/comun')); from ampliar import ampliar
    for h in (1, 2): x = ampliar(np.asarray(Image.open(r('foto_%d.png' % h)).convert('RGB').resize((2 * W, 2 * H), Image.LANCZOS), np.float32) / 255., __import__('os').environ['ESCALA']); x = x.reshape(x.shape[0] // 2, 2, x.shape[1] // 2, 2, 3).mean((1, 3)); Image.fromarray((x.clip(0, 1) * 255).astype(np.uint8)).save(r('foto_%d_x2.png' % h))
    raise SystemExit
from forja3d.paint import raster
lineal = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); luz = float(K.get('luz', .7))
A = np.load(r('malla.npz')); L = int(K.get('lado', 2048)); uv = A['uv'].copy(); uv[..., 1] = 1 - uv[..., 1]; tx, tr, ba = raster(uv, L); P = (A['V'][A['F'][tr]] * ba[..., None]).sum(1); N = A['N'][tr]; t = float(A['tan']); suma = np.zeros((len(tx), 3), np.float32); peso = np.zeros(len(tx), np.float32); tono = None; J = juzga(); flojas = lee('flojas.txt'); mira = Image.new('RGB', (4 * W // 2, 4 * (H // 2 + 24)), (20, 22, 24)); letra = ImageDraw.Draw(mira)
for v in range(8):   # la hoja que mira la IA conectada: arriba el modelo, abajo su foto
    for k, n in enumerate(('hoja', 'foto')): x, y = v % 4 * W // 2, (v // 4 * 2 + k) * (H // 2 + 24); mira.paste(celda(Image.open(r('%s_%d.png' % (n, v // 4 + 1))), v).resize((W // 2, H // 2), Image.LANCZOS), (x, y + 24)); letra.text((x + 6, y + 4), '%d %s' % (v + 1, 'model' if not k else 'photograph' if J[v][0] else 'photograph (NOT USED: it does not fit)'), fill='white', font=ImageFont.load_default(15))
mira.save(r('mira.png')); mt = A['mi'][tr]
def proyecta(v, f, va):
    """El color que esta foto le da a cada punto de la textura, y cuanto confiar en el."""
    e = max(round(f.width / W), 1); f = f.resize((W * e, H * e), Image.LANCZOS); C = A['C'][v]; m0 = A['Z'][v] > 0; I = np.asarray(mueve(f, *va, e), np.float32) / 255
    x = I[::e, ::e]; cola = gorda(m0 & gorda(~m0, 14) & (np.abs(x - np.median(x[~m0], axis=0)).max(-1) < .07), 1)   # donde la pieza de la foto quedo mas chica, junto a la orilla se ve el fondo
    Lz = np.asarray(Image.open(r('l%d.png' % v)).convert('L').resize((W * e, H * e), Image.BILINEAR), np.float32)[..., None] / 255   # solo cuanta luz, no su color: el reflejo de una pieza roja dejaba azul a la vecina
    I = lineal(I) / (np.maximum(lineal(Lz) / np.median(lineal(Lz)[::4, ::4][m0[::4, ::4]] if e == 1 else lineal(Lz)[::e, ::e][m0]), .3) ** luz); I = np.where(I < .0031308, I * 12.92, 1.055 * np.maximum(I, 1e-6) ** (1 / 2.4) - .055).clip(0, 1).astype(np.float32); q = P @ C[:3, :3].T + C[:3, 3]; z = -q[:, 2]; x = (q[:, 0] / z / t * .5 + .5) * W; y = (.5 - q[:, 1] / z / t * W / H * .5) * H
    ojo = -C[:3, :3].T @ C[:3, 3]; d = ojo - P; cara = np.clip((N * d).sum(1) / np.linalg.norm(d, axis=1), 0, 1); xi, yi = x.astype(int).clip(1, W - 2), y.astype(int).clip(1, H - 2); Z = A['Z'][v]; dentro = (x > 1) & (x < W - 2) & (y > 1) & (y < H - 2); cerca = np.abs(Z[yi, xi] - z) < .012 * z.mean() * .5 + .01
    borde = np.min([Z[yi + a, xi + b] for a, b in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0))], axis=0) > 0   # la silueta de la foto nunca calza al píxel: su orilla trae fondo
    borde &= ~cola[yi, xi]
    p = np.where(dentro & cerca & borde & (cara > .15), cara ** 4, 0); xf, yf = (x * e - .5).clip(0, W * e - 1.001), (y * e - .5).clip(0, H * e - 1.001); x0, y0 = xf.astype(int), yf.astype(int); a, b = (xf - x0)[:, None], (yf - y0)[:, None]; col = (I[y0, x0] * (1 - a) + I[y0, x0 + 1] * a) * (1 - b) + (I[y0 + 1, x0] * (1 - a) + I[y0 + 1, x0 + 1] * a) * b
    return col, p
croma = lambda c: c / (c.sum(-1, keepdims=True) + .02)
def pinta(c): s = np.ptp(c, axis=1); return np.median(c[s >= np.median(s)], axis=0)   # el color vivo del material, sin el oxido ni la mugre
FOTOS = []; mat = A['mat']; srgb = lambda c: np.where(c < .0031, c * 12.92, 1.055 * np.maximum(c, 1e-6) ** (1 / 2.4) - .055)
for v in range(8):
    n = r('foto_%d_x2.png' % (v // 4 + 1)); f = Image.open(n if os.path.exists(n) else r('foto_%d.png' % (v // 4 + 1))).convert('RGB'); w, a = f.width // 2, f.height // 2; f = f.crop((v % 2 * w, v % 4 // 2 * a, (v % 2 + 1) * w, (v % 4 // 2 + 1) * a))
    sirve, va, calza, ajeno = J[v]; print('vista %d: silueta %.2f, ajeno %.2f, movida x%.2f %+d %+d' % (v, calza, ajeno, *va), '' if sirve else 'NO SE USA')
    if sirve: col, p = proyecta(v, f, va); FOTOS.append((v, col, p, {k: pinta(col[m]) for k in range(len(A['mat'])) if (m := (mt == k) & (p > .05 * p.max())).sum() > 300}))
def tono(k):   # cada foto trae su tono: todas van al del medio. No al de la hoja, que a veces sale llena de barro y lo apagaba todo. Si alguna coincide con el color del modelo, las que no coinciden no opinan: ahi se colo la pieza vecina
    L_ = [q[3][k] for q in FOTOS if k in q[3] and q[0] not in flojas] or [q[3][k] for q in FOTOS if k in q[3]]; return np.median([c for c in L_ if np.abs(croma(c) - croma(srgb(mat[k, :3]))).max() < .15] or L_, axis=0) if L_ else None
TONO = {k: x for k in range(len(A['mat'])) if (x := tono(k)) is not None}
for v, col, p, SUYO in FOTOS:
    for k, de in SUYO.items():
        bien = TONO[k]; q = bien / np.maximum(de, .02)
        if np.abs(croma(bien) - croma(de)).max() < .15 and .4 < np.median(q) < 2.5: x = col[mt == k]; w = np.exp(-(np.abs(croma(x) - croma(de)).max(-1, keepdims=True) / .1) ** 2); col[mt == k] = x * (1 + w * (q - 1))   # si esa foto puso otra pieza ahi, su color no vale
    p = p * (.02 if v in flojas else 1); suma += col * p[:, None]; peso += p
ve = peso > 0; col = np.zeros_like(suma); col[ve] = suma[ve] / peso[ve, None];
for k in range(len(mat)):   # lo que solo se ve de refilon trae el brillo del cielo: se lleva al tono de lo bien visto
    m = mt == k; bien, mal = m & (peso > .02), m & ve & (peso <= .02)
    if bien.sum() > 200 and mal.sum() > 200: col[mal] *= np.median(col[bien], axis=0) / np.maximum(np.median(col[mal], axis=0), .02)
    col[m & ~ve] = np.median(col[m & ve], axis=0) * .8 if (m & ve).sum() > 200 else srgb(mat[k, :3])   # lo que ninguna foto vio: el tono de su material
img = np.zeros((L * L, 3), np.float32); hay = np.zeros(L * L, bool); img[tx] = col; hay[tx] = True; orm = np.zeros((L * L, 3), np.float32); orm[tx] = np.stack([np.ones(len(tx)), mat[mt, 3].clip(.35, 1), mat[mt, 4] * .5], 1); img, orm, hay = img.reshape(L, L, 3), orm.reshape(L, L, 3), hay.reshape(L, L)
for _ in range(6):   # un margen alrededor de cada isla
    for e, s in ((0, 1), (0, -1), (1, 1), (1, -1)): h2 = np.roll(hay, s, e) & ~hay; img[h2] = np.roll(img, s, e)[h2]; orm[h2] = np.roll(orm, s, e)[h2]; hay |= h2
fr = np.fft.fftfreq(L)[:, None] ** 2 + np.fft.rfftfreq(L)[None] ** 2; suave = lambda a, s: np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * np.pi ** 2 * s * s * fr), a.shape).astype(np.float32)   # relieve: lo oscuro y fino de la foto (juntas, tornillos, rayones) va hacia adentro. shortcut: sale del color, no de medidas; con un estimador de normales seria mas fiel
h = img.clip(0, 1) @ np.array([.3, .59, .11], np.float32); llena = suave(hay.astype(np.float32), 6); h = np.where(hay, h, suave(h * hay, 6) / np.maximum(llena, 1e-3)); h = suave(h, .8) - suave(h, 10); dy, dx = np.gradient(h); f = float(K.get('relieve', 2.5)) * L / 2048; n3 = np.dstack([-dx * f, dy * f, np.ones_like(h)]); n3 /= np.linalg.norm(n3, axis=2, keepdims=True); n3[~hay] = (0, 0, 1); Image.fromarray(((n3 * .5 + .5) * 255).round().astype(np.uint8)).save(r('normal.png'))
Image.fromarray((img.clip(0, 1) * 255).astype(np.uint8)).save(r('color.png')); Image.fromarray((orm.clip(0, 1) * 255).astype(np.uint8)).save(r('orm.png')); print('visto por alguna foto: %.0f %%' % (ve.mean() * 100))
