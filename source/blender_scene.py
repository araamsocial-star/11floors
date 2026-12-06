#!/usr/bin/env python3
"""Build the typical-floor scene in Blender (bpy) from model.json + plan.json
and render a first-person walkthrough video."""
import bpy, json, math, os, sys, random
from mathutils import Vector, Euler

W = '/workspace'
M = json.load(open(f'{W}/model.json'))
P = json.load(open(f'{W}/plan.json'))
H = M['height']
DOOR_H = 2.1
EYE = 1.55
FPS = 24
SPEED = 1.5            # m/s camera speed
MAXF = int(os.environ.get('MAXF', '600'))
RES = (720, 405)
OUT = f'{W}/frames'

# ---------------- scene reset ----------------
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

rooms = {(r['unit'], r['name']): r for r in M['rooms']}
plan_rooms = {(u['id'], r['name']): r for u in P['units'] for r in u['rooms']}
def rc(unit, name):
    r = plan_rooms.get((unit, name)) or rooms.get((unit, name))
    return ((r['x0']+r['x1'])/2, (r['z0']+r['z1'])/2, r)

# ---------------- materials ----------------
def mat(name, color, rough=.75, metal=0.0, emit=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit > 0:
        b.inputs['Emission Color'].default_value = (*color, 1)
        b.inputs['Emission Strength'].default_value = emit
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        m.blend_method = 'BLEND'
    return m

def checker_mat(name, c1, c2, scale=.55, rough=.5):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes.get('Principled BSDF')
    b.inputs['Roughness'].default_value = rough
    chk = nt.nodes.new('ShaderNodeTexChecker')
    chk.inputs['Color1'].default_value = (*c1, 1)
    chk.inputs['Color2'].default_value = (*c2, 1)
    chk.inputs['Scale'].default_value = scale
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Object'], chk.inputs['Vector'])
    nt.links.new(chk.outputs['Color'], b.inputs['Base Color'])
    return m

MT = {
 'wall':     mat('wall', (.93,.88,.76), .85),
 'wallp':    mat('wallp', (.88,.82,.68), .85),
 'ceil':     mat('ceil', (.97,.95,.90), .9),
 'floor':    checker_mat('floor', (.82,.70,.48), (.66,.53,.34), .5),
 'wood_fl':  checker_mat('wood_fl', (.58,.36,.16), (.46,.26,.09), 1.1),
 'kit_fl':   checker_mat('kit_fl', (.62,.72,.74), (.48,.60,.62), .45),
 'bath_fl':  checker_mat('bath_fl', (.52,.72,.82), (.38,.58,.70), .5),
 'pass_fl':  checker_mat('pass_fl', (.74,.60,.36), (.60,.46,.26), .45),
 'wood':     mat('wood', (.48,.27,.10), .55),
 'wood_d':   mat('wood_d', (.38,.19,.07), .5),
 'fabric':   mat('fabric', (.16,.34,.60), .95),
 'fabric2':  mat('fabric2', (.66,.36,.18), .95),
 'dark':     mat('dark', (.10,.11,.13), .4),
 'white':    mat('white', (.95,.95,.94), .6),
 'porcelain':mat('porcelain', (.97,.97,.96), .15),
 'marble':   mat('marble', (.90,.91,.93), .25),
 'metal':    mat('metal', (.60,.64,.68), .35, .8),
 'steel':    mat('steel', (.55,.58,.62), .3, .9),
 'ac':       mat('ac', (.94,.95,.96), .35),
 'geyser':   mat('geyser', (.78,.82,.87), .3, .4),
 'leaf':     mat('leaf', (.18,.48,.14), .8),
 'soil':     mat('soil', (.24,.17,.12), 1),
 'rug':      mat('rug', (.66,.24,.16), 1),
 'mat':      mat('mat', (.32,.24,.14), 1),
 'glass':    mat('glass', (.75,.85,.90), .05, alpha=.14),
 'screen':   mat('screen', (.03,.08,.18), .2, emit=.6),
 'lamp':     mat('lamp', (1,.93,.78), .3, emit=4),
 'tube':     mat('tube', (1,.96,.85), .3, emit=6),
 'door':     mat('door', (.66,.44,.20), .55),
 'liftdoor': mat('liftdoor', (.70,.73,.76), .25, .85),
 'conc':     mat('conc', (.60,.59,.57), .95),
 'grass':    mat('grass', (.24,.46,.16), 1),
 'red':      mat('red', (.68,.08,.08), .7),
}

# ---------------- helpers ----------------
def box(x0, y0, z0, x1, y1, z1, m):
    """axis-aligned box from model-space coords (y=model z)"""
    bpy.ops.mesh.primitive_cube_add(size=2)
    o = bpy.context.active_object
    o.scale.x = max((x1-x0)/2, 1e-4)
    o.scale.y = max((y1-y0)/2, 1e-4)
    o.scale.z = max((z1-z0)/2, 1e-4)
    o.location = ((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)
    o.data.materials.append(m)
    return o

def cyl(x, y, z, r, h, m, seg=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=h)
    o = bpy.context.active_object
    o.location = (x, y, z)
    o.data.materials.append(m)
    return o

def slab_floor(x0, z0, x1, z1, m, top=0.0, th=.1):
    return box(x0, z0, top-th, x1, z1, top, m)

# ---------------- ground ----------------
box(-30, -30, -.5, 100, 60, -.06, MT['conc'])
box(-6, -24, -.07, 70, 30, -.04, MT['grass'])
box(-2, 7.5, -.05, 60, 11.0, -.035, MT['conc'])   # road strip

# ---------------- floors / ceilings ----------------
FL = {'KIT': MT['kit_fl']}
def floor_mat(r):
    n = r['name']
    if n == 'KIT': return MT['kit_fl']
    if n.startswith('TOI'): return MT['bath_fl']
    if n.startswith('BED'): return MT['wood_fl']
    if n == 'FOYER': return MT['pass_fl']
    return MT['floor']

for r in M['rooms']:
    slab_floor(r['x0'], r['z0'], r['x1'], r['z1'], floor_mat(r))
    box(r['x0'], r['z0'], H, r['x1'], r['z1'], H+.1, MT['ceil'])   # room ceiling
for key in ('passage','lobbyE','coreA','coreB'):
    b = M[key]
    slab_floor(b['x0'], b['z0'], b['x1'], b['z1'], MT['pass_fl'])
    box(b['x0'], b['z0'], H, b['x1'], b['z1'], H+.1, MT['ceil'])

# ---------------- walls with openings ----------------
def wall_boxes(axis, pos, a0, a1, t, opens):
    WB = -.06   # walls start below floor top so the base junction is sealed
    def seg(s0, s1, z0, z1):
        if s1 - s0 < 1e-3 or z1 - z0 < 1e-3: return
        if axis == 'h': box(s0, pos-t/2, z0, s1, pos+t/2, z1, MT['wall'] if t>.18 else MT['wallp'])
        else:           box(pos-t/2, s0, z0, pos+t/2, s1, z1, MT['wall'] if t>.18 else MT['wallp'])
    cur = a0
    for o in sorted(opens, key=lambda o: o['c']):
        s0, s1 = o['c']-o['w']/2, o['c']+o['w']/2
        s0, s1 = max(s0, a0), min(s1, a1)
        if s0 > cur: seg(cur, s0, WB, H)
        if o['kind'] == 'window':
            sill = o.get('sill', .9); wh = o.get('wh', 1.2)
            seg(s0, s1, WB, sill)
            seg(s0, s1, sill+wh, H)
            if axis == 'h': box(s0, pos-.02, sill, s1, pos+.02, sill+wh, MT['glass'])
            else:           box(pos-.02, s0, sill, pos+.02, s1, sill+wh, MT['glass'])
        else:
            seg(s0, s1, DOOR_H, H)
        cur = s1
    if cur < a1: seg(cur, a1, WB, H)

for w in M['walls']:
    wall_boxes(w['axis'], w['pos'], w['a0'], w['a1'], w['t'], w.get('open', []))

# ---------------- chajjas ----------------
for ch in M['chajjas']:
    e, pos, a0, a1 = ch['edge'], ch['pos'], ch['a0'], ch['a1']
    d = .65
    if e in ('N','S'):
        y0 = pos - d if e == 'N' else pos
        box(a0, y0, 2.32, a1, y0+d, 2.44, MT['conc'])
    else:
        x0 = pos - d if e == 'W' else pos
        box(x0, a0, 2.32, x0+d, a1, 2.44, MT['conc'])

# ---------------- cores: stairs + lifts ----------------
def stair(x0, z0, x1, z1, n, rise, run, m=MT['conc']):
    for i in range(n):
        box(x0, z0+i*run, 0, x1, z0+(i+1)*run, (i+1)*rise, m)
def lift(x0, z0, x1, z1, label):
    cx, cy = (x0+x1)/2, (z0+z1)/2
    box(x0, z0, -.06, x1, z1, H, MT['wall'])
    box(x0+.1, z0+.1, 0, x1-.1, z1-.1, H-.1, MT['dark'])
    # door face on north (toward passage)
    box(x0+.15, z0-.06, 0, x0+.55, z0+.12, DOOR_H, MT['liftdoor'])
    box(x1-.55, z0-.06, 0, x1-.15, z0+.12, DOOR_H, MT['liftdoor'])
    bpy.ops.object.text_add()
    t = bpy.context.active_object
    t.data.body = label
    t.data.size = .22
    t.data.extrude = .01
    t.location = (cx, z0-.1, 2.3)
    t.rotation_euler = Euler((math.radians(90), 0, math.radians(180)))
    t.data.materials.append(MT['dark'])

cA, cB = M['coreA'], M['coreB']
stair(24.45, 6.35, 25.95, 9.4, 9, .31, .34)
lift(26.05, 8.1, 27.6, 10.05, 'LIFT')
stair(42.3, 8.5, 44.5, 10.0, 5, .31, .3)
lift(40.1, 8.35, 42.0, 10.05, 'STRETCHER LIFT')

# ---------------- furniture ----------------
STRUCTURAL = {o.name for o in bpy.data.objects if o.type == 'MESH'}

def fan(x, y):
    cyl(x, y, H-.16, .025, .32, MT['metal'], 8)
    cyl(x, y, H-.34, .11, .1, MT['dark'], 12)
    for i in range(3):
        a = i*2.094 + .5
        b = box(x-.39, y-.065, H-.41, x+.39, y+.065, H-.39, MT['wood'])
        b.rotation_euler = Euler((0, 0, a))
        b.location = (x + math.cos(a)*.44, y + math.sin(a)*.44, H-.40)

def ac_unit(x, y, rot):
    o = box(x-.42, y-.12, 2.14, x+.42, y+.12, 2.42, MT['ac'])
    o.rotation_euler = Euler((0, 0, rot))

def furnish_living(r):
    x0, z0, x1, z1 = r['x0'], r['z0'], r['x1'], r['z1']
    cx, cz = (x0+x1)/2, (z0+z1)/2
    w, d = x1-x0, z1-z0
    sw = min(2.3, max(1.6, w*.55))
    # sofa along south wall
    if d >= 2.4:
        box(cx-sw/2, z1-.9, .01, cx+sw/2, z1-.06, .52, MT['fabric'])
        box(cx-sw/2, z1-.28, .5, cx+sw/2, z1-.06, 1.0, MT['fabric'])
        box(cx-sw/2, z1-.9, .01, cx-sw/2+.16, z1-.06, .82, MT['fabric2'])
        box(cx+sw/2-.16, z1-.9, .01, cx+sw/2, z1-.06, .82, MT['fabric2'])
        # coffee table with legs
        for lx in (-.42, .42):
            for ly in (-.18, .18):
                box(cx+lx-.03, cz+ly-.03, 0, cx+lx+.03, cz+ly+.03, .4, MT['wood_d'])
        box(cx-.5, cz-.25, .4, cx+.5, cz+.25, .46, MT['wood_d'])
        # rug
        box(cx-1.2, cz-.9, .012, cx+1.2, cz+.9, .028, MT['rug'])
        # tv unit on north wall
        box(cx-.75, z0+.1, .01, cx+.75, z0+.5, .62, MT['wood_d'])
        box(cx-.7, z0+.16, 1.0, cx+.7, z0+.2, 1.62, MT['dark'])
        box(cx-.66, z0+.2, 1.04, cx+.66, z0+.22, 1.58, MT['screen'])
        ac_unit(cx, z0+.16, 0)
        # plant
        cyl(x1-.35, z0+.4, .18, .15, .36, MT['marble'])
        cyl(x1-.35, z0+.4, .7, .02, .8, MT['leaf'], 8)
        cyl(x1-.35, z0+.4, 1.1, .16, .1, MT['leaf'], 8)
    fan(cx, cz)

def furnish_bed(r):
    x0, z0, x1, z1 = r['x0'], r['z0'], r['x1'], r['z1']
    cx, cz = (x0+x1)/2, (z0+z1)/2
    w, d = x1-x0, z1-z0
    bw = min(1.6, w-.9); bl = 2.0
    by = z0 + bl/2 + .12
    box(cx-bw/2-.04, by-bl/2-.04, .02, cx+bw/2+.04, by+bl/2+.04, .32, MT['wood_d'])
    box(cx-bw/2-.08, by-bl/2-.08, .32, cx+bw/2+.08, by-bl/2+.02, 1.0, MT['wood_d'])
    box(cx-bw/2+.05, by-bl/2+.05, .32, cx+bw/2-.05, by+bl/2-.15, .46, MT['white'])
    box(cx-bw/2+.05, by+bl/2-.7, .4, cx+bw/2-.05, by+bl/2-.15, .54, MT['fabric2'])
    box(cx-bw/2+.15, by+.2, .42, cx+bw/2-.15, by+.75, .56, MT['red'])
    for s in (-1, 1):
        nx = cx + s*(bw/2+.32)
        box(nx-.2, by-.22, .02, nx+.2, by+.22, .5, MT['wood'])
        cyl(nx, by, .62, .05, .26, MT['metal'], 10)
        cyl(nx, by, .8, .09, .16, MT['lamp'], 12)
    # wardrobe on east wall
    ww = min(1.8, d-.5)
    box(x1-.62, cz-ww/2, .02, x1-.06, cz+ww/2, 2.25, MT['wood_d'])
    for i in (1, 2):
        box(x1-.34, cz-ww/2+i*ww/3-.008, .15, x1-.30, cz-ww/2+i*ww/3+.008, 2.2, MT['metal'])
    ac_unit(cx, z0+.14, 0)
    fan(cx, cz)

def furnish_kit(r):
    x0, z0, x1, z1 = r['x0'], r['z0'], r['x1'], r['z1']
    w = x1-x0
    L = min(w-.5, 2.4)
    box(x0+.2, z0+.06, .02, x0+.2+L, z0+.68, .82, MT['marble'])
    box(x0+.14, z0+.0, .82, x0+.26+L, z0+.74, .86, MT['marble'])
    box(x0+.2, z0+.06, 1.5, x0+.2+L, z0+.42, 2.25, MT['wood_d'])
    box(x0+.2+L*.35-.27, z0+.14, .86, x0+.2+L*.35+.27, z0+.6, .9, MT['steel'])
    cyl(x0+.2+L*.35, z0+.24, 1.0, .018, .3, MT['metal'], 10)
    box(x0+.2+L*.72-.3, z0+.14, .86, x0+.2+L*.72+.3, z0+.6, .89, MT['dark'])
    box(x0+.2+L*.72-.3, z0+.08, 1.7, x0+.2+L*.72+.3, z0+.48, 2.2, MT['steel'])
    if w > 2.0:
        box(x1-.76, z0+.08, .02, x1-.08, z0+.74, 1.85, MT['metal'])

def furnish_toi(r):
    x0, z0, x1, z1 = r['x0'], r['z0'], r['x1'], r['z1']
    cx, cz = (x0+x1)/2, (z0+z1)/2
    # wc on north wall
    box(cx-.19, z0+.12, .02, cx+.19, z0+.68, .3, MT['porcelain'])
    box(cx-.17, z0+.06, .3, cx+.17, z0+.24, .58, MT['porcelain'])
    box(cx-.2, z0+.08, .52, cx+.2, z0+.26, .9, MT['porcelain'])
    # basin west wall on solid pedestal
    cyl(x0+.28, cz, .86, .25, .16, MT['porcelain'], 20)
    box(x0+.14, cz-.1, .02, x0+.42, cz+.1, .78, MT['porcelain'])
    box(x0+.06, cz-.35, 1.1, x0+.09, cz+.35, 1.7, MT['steel'])
    # shower + glass + head
    cyl(x0+.22, z0+.24, .95, .045, 1.9, MT['metal'], 10)
    cyl(x0+.34, z0+.3, 1.86, .09, .05, MT['metal'], 12)
    box(x0+.8, z0+.5, .1, x0+.83, z1-.3, 2.0, MT['glass'])
    box(x0+.35, z0+.35, .03, x0+.75, z0+.75, .05, MT['steel'])
    # geyser + pipe (plumbing)
    cyl(x0+.32, z1-.9, 1.95, .19, .5, MT['geyser'], 16)
    cyl(x0+.32, z1-.9, 1.3, .022, .85, MT['metal'], 10)
    # exhaust fan
    box(cx-.17, z0+.08, H-.62, cx+.17, z0+.13, H-.28, MT['white'])

def furnish_dining(r):
    x0, z0, x1, z1 = r['x0'], r['z0'], r['x1'], r['z1']
    cx, cz = (x0+x1)/2, (z0+z1)/2
    w, d = x1-x0, z1-z0
    if d <= .85:
        box(x0+.2, cz-.26, .5, x1-.2, cz+.26, .95, MT['marble'])
        box(x0+.22, cz-.24, .02, x1-.22, cz+.24, .5, MT['wood_d'])
        for s in (-.5, .5):
            cyl(cx+s, cz-.45 if cz < (z0+z1)/2 else cz+.45, .31, .15, .62, MT['fabric2'], 12)
    else:
        box(cx-.6, cz-.4, .68, cx+.6, cz+.4, .76, MT['wood_d'])
        for sx in (-.48, .48):
            for sy in (-.28, .28):
                box(cx+sx-.035, cz+sy-.035, .02, cx+sx+.035, cz+sy+.035, .68, MT['wood_d'])
        for s in (-.32, .32):
            box(cx+s-.2, cz-.85, .02, cx+s+.2, cz-.45, .47, MT['fabric'])
            box(cx+s-.2, cz-.85, .47, cx+s+.2, cz-.63, .92, MT['fabric'])
            box(cx+s-.2, cz+.45, .02, cx+s+.2, cz+.85, .47, MT['fabric'])
            box(cx+s-.2, cz+.63, .47, cx+s+.2, cz+.85, .92, MT['fabric'])

def furnish_foyer(r):
    x0, z0, x1, z1 = r['x0'], r['z0'], r['x1'], r['z1']
    cx, cz = (x0+x1)/2, (z0+z1)/2
    box(cx-.5, cz-.3, .012, cx+.5, cz+.3, .03, MT['mat'])
    if z1-z0 > 1.0:
        box(cx-.45, z0+.06, .02, cx+.45, z0+.36, .55, MT['wood'])

for (unit, name), r in plan_rooms.items():
    n = name
    if n == 'LIVING': furnish_living(r)
    elif n.startswith('BED'): furnish_bed(r)
    elif n == 'KIT': furnish_kit(r)
    elif n.startswith('TOI'): furnish_toi(r)
    elif n == 'DINING': furnish_dining(r)
    elif n == 'FOYER': furnish_foyer(r)

# ---------------- edge bevel for realism ----------------
# structural boxes (walls/floors/ground) stay sharp; furniture gets beveled.
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ob.name not in STRUCTURAL:
        bev = ob.modifiers.new('bev', 'BEVEL')
        bev.width = .012
        bev.segments = 2
        bev.limit_method = 'ANGLE'
        bev.angle_limit = math.radians(50)

# ---------------- lights ----------------
def area_light(x, y, z, size, power):
    L = bpy.data.lights.new('al', type='AREA')
    L.energy = power; L.size = size; L.color = (1, .93, .8)
    L.diffuse_factor = 1.0
    o = bpy.data.objects.new('al', L)
    o.location = (x, y, z)
    scn.collection.objects.link(o)
    # emissive fixture disc
    cyl(x, y, H-.07, .13, .05, MT['lamp'], 12)

for (unit, name), r in plan_rooms.items():
    cx, cz = (r['x0']+r['x1'])/2, (r['z0']+r['z1'])/2
    area_light(cx, cz, H-.15, .5, 22 if not name.startswith('BED') else 16)

pb = M['passage']
x = 2.0
while x < 44.3:
    box(x-.55, 10.885, H-.14, x+.55, 10.935, H-.09, MT['tube'])
    area_light(x, 10.91, H-.35, .4, 14)
    x += 3.2
for key in ('lobbyE','coreA','coreB'):
    b = M[key]
    area_light((b['x0']+b['x1'])/2, (b['z0']+b['z1'])/2, H-.15, .4, 20)

sun = bpy.data.lights.new('sun', type='SUN')
sun.energy = 1.1
sun.angle = math.radians(2.5)
so = bpy.data.objects.new('sun', sun)
so.rotation_euler = Euler((math.radians(55), 0, math.radians(215)))
scn.collection.objects.link(so)

# world sky
wld = bpy.data.worlds.new('w'); scn.world = wld
wld.use_nodes = True
bg = wld.node_tree.nodes['Background']
sky = wld.node_tree.nodes.new('ShaderNodeTexSky')
sky.sky_type = 'SINGLE_SCATTERING'
sky.sun_disc = False
sky.sun_elevation = math.radians(35)
wld.node_tree.links.new(sky.outputs['Color'], bg.inputs['Color'])
bg.inputs['Strength'].default_value = .14

# notice board in passage
box(32.9, 10.30, 1.0, 35.1, 10.38, 2.2, MT['dark'])

# ---------------- camera path ----------------
way = [
    (45.2, 12.3), (44.6, 10.95), (41.5, 10.91), (38.4, 10.91),
    rc('U01','LIVING')[:2], (38.5, 10.6),
    (34, 10.91), (29.5, 10.91), (26.0, 10.4),
    (21.8, 10.91), (20.4, 11.6), rc('U05','LIVING')[:2], (20.5, 11.0),
    (16, 10.91), (11, 10.91), (8.6, 11.3), rc('U07','LIVING')[:2],
    (6.0, 10.91), rc('U08','LIVING')[:2],
]
way = [tuple(p[:2]) for p in way]
way += [way[-1]] * 4   # hold the last pose briefly

# dense polyline (linear) + light corner smoothing
pts = []
for i in range(len(way)-1):
    for k in range(16):
        a, b = way[i], way[i+1]
        pts.append((a[0]+(b[0]-a[0])*k/16, a[1]+(b[1]-a[1])*k/16))
pts.append(way[-1])
for _ in range(2):     # moving-average rounds corners slightly
    sm = []
    for i in range(len(pts)):
        lo, hi = max(0, i-4), min(len(pts), i+5)
        sm.append((sum(p[0] for p in pts[lo:hi])/(hi-lo), sum(p[1] for p in pts[lo:hi])/(hi-lo)))
    pts = sm
dists = [0.0]
for i in range(1, len(pts)):
    dists.append(dists[-1] + math.dist(pts[i], pts[i-1]))
total = dists[-1]
n_frames = min(int(total / SPEED * FPS), MAXF)
print(f'path length {total:.1f} m -> {n_frames} frames @ {FPS}fps = {n_frames/FPS:.1f}s', flush=True)

def sample(s):
    s = max(0.0, min(s, total))
    lo, hi = 0, len(dists)-1
    while lo < hi:
        mid = (lo+hi)//2
        if dists[mid] < s: lo = mid+1
        else: hi = mid
    i = max(1, lo)
    f = (s-dists[i-1])/max(dists[i]-dists[i-1], 1e-6)
    a, b = Vector((pts[i-1][0], pts[i-1][1], EYE)), Vector((pts[i][0], pts[i][1], EYE))
    return a.lerp(b, f)

# ---------------- render settings ----------------
scn.render.engine = 'CYCLES'
scn.cycles.device = 'CPU'
scn.cycles.samples = 12
scn.cycles.use_adaptive_sampling = True
scn.cycles.adaptive_threshold = .05
scn.cycles.max_bounces = 4
scn.cycles.diffuse_bounces = 2
scn.cycles.glossy_bounces = 2
scn.cycles.transmission_bounces = 3
scn.cycles.transparent_max_bounces = 8
scn.cycles.sample_clamp_indirect = 5.0
scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = RES
scn.render.fps = FPS
scn.render.image_settings.file_format = 'PNG'
scn.render.filepath = f'{OUT}/f'
scn.view_settings.view_transform = 'Standard'
scn.view_settings.exposure = -0.45
scn.view_settings.look = 'None'
scn.render.use_persistent_data = True

cam_data = bpy.data.cameras.new('cam')
cam_data.lens = 21
cam = bpy.data.objects.new('cam', cam_data)
scn.collection.objects.link(cam)
scn.camera = cam

prev_q = None
for f in range(n_frames):
    s = f / FPS * SPEED
    pos = sample(s)
    look = sample(s + 1.6)
    look.z = EYE + .12
    d = look - pos
    q = d.to_track_quat('-Z', 'Y')
    if prev_q is not None:
        q = prev_q.slerp(q, .18)
    prev_q = q.copy()
    bob = math.sin(f/FPS*2*math.pi*1.8) * .012
    cam.location = (pos.x, pos.y, EYE + bob)
    cam.rotation_mode = 'QUATERNION'
    cam.rotation_quaternion = q
    cam.keyframe_insert('location', frame=f)
    cam.keyframe_insert('rotation_quaternion', frame=f)

mode = sys.argv[-1] if sys.argv else 'all'
if mode == 'stills':
    import time
    os.makedirs(f'{W}/stills', exist_ok=True)
    heroes = [
        ('passage',  (42.0, 11.4), (10.0, 10.91)),
        ('core',     (27.2, 10.6), (25.2, 8.6)),
        ('u01living',(37.2, 5.4),  (38.6, 8.6)),
        ('u01kit',   None, None),
        ('u05living',None, None),
        ('u07living',None, None),
        ('u08living',None, None),
        ('u02living',None, None),
    ]
    scn.render.resolution_x, scn.render.resolution_y = 1280, 720
    scn.cycles.samples = 24
    scn.cycles.adaptive_threshold = .03
    cam_data.lens = 24
    cam.animation_data_clear()
    for name, pos, tgt in heroes:
        if pos is None:
            try:
                r = plan_rooms[({'u01kit':('U01','KIT'),'u05living':('U05','LIVING'),
                                 'u07living':('U07','LIVING'),'u08living':('U08','LIVING'),
                                 'u02living':('U02','LIVING')}[name])]
            except KeyError:
                continue
            x0, z0, x1, z1 = r['x0'], r['z0'], r['x1'], r['z1']
            cx, cz = (x0+x1)/2, (z0+z1)/2
            pos = (cx, cz - (z1-z0)*.1)
            tgt = (cx, z1 - .5)
        p = Vector((pos[0], pos[1], EYE))
        t = Vector((tgt[0], tgt[1], 1.15))
        cam.location = p
        cam.rotation_mode = 'QUATERNION'
        cam.rotation_quaternion = (t-p).to_track_quat('-Z','Y')
        scn.frame_set(1)
        t0 = time.time()
        scn.render.filepath = f'{W}/stills/{name}'
        bpy.ops.render.render(write_still=True)
        print(f'STILL {name} {time.time()-t0:.1f}s', flush=True)
elif mode == 'test':
    for f in (n_frames//3, n_frames//2, 2*n_frames//3):
        scn.frame_set(f)
        import time; t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f'TESTFRAME {f} took {time.time()-t0:.1f}s', flush=True)
else:
    scn.frame_start = 0
    scn.frame_end = n_frames-1
    bpy.ops.render.render(animation=True)
print(f'DONE frames={n_frames}', flush=True)
