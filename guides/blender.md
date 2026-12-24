# With Blender
If you cannot run code in the Blender that is open, tell the person that the piece `hands` of `setup` installs MCP for Blender and connects it, and copies 28 skills (`blender-hardsurface-modeling`, `blender-lighting-lookdev`, `blender-asset-qa`...). If you already have those skills, read the one of the task before modelling.

Export only what you want to paint, in metres and with its modifiers applied. `ROOT` is the `working_folder` that `setup` answers.

```python
import bpy
bpy.ops.export_scene.gltf(filepath=ROOT + '/thing.glb', use_selection=True, export_apply=True)
```

Call `paint` with `thing.glb`. When it is done, bring it back and hide the old one:

```python
old = list(bpy.context.selected_objects)
bpy.ops.import_scene.gltf(filepath=GLB)      # the path that `painting` answered
for o in old: o.hide_set(True); o.hide_render = True
```

- Each part comes back with its name and its pivot. Blender adds `.001` to the new ones while the old ones exist.
- If your model has bones or animations, paint the still model and then copy the material and the UVs to the animated one: the vertices are not in the same order, so use the Data Transfer modifier for the UVs.
- To change the textures by hand, the loose files are in `textures`.
- For the `live` page to follow Blender while you work, run this once. Two seconds after each change it writes the model where the page looks for it:

```python
import bpy, os
OUT, change = ROOT + '/thing', [False]
def noted(*_): change[0] = True
def push():
    if change[0] and bpy.context.mode == 'OBJECT':
        change[0] = False; bpy.ops.export_scene.gltf(filepath=OUT + '.new.glb', export_apply=True); os.replace(OUT + '.new.glb', OUT + '.glb'); change[0] = False
    return 2
bpy.app.handlers.depsgraph_update_post.append(noted); bpy.app.timers.register(push)
```

- Paintlore opens its own Blender in the background to look at the model. It does not touch the one that is open.
