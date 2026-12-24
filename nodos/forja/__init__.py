"""Guarda en disco la frase ya traducida por el modelo de texto y la vuelve a leer: así ese modelo no ocupa memoria mientras se hacen las fotos."""
RAIZ = __import__('os').path.abspath(__file__).replace('\\', '/').rsplit('/', 3)[0]
import os, re, torch
D = os.environ.get('FORJA_FRASES', (RAIZ + '/frases')); os.makedirs(D, exist_ok=True)
def ruta(n):
    if not re.fullmatch(r'[a-z0-9_]{1,80}', n): raise ValueError('nombre de frase no válido: ' + n)
    return os.path.join(D, n + '.pt')
class GuardaFrase:
    @classmethod
    def INPUT_TYPES(s): return {'required': {'frase': ('CONDITIONING',), 'nombre': ('STRING', {'default': 'frase'})}}
    RETURN_TYPES = (); FUNCTION = 'hacer'; OUTPUT_NODE = True; CATEGORY = 'forja'
    def hacer(self, frase, nombre):
        torch.save([[t.cpu(), {k: v.cpu() if hasattr(v, 'cpu') else v for k, v in d.items()}] for t, d in frase], ruta(nombre)); return {'ui': {'text': [nombre]}}
class LeeFrase:
    @classmethod
    def INPUT_TYPES(s): return {'required': {'nombre': ('STRING', {'default': 'frase'})}}
    RETURN_TYPES = ('CONDITIONING',); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, nombre): return (torch.load(ruta(nombre), weights_only=True),)
class GuardaLatente:
    @classmethod
    def INPUT_TYPES(s): return {'required': {'latente': ('LATENT',), 'nombre': ('STRING', {'default': 'latente'})}}
    RETURN_TYPES = (); FUNCTION = 'hacer'; OUTPUT_NODE = True; CATEGORY = 'forja'
    def hacer(self, latente, nombre): torch.save({'samples': latente['samples'].cpu()}, ruta(nombre)); return {'ui': {'text': [nombre]}}
class LeeLatente:
    @classmethod
    def INPUT_TYPES(s): return {'required': {'nombre': ('STRING', {'default': 'latente'})}}
    RETURN_TYPES = ('LATENT',); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, nombre): return (torch.load(ruta(nombre), weights_only=True),)
class VaeMosaico:   # el mismo VAE, pero los vídeos los codifica por mosaicos: de golpe pide unos 7 GB
    @classmethod
    def INPUT_TYPES(s): return {'required': {'vae': ('VAE',)}}
    RETURN_TYPES = ('VAE',); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, vae):
        import copy
        v = copy.copy(vae); v.encode = lambda x: vae.encode_tiled(x, tile_x=256, tile_y=256, overlap=64, tile_t=4096, overlap_t=8) if x.shape[0] > 1 else vae.encode(x); return (v,)
class SigueVideo:   # ComfyUI ya sabe arrancar en unos cuadros dados, pero ese nodo no lo muestra
    @classmethod
    def INPUT_TYPES(s): return {'required': {'positive': ('CONDITIONING',), 'negative': ('CONDITIONING',), 'vae': ('VAE',), 'width': ('INT', {'default': 832, 'max': 4096}), 'height': ('INT', {'default': 480, 'max': 4096}), 'length': ('INT', {'default': 81, 'max': 1000}), 'start_image': ('IMAGE',)}, 'optional': {'control_video': ('IMAGE',), 'ref_image': ('IMAGE',)}}
    RETURN_TYPES = ('CONDITIONING', 'CONDITIONING', 'LATENT'); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, positive, negative, vae, width, height, length, start_image, control_video=None, ref_image=None):
        from comfy_extras.nodes_wan import Wan22FunControlToVideo as W
        r = W.execute(positive, negative, vae, width, height, length, 1, ref_image=ref_image, start_image=start_image, control_video=control_video); return tuple(r.args if hasattr(r, 'args') else r.result)
class Quedan:   # máscara para VACE: 0 = estos cuadros ya están hechos y se respetan, 1 = se inventan
    @classmethod
    def INPUT_TYPES(s): return {'required': {'length': ('INT', {'default': 81}), 'quedan': ('INT', {'default': 9}), 'width': ('INT', {'default': 640, 'max': 4096}), 'height': ('INT', {'default': 368, 'max': 4096})}}
    RETURN_TYPES = ('MASK',); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, length, quedan, width, height): m = torch.ones((length, height, width)); m[:quedan] = 0; return (m,)
class MasFotos:   # VACE admite varias fotos de referencia; el nodo de ComfyUI solo deja poner una. Cada una va delante, como un cuadro mas que no se inventa
    @classmethod
    def INPUT_TYPES(s): return {'required': {'positive': ('CONDITIONING',), 'vae': ('VAE',), 'foto': ('IMAGE',)}}
    RETURN_TYPES = ('CONDITIONING',); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, positive, vae, foto):
        from comfy.latent_formats import Wan21
        z = vae.encode(foto[:1, :, :, :3]); z = torch.cat([z, Wan21().process_out(torch.zeros_like(z))], 1); R = []
        for t, d in positive:
            d = dict(d); d['vace_frames'] = [torch.cat([z.to(v), v], 2) for v in d['vace_frames']]; d['vace_mask'] = [torch.cat([torch.zeros_like(m[:, :, :1]), m], 2) for m in d['vace_mask']]; R.append([t, d])
        return (R,)
