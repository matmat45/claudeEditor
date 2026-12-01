"""Render a real-terrain place shot in Blender (headless): blender -b -P terrain_blender.py -- --kit terrain --out x.png
[--cam X Y Z] [--target X Y Z] [--lens 35] [--samples 96] [--look night|dusk] [--res 1920 1080] [--exag 1.25]

Built from terrain_prep.py's kit: a grid displaced by the 16-bit height map, the Sentinel-2 2016 colour on it, one
warm light per village (OpenStreetMap), one amber point at the kit centre (the event). Units are km. Text, rings and
labels are added in the compositing step, not here.
"""
import json, math, os, sys
import bpy

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
def arg(name, n=1, default=None, cast=float):
    if name in argv:
        i = argv.index(name); v = argv[i + 1:i + 1 + n]
        return [cast(x) for x in v] if n > 1 else cast(v[0])
    return default

KIT = arg('--kit', cast=str, default='terrain'); OUT = arg('--out', cast=str, default='render.png')
CAM = arg('--cam', 3, [16.0, 34.0, 13.0]); TGT = arg('--target', 3, [0.0, -2.0, 1.5]); LENS = arg('--lens', default=35.0)
SAMPLES = int(arg('--samples', default=96)); LOOK = arg('--look', cast=str, default='night')
RES = arg('--res', 2, [1920, 1080], cast=int); EXAG = arg('--exag', default=1.25)
SUNROT = arg('--sunrot', 2, None); EXPO = arg('--expo', default=0.0); GRADE = arg('--grade', default=1.0); SUNE = arg('--sunE', default=None); LSCALE = arg('--lights', default=1.0)
kit = json.load(open(os.path.join(KIT, 'kit.json')))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = RES; sc.render.film_transparent = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.unit_settings.system = 'NONE'
sc.view_settings.exposure = EXPO

# terrain: grid sized in km, displaced by height
gx, gy = kit['grid']; sx, sy = kit['size_km']; ox, oy = kit['origin_km']
bpy.ops.mesh.primitive_grid_add(x_subdivisions=gx, y_subdivisions=gy, size=1)
t = bpy.context.active_object; t.name = 'terrain'
t.scale = (sx, sy, 1); t.location = (ox + sx / 2, oy + sy / 2, 0)
bpy.ops.object.transform_apply(scale=True, location=False)
img_h = bpy.data.images.load(os.path.abspath(os.path.join(KIT, 'height16.png'))); img_h.colorspace_settings.name = 'Non-Color'
tex = bpy.data.textures.new('h', 'IMAGE'); tex.image = img_h; tex.extension = 'EXTEND'
d = t.modifiers.new('disp', 'DISPLACE'); d.texture = tex; d.texture_coords = 'UV'; d.mid_level = 0
hmin, hmax = kit['hmin_km'], kit['hmax_km']
d.strength = (hmax - hmin) * EXAG; t.location.z = hmin * EXAG
bpy.ops.object.shade_smooth()

m = bpy.data.materials.new('ground'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
bsdf = N['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.95
im = N.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.abspath(os.path.join(KIT, 'colour.jpg'))); im.extension = 'EXTEND'
hs = N.new('ShaderNodeHueSaturation')
hs.inputs['Saturation'].default_value = 0.8 if LOOK == 'night' else 0.9
hs.inputs['Value'].default_value = 0.6
L.new(im.outputs['Color'], hs.inputs['Color']); L.new(hs.outputs['Color'], bsdf.inputs['Base Color'])
t.data.materials.append(m)

def emissive(name, color, strength):
    mm = bpy.data.materials.new(name); mm.use_nodes = True
    n = mm.node_tree.nodes; n.remove(n['Principled BSDF'])
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*color, 1); e.inputs['Strength'].default_value = strength
    mm.node_tree.links.new(e.outputs['Emission'], n['Material Output'].inputs['Surface'])
    return mm

# village lights: one mesh of small spheres (light tree samples emissive meshes efficiently)
import bmesh
bm = bmesh.new()
for p in kit['places']:
    r = {'town': 0.03, 'village': 0.018}.get(p['place'], 0.011)
    geom = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    bmesh.ops.translate(bm, verts=geom['verts'], vec=(p['x'], p['y'], p['h'] * EXAG + 0.03))
me = bpy.data.meshes.new('villages'); bm.to_mesh(me); bm.free()
v = bpy.data.objects.new('villages', me); sc.collection.objects.link(v)
v.data.materials.append(emissive('warm', (1.0, 0.62, 0.32), (25 if LOOK == 'night' else 6) * LSCALE))

# the event: one amber point at the kit centre, on the ground
cx = 0.0; cy = 0.0
# ground height at the centre from the places list nearest point (cheap): use the closest place's height
near = min(kit['places'], key=lambda p: p['x'] ** 2 + p['y'] ** 2) if kit['places'] else {'h': 1.5}
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.12, location=(cx, cy, near['h'] * EXAG + 0.2))
ev = bpy.context.active_object; ev.name = 'event'; ev.data.materials.append(emissive('amber', (1.0, 0.70, 0.0), 300))

# light: a low cool moon, or a dusk sun
sun = bpy.data.lights.new('key', 'SUN'); so = bpy.data.objects.new('key', sun); sc.collection.objects.link(so)
if LOOK == 'night':
    sun.energy = 0.9; sun.color = (0.55, 0.68, 1.0); so.rotation_euler = (math.radians(68), 0, math.radians(215))
else:
    sun.energy = 3.5; sun.color = (1.0, 0.75, 0.55); so.rotation_euler = (math.radians(80), 0, math.radians(250))
