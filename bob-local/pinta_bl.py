"""La parte de Blender de pinta.py. blender -b --factory-startup -P pinta_bl.py -- vistas|pone <modelo.glb> <carpeta>
vistas: une las piezas, les hace UV y saca 8 vistas (hoja_1.png, hoja_2.png) con su profundidad y sus cámaras. pone: le pone la textura y saca pintado.glb y sus fotos."""
import bpy, json, math, os, sys, numpy as np
from mathutils import Matrix
from mathutils import Vector
que, g, D = sys.argv[sys.argv.index('--') + 1:][:3]; D = os.path.abspath(D); os.makedirs(D, exist_ok=True); W, H = 768, 512
MIRA = [(-.8, 1, .4), (.8, -1, .4), (-1, .001, .12), (1, .001, .12), (.8, 1, .4), (-.8, -1, .4), (0, 1, .12), (.001, .05, 1)]   # el frente es +Y
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene


def pbr(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.use_nodes else None


def luz(fuerza=1.):
    w = bpy.data.worlds.new('w'); S.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.8, .8, .8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .75 * fuerza
    l = bpy.data.objects.new('sol', bpy.data.lights.new('sol', 'SUN')); l.data.energy = 2.2 * fuerza; l.data.angle = .6; l.rotation_euler = Vector((-.4, .5, 1)).to_track_quat('Z', 'Y').to_euler(); S.collection.objects.link(l)


def motor(n):
    S.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
    for x in p.devices: x.use = x.type == 'OPTIX'
    S.cycles.device = 'GPU'; S.cycles.samples = n; S.cycles.use_denoising = n > 1; S.view_settings.view_transform = 'Standard'; S.render.use_persistent_data = True


def camara(d, c, r, W, H):
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); S.collection.objects.link(cam); cam.data.angle = math.radians(24); v = Vector(d).normalized(); q = (-v).to_track_quat('-Z', 'Y'); cam.rotation_euler = q.to_euler(); R = q.to_matrix().transposed()
    P = [R @ (p - c) for p in r]; tx = math.tan(math.radians(12)); ty = tx * H / W; dist = max(max(abs(p.x) / tx, abs(p.y) / ty) + p.z for p in P) * 1.08; cam.location = c + v * dist; cam.data.clip_end = dist * 4; return cam


if que == 'vistas':
    {'.obj': bpy.ops.wm.obj_import, '.fbx': bpy.ops.import_scene.fbx}.get(os.path.splitext(g)[1].lower(), bpy.ops.import_scene.gltf)(filepath=g); M = [o for o in S.objects if o.type == 'MESH' and not o.name.startswith('land')]
    for o in list(S.objects):
        if o not in M: o.type in ('LIGHT', 'CAMERA') and bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in M]; bpy.context.view_layer.objects.active = M[0]; bpy.ops.object.make_single_user(object=True, obdata=True); bpy.context.view_layer.update(); PZ = []
    for i, o in enumerate(M): a = o.data.attributes.new('pieza', 'INT', 'FACE'); a.data.foreach_set('value', [i] * len(o.data.polygons)); PZ.append({'nombre': o.name, 'sitio': [list(f) for f in o.matrix_world]})   # se pinta en una sola malla, pero cada pieza vuelve con su nombre y su eje
    json.dump(PZ, open(os.path.join(D, 'piezas.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply()
    if len(M) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; me = o.data
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    me.uv_layers.new(name='UVMap'); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.quads_convert_to_tris(); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.002, area_weight=.3); bpy.ops.object.mode_set(mode='OBJECT')
    V = np.array([v.co for v in me.vertices], np.float32); F = np.array([p.vertices[:] for p in me.polygons]); N = np.array([p.normal for p in me.polygons], np.float32); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 3, 2); mi = np.array([p.material_index for p in me.polygons]); mat = []
    for m in me.materials or [None]: b = pbr(m); mat.append([*(b.inputs['Base Color'].default_value[:3] if b else (.5, .5, .5)), b.inputs['Roughness'].default_value if b else .6, b.inputs['Metallic'].default_value if b else 0])
    c = Vector(((V.min(0) + V.max(0)) / 2).tolist()); puntos = [Vector(p) for p in V[np.linspace(0, len(V) - 1, min(len(V), 4000)).astype(int)].tolist()]; luz(); S.render.resolution_x, S.render.resolution_y = W, H; motor(24); cams = [camara(d, c, puntos, W, H) for d in MIRA]; bpy.context.view_layer.update(); C = np.array([k.matrix_world.inverted() for k in cams], np.float32); T = []
    for i, k in enumerate(cams): S.camera = k; S.render.filepath = os.path.join(D, 'v%d.png' % i); bpy.ops.render.render(write_still=True)
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.export_scene.gltf(filepath=os.path.join(D, 'gris.glb'), use_selection=True)   # el mismo modelo en una sola pieza, sin pintar
    m = bpy.data.materials.new('blanco'); m.use_nodes = True; pbr(m).inputs['Base Color'].default_value = (.8, .8, .8, 1); pbr(m).inputs['Roughness'].default_value = 1; bpy.context.view_layer.material_override = m   # la luz de cada vista, para quitársela a la foto
    for i, k in enumerate(cams): S.camera = k; S.render.filepath = os.path.join(D, 'l%d.png' % i); bpy.ops.render.render(write_still=True)
    m = bpy.data.materials.new('z'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); a, e, s = (nt.nodes.new('ShaderNode' + x) for x in ('CameraData', 'Emission', 'OutputMaterial')); nt.links.new(a.outputs['View Z Depth'], e.inputs['Strength']); nt.links.new(e.outputs[0], s.inputs[0]); bpy.context.view_layer.material_override = m; S.world.node_tree.nodes['Background'].inputs[1].default_value = 0; motor(1); S.cycles.pixel_filter_type = 'BOX'; S.cycles.filter_width = .01; S.render.image_settings.file_format = 'OPEN_EXR'; S.render.image_settings.color_depth = '32'; S.view_settings.view_transform = 'Raw'
    for i, k in enumerate(cams): S.camera = k; r = os.path.join(D, 'z%d.exr' % i); S.render.filepath = r; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(r); im.colorspace_settings.name = 'Non-Color'; T.append(np.array(im.pixels[:], np.float32).reshape(H, W, 4)[::-1, :, 0]); os.remove(r)
    np.savez(os.path.join(D, 'malla.npz'), V=V, F=F, N=N, uv=uv, mi=mi, mat=np.array(mat, np.float32), C=C, Z=np.array(T), tan=math.tan(math.radians(12))); bpy.context.view_layer.material_override = None; bpy.data.objects.remove(cams[0]); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(D, 'malla.blend')); print('LISTO', len(F), 'triangulos')
else:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(D, 'malla.blend')); S = bpy.context.scene; o = next(o for o in S.objects if o.type == 'MESH'); [bpy.data.objects.remove(x) for x in list(S.objects) if x is not o]; m = bpy.data.materials.new('pintado'); m.use_nodes = True; nt = m.node_tree; b = pbr(m)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(D, 'color.png')); nt.links.new(t.outputs[0], b.inputs['Base Color']); q = nt.nodes.new('ShaderNodeTexImage'); q.image = bpy.data.images.load(os.path.join(D, 'orm.png')); q.image.colorspace_settings.name = 'Non-Color'; s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(q.outputs[0], s.inputs[0]); nt.links.new(s.outputs[1], b.inputs['Roughness']); nt.links.new(s.outputs[2], b.inputs['Metallic'])
    o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set('material_index', [0] * len(o.data.polygons))
    if os.path.exists(os.path.join(D, 'normal.png')): u = nt.nodes.new('ShaderNodeTexImage'); u.image = bpy.data.images.load(os.path.join(D, 'normal.png')); u.image.colorspace_settings.name = 'Non-Color'; r = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(u.outputs[0], r.inputs['Color']); nt.links.new(r.outputs[0], b.inputs['Normal'])
    o.name = 'todo'; PZ = json.load(open(os.path.join(D, 'piezas.json'), encoding='utf-8')); de = np.empty(len(o.data.polygons), np.int32); o.data.attributes['pieza'].data.foreach_get('value', de); L = []; import bmesh
    for i, z in enumerate(PZ):
        k = o.data.copy(); q = bmesh.new(); q.from_mesh(k); q.faces.ensure_lookup_table(); bmesh.ops.delete(q, geom=[q.faces[j] for j in np.flatnonzero(de != i)], context='FACES'); q.to_mesh(k); q.free(); k.attributes.remove(k.attributes['pieza']); T = Matrix(z['sitio']); k.transform(T.inverted()); x = bpy.data.objects.new(z['nombre'], k); x.matrix_world = T; S.collection.objects.link(x); L.append(x)
    bpy.ops.object.select_all(action='DESELECT'); [x.select_set(True) for x in L]; bpy.ops.export_scene.gltf(filepath=os.path.join(D, 'pintado.glb'), use_selection=True); print('PIEZAS', len(L)); [bpy.data.objects.remove(x) for x in L]
    luz(1.1); V = [v.co.copy() for v in o.data.vertices]; lo, hi = (Vector(f(v[i] for v in V) for i in range(3)) for f in (min, max)); S.render.resolution_x, S.render.resolution_y = 960, 640; motor(48); S.view_settings.view_transform = 'AgX'; S.view_settings.exposure = .4; S.render.image_settings.file_format = 'PNG'
    for i, d in enumerate(((-.8, 1, .4), (.8, -1, .45))): S.camera = camara(d, (lo + hi) / 2, V[::max(len(V) // 4000, 1)], 960, 640); S.render.filepath = os.path.join(D, 'pintado_%d.png' % i); bpy.ops.render.render(write_still=True)
    print('LISTO')