class Suelta:   # la guia manda solo al comienzo del dibujo, que es cuando se decide la composicion; el detalle lo inventa la IA y asi no se copian los errores pequenos del 3D
    @classmethod
    def INPUT_TYPES(s): return {'required': {'positive': ('CONDITIONING',), 'vae': ('VAE',), 'fotos': ('INT', {'default': 1}), 'fin': ('FLOAT', {'default': .375})}}
    RETURN_TYPES = ('CONDITIONING',); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, positive, vae, fotos, fin):
        R = []
        for t, d in positive:
            v = d['vace_frames'][0]; k = v.shape[2] - fotos; z = vae.encode(torch.full((min(4 * k - 3, 9), v.shape[3] * 8, v.shape[4] * 8, 3), .5)); z = torch.cat([z, z[:, :, -1:].repeat(1, 1, max(k - z.shape[2], 0), 1, 1)], 2)[:, :, :k]   # gris parejo = «sin guia»; los cuadros ya hechos van en la primera mitad y se respetan
            R += [[t, {**d, 'start_percent': 0., 'end_percent': fin}], [t, {**d, 'vace_frames': [torch.cat([v[:, :16], torch.cat([v[:, 16:, :fotos], z.to(v)], 2)], 1)], 'start_percent': fin, 'end_percent': 1.}]]
        return (R,)
class Arranca:   # el mismo reparto de pasos, pero con menos ruido al comienzo: queda algo de la imagen de partida
    @classmethod
    def INPUT_TYPES(s): return {'required': {'sigmas': ('SIGMAS',), 'desde': ('FLOAT', {'default': .9})}}
    RETURN_TYPES = ('SIGMAS',); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, sigmas, desde): return (sigmas * desde / float(sigmas[0]),)
class SueltaFun:   # lo mismo para Wan 2.2 Fun Control, que recibe la guia pegada al video
    @classmethod
    def INPUT_TYPES(s): return {'required': {'cond': ('CONDITIONING',), 'fin': ('FLOAT', {'default': .4})}}
    RETURN_TYPES = ('CONDITIONING',); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, cond, fin):
        from comfy.latent_formats import Wan22
        R = []
        for t, d in cond: c = d['concat_latent_image']; k = c.shape[1] // 2; z = c.clone(); z[:, :k] = Wan22().process_out(torch.zeros_like(c[:, :k])); R += [[t, {**d, 'start_percent': 0., 'end_percent': fin}], [t, {**d, 'concat_latent_image': z, 'start_percent': fin, 'end_percent': 1.}]]
        return (R,)
class Encima:   # para repintar un video en vez de partir de cero: sus cuadros, detras de los de las fotos de referencia
    @classmethod
    def INPUT_TYPES(s): return {'required': {'positive': ('CONDITIONING',), 'vae': ('VAE',), 'video': ('IMAGE',), 'fotos': ('INT', {'default': 1})}}
    RETURN_TYPES = ('LATENT',); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, positive, vae, video, fotos): z = vae.encode(video[:, :, :, :3]); return ({'samples': torch.cat([positive[0][1]['vace_frames'][0][:, :16, :fotos].to(z), z], 2)},)
class Piezas:   # el filtro de RemeshMesh agrupa las piezas en 200 pasos como mucho: a 512 no alcanza a recorrer un cuerpo y borra piernas, llantas o baules como si estuvieran sueltos
    @classmethod
    def INPUT_TYPES(s): return {'required': {'mesh': ('MESH',), 'minimo': ('FLOAT', {'default': .01})}}
    RETURN_TYPES = ('MESH',); FUNCTION = 'hacer'; CATEGORY = 'forja'
    def hacer(self, mesh, minimo):
        from comfy_extras.nodes_mesh_postprocess import _process_mesh_batch as cada_malla
        r = cada_malla(mesh, lambda v, f, c: (v, f[torch.from_numpy(enteras(v.cpu().numpy(), f.cpu().numpy(), minimo)).to(f.device)], c)); return (r.args[0] if hasattr(r, 'args') else r,)