sun.angle = math.radians(1.5)
if SUNROT: so.rotation_euler = (math.radians(SUNROT[0]), 0, math.radians(SUNROT[1]))
if SUNE is not None: sun.energy = SUNE
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (0.012, 0.02, 0.045, 1) if LOOK == 'night' else (0.25, 0.3, 0.45, 1)
bg.inputs['Strength'].default_value = 1.0
# sky: brighter, cooler band at the horizon fading to near black at the top of frame (window coordinates: stills)
wn = w.node_tree.nodes; tc = wn.new('ShaderNodeTexCoord'); sxyz = wn.new('ShaderNodeSeparateXYZ'); ramp = wn.new('ShaderNodeValToRGB')
# world 'Generated' = the ray direction: Z is 0 at the horizon, 1 straight up
w.node_tree.links.new(tc.outputs['Generated'], sxyz.inputs[0]); w.node_tree.links.new(sxyz.outputs['Z'], ramp.inputs['Fac'])
e0, e1 = ramp.color_ramp.elements
if LOOK == 'night':
    e0.position = 0.0; e0.color = (0.05, 0.075, 0.14, 1); e1.position = 0.35; e1.color = (0.003, 0.005, 0.012, 1)
else:
    e0.position = 0.45; e0.color = (0.55, 0.6, 0.72, 1); e1.position = 1.0; e1.color = (0.2, 0.28, 0.45, 1)
w.node_tree.links.new(ramp.outputs['Color'], bg.inputs['Color'])
HAZE = '--haze' in argv
# haze volume: off by default (it blocks the key light; 2026-12-01 test); the mist pass below gives the depth instead
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 3)); hz = bpy.context.active_object; hz.scale = (220, 220, 12)
if not HAZE: hz.hide_render = True
hm = bpy.data.materials.new('haze'); hm.use_nodes = True; hn = hm.node_tree.nodes; hn.remove(hn['Principled BSDF'])
vs = hn.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = 0.004 if LOOK == 'night' else 0.006
vs.inputs['Color'].default_value = (0.5, 0.6, 0.9, 1) if LOOK == 'night' else (0.9, 0.8, 0.7, 1)
hm.node_tree.links.new(vs.outputs['Volume'], hn['Material Output'].inputs['Volume']); hz.data.materials.append(hm)
hz.visible_shadow = False

cam = bpy.data.cameras.new('cam'); cam.lens = LENS; cam.clip_start = 0.05; cam.clip_end = 500
co = bpy.data.objects.new('cam', cam); sc.collection.objects.link(co); sc.camera = co
co.location = CAM
tg = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tg); tg.location = TGT
c = co.constraints.new('TRACK_TO'); c.target = tg; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'

# bloom on the lights
sc.use_nodes = True; ct = sc.node_tree; cn = ct.nodes
rl = cn['Render Layers']; comp = cn['Composite']
gl = cn.new('CompositorNodeGlare'); gl.glare_type = 'FOG_GLOW'; gl.quality = 'HIGH'; gl.threshold = 1.5; gl.size = 6
src = rl.outputs['Image']
# aerial perspective from the mist pass
bpy.context.view_layer.use_pass_mist = True
sc.world.mist_settings.start = 3; sc.world.mist_settings.depth = 50; sc.world.mist_settings.falloff = 'LINEAR'
mx = cn.new('CompositorNodeMixRGB'); mx.blend_type = 'MIX'
mx.inputs[2].default_value = (0.03, 0.045, 0.09, 1) if LOOK == 'night' else (0.6, 0.65, 0.75, 1)
mm2 = cn.new('CompositorNodeMath'); mm2.operation = 'MULTIPLY'; mm2.inputs[1].default_value = 0.85
ct.links.new(rl.outputs['Mist'], mm2.inputs[0]); ct.links.new(mm2.outputs[0], mx.inputs['Fac'])
ct.links.new(src, mx.inputs[1]); src = mx.outputs['Image']
if LOOK == 'night' and GRADE > 0:
    # day-for-night: lit like a low moon, then pulled down and cooled; lights keep their warmth (they are far above 1)
    cb = cn.new('CompositorNodeColorBalance'); cb.correction_method = 'LIFT_GAMMA_GAIN'
    cb.lift = (0.97, 0.98, 1.02); cb.gamma = (0.88, 0.93, 1.04); cb.gain = (0.26, 0.31, 0.46)
    mix = cn.new('CompositorNodeMixRGB'); mix.inputs['Fac'].default_value = GRADE
    ct.links.new(src, mix.inputs[1]); ct.links.new(src, cb.inputs['Image']); ct.links.new(cb.outputs['Image'], mix.inputs[2])
    src = mix.outputs['Image']
ct.links.new(src, gl.inputs['Image']); ct.links.new(gl.outputs['Image'], comp.inputs['Image'])

# where the event lands in the frame (for the 2D overlay: rings, labels)
from bpy_extras.object_utils import world_to_camera_view
bpy.context.view_layer.update()
pv = world_to_camera_view(sc, co, ev.location)
json.dump({'event_xy': [pv.x, 1 - pv.y], 'event_depth_km': pv.z, 'cam': CAM, 'target': TGT, 'lens': LENS},
          open(os.path.splitext(os.path.abspath(OUT))[0] + '.json', 'w'))
sc.render.filepath = os.path.abspath(OUT); sc.render.image_settings.file_format = 'PNG'
bpy.ops.render.render(write_still=True)
print('RENDERED', OUT)
