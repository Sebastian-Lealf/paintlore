"""Maqueta + fotos reales -> foto (FLUX.2 klein 4B, Apache 2.0). py -I referencia.py <maqueta.png> <sale.png> "<instrucción en inglés: image 1 es la maqueta, image 2... las fotos>" <foto1> [foto2...] [semilla=7] [pasos=4] [ancho=1280] [alto=720] [arranca=1]
arranca: con menos de 1, la foto no parte de ruido puro sino de la maqueta cubierta con ese ruido, y la maqueta ya no va como imagen de referencia. .95 deja solo la composición; .7 deja casi todo. Es la barra de fidelidad."""
RAIZ = __import__('os').path.abspath(__file__).replace('\\', '/').rsplit('/', 2)[0]
import hashlib, io, json, os, sys, time, urllib.error
from PIL import Image, ImageOps
sys.path.insert(0, (RAIZ + '/comun')); from ia_comfy import pedir, subir
A = [x for x in sys.argv[1:] if '=' not in x or ' ' in x]; K = dict(x.split('=', 1) for x in sys.argv[1:] if '=' in x and ' ' not in x); base, sal, que, *refs = A; W, H = int(K.get('ancho', 1280)), int(K.get('alto', 720)); n = lambda c, **e: {'class_type': c, 'inputs': e}


def corre(g):
    try: pid = json.loads(pedir('/prompt', json.dumps({'prompt': g}).encode()))['prompt_id']
    except urllib.error.HTTPError as e: raise SystemExit(e.read().decode()[:2500])
    while True:
        h = json.loads(pedir('/history/' + pid)).get(pid)
        if h and h['status'].get('status_str') == 'error': raise SystemExit(json.dumps([m for m in h['status']['messages'] if m[0] == 'execution_error'])[:2500])
        if h and h['status'].get('completed'): return h['outputs']
        time.sleep(.3)


sys.path.insert(0, (RAIZ + '/bob-local/bob_local')); import ahora
if K.get('solo') != 'ver': ahora.di('photo' if base != '-' else 'flux', ahora.shot(sal), os.path.dirname(os.path.abspath(sal)))
nom = 'k_' + hashlib.sha256(que.encode()).hexdigest()[:16]
if K.get('solo') == 'ver': raise SystemExit(0 if os.path.exists(RAIZ + '/frases/%s.pt' % nom) else 3)   # ¿ya está leída la frase?
if not os.path.exists(RAIZ + '/frases/%s.pt' % nom):   # el texto se lee aparte y se suelta: junto con lo demás no cabe en la memoria de Windows
    corre({'c': n('CLIPLoaderGGUF', clip_name='Qwen3-4B-Q4_K_M.gguf', type='flux2'), 't': n('CLIPTextEncode', clip=['c', 0], text=que), 'g': n('ForjaGuardaFrase', frase=['t', 0], nombre=nom)}); pedir('/free', b'{"unload_models":true,"free_memory":true}'); time.sleep(3)
if K.get('solo') == 'texto': raise SystemExit   # el lector de texto deja memoria tomada: la imagen se hace en un ComfyUI recién encendido
ims = [] if base == '-' else [subir(ImageOps.fit(Image.open(base).convert('RGB'), (W, H), Image.LANCZOS), 'fr_0.png')]   # con - no hay maqueta: solo la frase
for i, r in enumerate(refs):
    im = ImageOps.exif_transpose(Image.open(r)).convert('RGB'); s = min(1, (6e5 / (im.width * im.height)) ** .5); im = im.resize((max(16, int(im.width * s) // 16 * 16), max(16, int(im.height * s) // 16 * 16)), Image.LANCZOS); ims.append(subir(im, 'fr_%d.png' % (i + 1)))
g = {'m': n('UnetLoaderGGUF', unet_name='flux-2-klein-4b-Q8_0.gguf'), 'v': n('VAELoader', vae_name='flux2-vae.safetensors'), 't': n('ForjaLeeFrase', nombre=nom), 'z': n('ConditioningZeroOut', conditioning=['t', 0])}
p, q = 't', 'z'; s0 = float(K.get('arranca', 1))
for i, im in enumerate(ims):
    g.update({'i%d' % i: n('LoadImage', image=im), 'e%d' % i: n('VAEEncode', pixels=['i%d' % i, 0], vae=['v', 0]), 'p%d' % i: n('ReferenceLatent', conditioning=[p, 0], latent=['e%d' % i, 0]), 'q%d' % i: n('ReferenceLatent', conditioning=[q, 0], latent=['e%d' % i, 0])}); p, q = 'p%d' % i, 'q%d' % i
g.update({'l': n('EmptyFlux2LatentImage', width=W, height=H, batch_size=1), 's': n('Flux2Scheduler', steps=int(K.get('pasos', 4)), width=W, height=H), 'k': n('KSamplerSelect', sampler_name='euler'), 'r': n('RandomNoise', noise_seed=int(K.get('semilla', 7))), 'g': n('CFGGuider', model=['m', 0], positive=[p, 0], negative=[q, 0], cfg=1.),
          'x': n('SamplerCustomAdvanced', noise=['r', 0], guider=['g', 0], sampler=['k', 0], sigmas=['s', 0], latent_image=['l', 0]), 'd': n('VAEDecode', samples=['x', 0], vae=['v', 0]), 'o': n('SaveImage', images=['d', 0], filename_prefix='forja_ref')})
if s0 < 1: g['l'] = g['e0']; g['sa'] = n('ForjaArranca', sigmas=['s', 0], desde=s0); g['x']['inputs']['sigmas'] = ['sa', 0]; g.pop('e0'); g.pop('p0'); g.pop('q0'); [g[k]['inputs'].update({c: x}) for k, c, x in ((('p1', 'conditioning', ['t', 0]), ('q1', 'conditioning', ['z', 0])) if len(ims) > 1 else (('g', 'positive', ['t', 0]), ('g', 'negative', ['z', 0])))]
t = time.time()
if ims: corre({**{k: x for k, x in g.items() if k == 'v' or k[0] in 'ie' and k[1:].isdigit()}, 'e0': g.get('e0') or g['l'], **{'w%d' % i: n('PreviewAny', source=['e%d' % i, 0]) for i in range(len(ims))}}); pedir('/free', b'{"unload_models":true}'); time.sleep(2)   # las fotos se leen antes de cargar el modelo grande
o = corre(g)['o']['images'][0]; Image.open(io.BytesIO(pedir('/view?filename=%s&subfolder=%s&type=%s' % (o['filename'], o['subfolder'], o['type'])))).convert('RGB').save(sal); print('foto con referencias: %.0f s' % (time.time() - t))