class GuiaPorPartes:   # la guia del 3D se lee del disco y se codifica por partes; de una vez, 30 s son 8 GB de cuadros en memoria. Va detras de Wan22FunControlToVideo sin control_video
    @classmethod
    def INPUT_TYPES(s): return {'required': {'positive': ('CONDITIONING',), 'negative': ('CONDITIONING',), 'vae': ('VAE',), 'video': ('STRING', {'default': 'forja_guia.mp4'}), 'parte': ('INT', {'default': 24, 'min': 4, 'max': 4096}), 'repasa': ('INT', {'default': 8, 'min': 1, 'max': 64})}}
    RETURN_TYPES = ('CONDITIONING', 'CONDITIONING'); FUNCTION = 'hacer'; CATEGORY = 'forja'
    @classmethod
    def IS_CHANGED(s, video, **k): import folder_paths; q = os.stat(folder_paths.get_annotated_filepath(video)); return '%d %d' % (q.st_mtime_ns, q.st_size)   # todas las tomas suben su guia con el mismo nombre
    def hacer(self, positive, negative, vae, video, parte, repasa):
        import subprocess, folder_paths, numpy as np
        z = positive[0][1]['concat_latent_image'].clone(); C, T = vae.latent_channels, z.shape[2]; k = vae.spacial_compression_encode(); H, W = z.shape[3] * k, z.shape[4] * k
        f = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', folder_paths.get_annotated_filepath(video), '-vf', 'scale=%d:%d' % (W, H), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE); q = np.zeros((0, H, W, 3), np.uint8)
        try:
            for a in range(0, T, parte):   # el punto j del latente resume los cuadros 4j-3 a 4j; el primero de cada parte, uno solo
                n = min(parte, T - a); cab = 4 * n - (3 if a == 0 else 0); d = f.stdout.read(cab * H * W * 3)
                if len(d) < cab * H * W * 3: raise ValueError('a la guia le faltan cuadros')
                q = np.concatenate([q, np.frombuffer(d, np.uint8).reshape(cab, H, W, 3)]); r = min(repasa, a); q = q[-(4 * (r + n) - 3):]
                z[:, :C, a:a + n] = vae.encode(torch.from_numpy(q.astype(np.float32) / 255))[:, :, r if a else 0:]
        finally: f.stdout.close(); f.kill(); f.wait()
        con = lambda L: [[t, {**d, 'concat_latent_image': z}] for t, d in L]; return (con(positive), con(negative))
class VideoPorPartes:   # pasa el video a imagenes y lo guarda por partes: la memoria no crece con la duracion. Cada parte repasa antes unos cuadros de la anterior y los tira; sin eso arranca con otra luz
    @classmethod
    def INPUT_TYPES(s): return {'required': {'latente': ('LATENT',), 'vae': ('VAE',), 'nombre': ('STRING', {'default': 'video'}), 'parte': ('INT', {'default': 24, 'min': 4, 'max': 4096}), 'repasa': ('INT', {'default': 8, 'min': 1, 'max': 64}), 'cuadro': ('INT', {'default': 384, 'min': 128, 'max': 4096})}}
    RETURN_TYPES = (); FUNCTION = 'hacer'; OUTPUT_NODE = True; CATEGORY = 'forja'
    def hacer(self, latente, vae, nombre, parte, repasa, cuadro):
        import subprocess; from nodes import VAEDecodeTiled
        z = latente['samples']; sal = ruta(nombre)[:-3] + '.mp4'; f = None
        try:
            for a in range(0, z.shape[2], parte):
                b = max(0, a - repasa); im = VAEDecodeTiled().decode(vae, {'samples': z[:, :, b:a + parte]}, cuadro, 64, 4096, 4)[0]; im = im[1 + 4 * (a - b - 1):] if a else im
                if f is None: f = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (im.shape[2], im.shape[1]), '-r', '24', '-i', '-', '-c:v', 'libx264', '-crf', '15', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', sal], stdin=subprocess.PIPE)
                for q in im: f.stdin.write((q[..., :3] * 255).round().clamp(0, 255).to(torch.uint8).cpu().numpy().tobytes())
                del im
        finally:
            if f: f.stdin.close(); f.wait()
        if not f or f.returncode: raise RuntimeError('ffmpeg no pudo guardar el video')
        return {'ui': {'text': [sal]}}
def enteras(V, F, minimo=.01):
    """Que caras se quedan: fuera las motas y la pared de adentro (volumen negativo)."""
    import numpy as np; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
    F = F.astype(np.int64); q = connected_components(coo_matrix((np.ones(2 * len(F), np.int8), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (len(V), len(V))), directed=False)[1][F[:, 0]]; n = np.bincount(q); P = V[F].astype(np.float64)
    vol = np.bincount(q, np.einsum('ij,ij->i', P[:, 0], np.cross(P[:, 1], P[:, 2])), len(n)); bien = (n >= minimo * n.max()) & (vol > 0)
    if n[bien].max(initial=0) < .5 * n.max(): bien[n.argmax()] = True
    return bien[q]
NODE_CLASS_MAPPINGS = {'ForjaGuiaPorPartes': GuiaPorPartes, 'ForjaVideoPorPartes': VideoPorPartes, 'ForjaArranca': Arranca, 'ForjaSueltaFun': SueltaFun, 'ForjaSuelta': Suelta, 'ForjaEncima': Encima, 'ForjaPiezas': Piezas, 'ForjaMasFotos': MasFotos, 'ForjaQuedan': Quedan, 'ForjaSigueVideo': SigueVideo, 'ForjaVaeMosaico': VaeMosaico, 'ForjaGuardaLatente': GuardaLatente, 'ForjaLeeLatente': LeeLatente, 'ForjaGuardaFrase': GuardaFrase, 'ForjaLeeFrase': LeeFrase}
