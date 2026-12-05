#!/usr/bin/env python3
"""Build final model.json: walls with openings, doors, windows, cores,
lobbies, chajjas — from plan.json rooms. All coordinates in meters.
X = east, Z = south. Wall thickness included via centerlines."""
import json, math

plan = json.load(open('/workspace/plan.json'))
S = plan['scale']
WALL_INT = 0.15
WALL_EXT = 0.23
H = 3.0          # wall height
DOOR_W = 0.95
DOOR_TOI = 0.75
DOOR_H = 2.1
WIN_SILL = 0.9
WIN_H = 1.3
PASSAGE = (10.15, 11.67)   # z band
PASS_X = (0.0, 44.65)
PERIM = dict(x0=0.0, z0=0.0, x1=60.69, z1=20.22)

units = plan['units']

# ---------- helper geometry ----------
def span_overlap(a0, a1, b0, b1):
    return min(a1, b1) - max(a0, b0)

# foyers to add: (unit, x0,z0,x1,z1, door_to_room, room_name)
FOYERS = {
    'U04': dict(x0=35.2, z0=11.82, x1=37.2, z1=13.04, room='DINING'),
    'U05': dict(x0=19.4, z0=11.82, x1=21.4, z1=12.30, room='LIVING'),
    'U06': dict(x0=23.4, z0=11.82, x1=25.4, z1=12.30, room='LIVING'),
    'U07': dict(x0=7.6,  z0=11.82, x1=9.6,  z1=12.38, room='DINING'),
}
# entry lobby east (serves U02 and U03)
LOBBY_E = dict(x0=44.65, z0=10.15, x1=45.8, z1=14.45)

# stretch/shift living rooms to reach passage band (entry side)
# (room, side, target edge coordinate)
STRETCH = {
    'U01': ('LIVING', 'S', PASSAGE[0] - 0.15),
    'U08': ('LIVING', 'S', PASSAGE[1] + 0.15),
    'U09': ('LIVING', 'S', PASSAGE[0] - 0.15),
    'U10': ('LIVING', 'S', PASSAGE[0] - 0.15),
}
for uid, (rname, side, target) in STRETCH.items():
    u = next(x for x in units if x['id'] == uid)
    r = next(r for r in u['rooms'] if r['name'] == rname)
    if side == 'S':
        cur = r['z1']
        if abs(cur - target) > 0.01:
            # shift if room extends past target, else grow edge
            if cur > target + 0.05:
                sh = round(cur - target, 2)
                r['z0'] = round(r['z0'] - sh, 2); r['z1'] = round(r['z1'] - sh, 2)
            else:
                r['z1'] = round(target, 2)
    # clamp within unit bounds
    r['z0'] = max(r['z0'], u['bounds'][1]); r['z1'] = min(r['z1'], u['bounds'][3])

for uid, f in FOYERS.items():
    u = next(x for x in units if x['id'] == uid)
    u['rooms'].append(dict(name='FOYER', x0=f['x0'], z0=f['z0'], x1=f['x1'], z1=f['z1']))

# ---------- collect all rooms ----------
allrooms = []  # {unit, name, rect}
for u in units:
    for r in u['rooms']:
        allrooms.append(dict(unit=u['id'], uname=u['name'], utype=u['type'],
                             name=r['name'], x0=r['x0'], z0=r['z0'], x1=r['x1'], z1=r['z1']))

def edges(r):
    return dict(N=(r['z0'], r['x0'], r['x1'], 'h'), S=(r['z1'], r['x0'], r['x1'], 'h'),
                E=(r['x1'], r['z0'], r['z1'], 'v'), W=(r['x0'], r['z0'], r['z1'], 'v'))

def room_at(x, z):
    for r in allrooms:
        if r['x0'] - 0.01 <= x <= r['x1'] + 0.01 and r['z0'] - 0.01 <= z <= r['z1'] + 0.01:
            return r
    return None

# ---------- openings ----------
# interior doors between rooms of same unit sharing an edge
door_list = []   # {unit, a, b, edge, c, w}
windows = []     # {unit, room, edge, c, w}
entry_doors = [] # {unit, room, edge, c, w}

# neighbor lookup: rooms abutting across an edge (gap <= wall thickness)
def abut(room, edge, tol=0.55):
    pos, a0, a1, ax = edges(room)[edge]
    out = []
    for r in allrooms:
        if r is room: continue
        if ax == 'h':
            if edge == 'N' and abs(r['z1'] - pos) < tol and span_overlap(a0, a1, r['x0'], r['x1']) > 0.3:
                out.append((r, span_overlap(a0, a1, r['x0'], r['x1'])))
            if edge == 'S' and abs(r['z0'] - pos) < tol and span_overlap(a0, a1, r['x0'], r['x1']) > 0.3:
                out.append((r, span_overlap(a0, a1, r['x0'], r['x1'])))
        else:
            if edge == 'W' and abs(r['x1'] - pos) < tol and span_overlap(a0, a1, r['z0'], r['z1']) > 0.3:
                out.append((r, span_overlap(a0, a1, r['z0'], r['z1'])))
            if edge == 'E' and abs(r['x0'] - pos) < tol and span_overlap(a0, a1, r['z0'], r['z1']) > 0.3:
                out.append((r, span_overlap(a0, a1, r['z0'], r['z1'])))
    return out

NO_DOOR = {frozenset(p) for p in [('KIT', 'BED-1'), ('KIT', 'BED-2'), ('KIT', 'BED-3'),
                                  ('TOI-1', 'TOI-2'), ('TOI-2', 'TOI-3'), ('TOI-3', 'TOI-4'),
                                  ('TOI-1', 'TOI-3'), ('TOI-2', 'TOI-4'), ('DINING', 'BED-1'),
                                  ('DINING', 'BED-2'), ('DINING', 'BED-3'), ('FOYER', 'KIT'),
                                  ('FOYER', 'TOI-1'), ('FOYER', 'TOI-2')]}
seen_pairs = set()
for r in allrooms:
    for edge in ('N', 'S', 'E', 'W'):
        for (other, ov) in abut(r, edge):
            key = (r['unit'], frozenset([r['name'], other['name']]), edge if r['name'] < other['name'] else edge)
            pk = (r['unit'], tuple(sorted([r['name'], other['name']])))
            if pk in seen_pairs: continue
            same_unit = r['unit'] == other['unit']
            if not same_unit: continue
            if frozenset([r['name'], other['name']]) in NO_DOOR: continue
            # door width by room types
            tt = {r['name'], other['name']}
            w = DOOR_TOI if ('TOI' in r['name'] and 'TOI' in other['name']) else DOOR_W
            if 'TOI' in tt and ('FOYER' in tt): continue
            seen_pairs.add(pk)
            # door center = center of shared span
            pos, a0, a1, ax = edges(r)[edge]
            if ax == 'h':
                lo, hi = max(a0, other['x0']), min(a1, other['x1'])
            else:
                lo, hi = max(a0, other['z0']), min(a1, other['z1'])
            c = (lo + hi) / 2
            w = min(w, (hi - lo) - 0.2)
            if w < 0.6: continue
            door_list.append(dict(unit=r['unit'], a=r['name'], b=other['name'], edge=edge, c=round(c, 2), w=round(w, 2)))

# connectivity check per unit (BFS from LIVING via doors), add fallback doors
def unit_rooms(uid):
    return [r for r in allrooms if r['unit'] == uid]

for u in units:
    uid = u['id']
    rs = unit_rooms(uid)
    names = [r['name'] for r in rs]
    adj = {n: set() for n in names}
    for d in door_list:
        if d['unit'] == uid:
            adj[d['a']].add(d['b']); adj[d['b']].add(d['a'])
    seen = {'LIVING'}
    stack = ['LIVING']
    while stack:
        cur = stack.pop()
        for nb in adj[cur]:
            if nb not in seen:
                seen.add(nb); stack.append(nb)
    for n in names:
        if n in seen or n == 'FOYER': continue
        # fallback: connect to nearest connected room sharing an edge
        r = next(x for x in rs if x['name'] == n)
        best = None
        for edge in ('N', 'S', 'E', 'W'):
            for (other, ov) in abut(r, edge):
                if other['unit'] == uid and other['name'] in seen:
                    pos, a0, a1, ax = edges(r)[edge]
                    if ax == 'h':
                        lo, hi = max(a0, other['x0']), min(a1, other['x1'])
                    else:
                        lo, hi = max(a0, other['z0']), min(a1, other['z1'])
                    c = (lo + hi) / 2
                    w = min(0.9, (hi - lo) - 0.2)
                    if w >= 0.6 and (best is None or ov > best[0]):
                        best = (ov, other['name'], edge, round(c, 2), round(w, 2))
        if best:
            _, other_name, edge, c, w = best
            door_list.append(dict(unit=uid, a=n, b=other_name, edge=edge, c=c, w=w))
            adj[n].add(other_name); adj[other_name].add(n)
            seen.add(n)
            stack2 = [n]
            while stack2:
                cur = stack2.pop()
                for nb in adj[cur]:
                    if nb not in seen:
                        seen.add(nb); stack2.append(nb)

# foyers: door to their room + open to passage
for uid, f in FOYERS.items():
    door_list.append(dict(unit=uid, a='FOYER', b=f['room'],
                          edge='N' if f['room'] in ('DINING', 'LIVING') and uid in ('U04', 'U07', 'U05', 'U06') else 'S',
                          c=round((f['x0'] + f['x1']) / 2, 2), w=DOOR_W))
# fix foyer door edge: door lies on foyer's far edge (z1) for U04/U05/U06/U07
for d in door_list:
    if d['a'] == 'FOYER' or d['b'] == 'FOYER':
        d['edge'] = 'S'
        d['c'] = round((FOYERS[d['unit']]['x0'] + FOYERS[d['unit']]['x1']) / 2, 2)
for uid, f in FOYERS.items():
    door_list.append(dict(unit=uid, a='FOYER', b='_passage', edge='N', c=round((f['x0'] + f['x1']) / 2, 2), w=1.1))

# entry doors (direct living-edge entries)
for uid, (rname, side, target) in STRETCH.items():
    u = next(x for x in units if x['id'] == uid)
    r = next(r for r in u['rooms'] if r['name'] == rname)
    c = (r['x0'] + r['x1']) / 2
    entry_doors.append(dict(unit=uid, room=rname, edge='S', c=round(c, 2), w=1.05))
# U02 & U03 via lobby E
u02 = next(x for x in units if x['id'] == 'U02')
liv02 = next(r for r in u02['rooms'] if r['name'] == 'LIVING')
entry_doors.append(dict(unit='U02', room='LIVING', edge='W', c=round((liv02['z0'] + liv02['z1']) / 2, 2), w=1.05))
u03 = next(x for x in units if x['id'] == 'U03')
liv03 = next(r for r in u03['rooms'] if r['name'] == 'LIVING')
entry_doors.append(dict(unit='U03', room='LIVING', edge='N', c=round(liv03['x0'] + 0.55, 2), w=0.95))

# windows on exterior edges (nothing abuts and edge not facing common areas)
def is_exterior(room, edge):
    return (not abut(room, edge, tol=0.5)) and (not faces_common(room, edge))

faces_common_DEFINED_LATER = True
def faces_common(room, edge):
    pos, a0, a1, ax = edges(room)[edge]
    # outward zone 1.5m deep
    if ax == 'h':
        zz = (pos - 1.5, pos) if edge == 'N' else (pos, pos + 1.5)
        xx = (a0, a1)
    else:
        xx = (pos - 1.5, pos) if edge == 'W' else (pos, pos + 1.5)
        zz = (a0, a1)
    p = PASSAGE
    if zz[0] < p[1] and zz[1] > p[0] and xx[0] < PASS_X[1] + 1.2 and xx[1] > PASS_X[0]:
        return True
    le = LOBBY_E
    if xx[0] < le['x1'] and xx[1] > le['x0'] and zz[0] < le['z1'] and zz[1] > le['z0']:
        return True
    for f in FOYERS.values():
        if xx[0] < f['x1'] and xx[1] > f['x0'] and zz[0] < f['z1'] and zz[1] > f['z0']:
            return True
    return False

for r in allrooms:
    if r['name'] in ('FOYER', 'DINING'): continue
    for edge in ('N', 'S', 'E', 'W'):
        pos, a0, a1, ax = edges(r)[edge]
        if abut(r, edge, tol=0.5): continue
        if faces_common(r, edge): continue
        if any(d['unit'] == r['unit'] and d.get('room') == r['name'] and d['edge'] == edge for d in entry_doors): continue
        span = a1 - a0
        if r['name'].startswith('TOI'):
            w = min(0.7, span - 0.6); sill = 1.5; wh = 0.7
        elif r['name'] == 'KIT':
            w = min(1.3, span - 0.8); sill = 1.05; wh = 1.1
        elif r['name'] == 'LIVING':
            w = min(2.2, span - 0.9); sill = 0.6; wh = 1.7
        else:
            w = min(1.6, span - 0.9); sill = 0.8; wh = 1.4
        if w < 0.5: continue
        windows.append(dict(unit=r['unit'], room=r['name'], edge=edge,
                            c=round((a0 + a1) / 2, 2), w=round(w, 2), sill=sill, wh=wh))

# ---------- walls ----------
# wall segment: axis 'h' (constant z) or 'v' (constant x); pos, a0..a1, t, openings
wall_map = {}

def add_wall(axis, pos, a0, a1, t):
    key = (axis, round(pos, 2))
    seg = wall_map.get(key)
    if seg is None:
        wall_map[key] = dict(axis=axis, pos=round(pos, 2), a0=a0, a1=a1, t=t, open=[])
    else:
        seg['a0'] = min(seg['a0'], a0); seg['a1'] = max(seg['a1'], a1)
        seg['t'] = max(seg['t'], t)

def add_open(axis, pos, c, w, kind, sill=0.0, wh=0.0):
    key = (axis, round(pos, 2))
    if key in wall_map:
        wall_map[key]['open'].append(dict(c=round(c, 2), w=round(w, 2), kind=kind, sill=round(sill, 2), wh=round(wh, 2)))

for r in allrooms:
    pos, a0, a1, ax = edges(r)['N']
    add_wall('h', pos, a0, a1, WALL_EXT if is_exterior(r, 'N') else WALL_INT)
    pos, a0, a1, ax = edges(r)['S']
    add_wall('h', pos, a0, a1, WALL_EXT if is_exterior(r, 'S') else WALL_INT)
    pos, a0, a1, ax = edges(r)['W']
    add_wall('v', pos, a0, a1, WALL_EXT if is_exterior(r, 'W') else WALL_INT)
    pos, a0, a1, ax = edges(r)['E']
    add_wall('v', pos, a0, a1, WALL_EXT if is_exterior(r, 'E') else WALL_INT)

# doors: map to wall centerline (between the two rooms)
def door_wall_pos(d):
    rs = [r for r in allrooms if r['unit'] == d['unit'] and r['name'] in (d['a'], d['b'])]
    if len(rs) != 2: return None
    ra, rb = rs
    e = edges(ra)[d['edge']]
    pos, a0, a1, ax = e
    return ax, pos

for d in door_list:
    res = door_wall_pos(d)
    if d['b'] == '_passage':
        f = FOYERS[d['unit']]
        add_open('h', f['z0'], d['c'], d['w'], 'door')
        continue
    if res is None: continue
    ax, pos = res
    add_open(ax, pos, d['c'], d['w'], 'door')
    # niche: facing wall of room b (parallel wall across a small gap)
    ra = next((r for r in allrooms if r['unit'] == d['unit'] and r['name'] == d['a']), None)
    rb = next((r for r in allrooms if r['unit'] == d['unit'] and r['name'] == d['b']), None)
    if ra and rb:
        eo = edges(rb)
        opp = {'N': 'S', 'S': 'N', 'E': 'W', 'W': 'E'}[d['edge']]
        pos2 = eo[opp][0]
        if abs(pos2 - pos) > 0.21 and abs(pos2 - pos) < 1.0:
            add_open(ax, pos2, d['c'], d['w'], 'door')

for d in entry_doors:
    r = next(x for x in allrooms if x['unit'] == d['unit'] and x['name'] == d['room'])
    pos, a0, a1, ax = edges(r)[d['edge']]
    add_open(ax, pos, d['c'], d['w'], 'entry')
    add_wall(ax, pos, a0, a1, WALL_EXT)

for w in windows:
    r = next(x for x in allrooms if x['unit'] == w['unit'] and x['name'] == w['room'])
    pos, a0, a1, ax = edges(r)[w['edge']]
    add_open(ax, pos, w['c'], w['w'], 'window', w['sill'], w['wh'])

walls = []
for seg in wall_map.values():
    if seg['a1'] - seg['a0'] < 0.05: continue
    walls.append(seg)

# ---------- cores, lobbies ----------
CORE_A = dict(x0=24.31, z0=6.0, x1=27.72, z1=10.15)   # stair + passenger lift
CORE_B = dict(x0=39.94, z0=8.23, x1=44.65, z1=10.15)  # stretcher lift + stair
core_walls = []
def rect_walls(rect, openings_side=None):
    x0, z0, x1, z1 = rect['x0'], rect['z0'], rect['x1'], rect['z1']
    out = [dict(axis='h', pos=z0, a0=x0, a1=x1, t=WALL_EXT, open=[]),
           dict(axis='h', pos=z1, a0=x0, a1=x1, t=WALL_EXT, open=[]),
           dict(axis='v', pos=x0, a0=z0, a1=z1, t=WALL_EXT, open=[]),
           dict(axis='v', pos=x1, a0=z0, a1=z1, t=WALL_EXT, open=[])]
    return out
cw = rect_walls(CORE_A) + rect_walls(CORE_B)
# core doors to passage
cw[1]['open'].append(dict(c=25.4, w=1.2, kind='entry'))            # Core A south
cw[5]['open'].append(dict(c=42.0, w=1.3, kind='entry'))            # Core B south
walls += cw

# duct pocket walls (sealed recess north of core A) — add cap walls
# pocket between U10 (x1=24.31) and U01 (x0=27.72), z from 1.14 up to 6.0
# sealed by unit room edges already; add north cap at z=1.14? rooms N edges cover it.

# ---------- chajjas (0.6m canopies + railing) along exterior edges ----------
chajjas = []
for r in allrooms:
    if r['name'] == 'FOYER':
        continue
    for edge in ('N', 'S', 'E', 'W'):
        pos, a0, a1, ax = edges(r)[edge]
        if not is_exterior(r, edge):
            continue
        if a1 - a0 < 1.0:
            continue
        chajjas.append(dict(edge=edge, pos=round(pos, 2), a0=round(a0, 2), a1=round(a1, 2),
                            unit=r['unit'], room=r['name']))

# merge chajja strips per (edge,pos) for cleaner output
merged = {}
for c in chajjas:
    k = (c['edge'], c['pos'])
    if k in merged:
        m = merged[k]
        m['a0'] = min(m['a0'], c['a0']); m['a1'] = max(m['a1'], c['a1'])
    else:
        merged[k] = dict(c)
chajjas = sorted(merged.values(), key=lambda c: (c['edge'], c['pos']))

# ---------- per-room openings (for JS furniture placement) ----------
room_open = {}
for d in door_list:
    if d['b'] == '_passage':
        continue
    for nm in (d['a'], d['b']):
        key = (d['unit'], nm)
        room_open.setdefault(key, []).append(dict(edge=d['edge'], c=d['c'], w=d['w'], kind='door'))
for d in entry_doors:
    room_open.setdefault((d['unit'], d['room']), []).append(dict(edge=d['edge'], c=d['c'], w=d['w'], kind='entry'))
for w in windows:
    room_open.setdefault((w['unit'], w['room']), []).append(dict(edge=w['edge'], c=w['c'], w=w['w'], kind='window', sill=w['sill'], wh=w['wh']))
for r in allrooms:
    r['openings'] = room_open.get((r['unit'], r['name']), [])

model = dict(
    height=H, wallInt=WALL_INT, wallExt=WALL_EXT,
    units=[dict(id=u['id'], name=u['name'], type=u['type'], bounds=u['bounds']) for u in units],
    rooms=[dict(unit=r['unit'], name=r['name'], x0=r['x0'], z0=r['z0'], x1=r['x1'], z1=r['z1']) for r in allrooms],
    walls=walls, doors=door_list, entries=entry_doors, windows=windows,
    passage=dict(z0=PASSAGE[0], z1=PASSAGE[1], x0=PASS_X[0], x1=PASS_X[1]),
    lobbyE=LOBBY_E, coreA=CORE_A, coreB=CORE_B,
    chajjas=chajjas,
    perim=PERIM,
)
json.dump(model, open('/workspace/model.json', 'w'), indent=1)
print('walls:', len(walls), 'doors:', len(door_list), 'entries:', len(entry_doors), 'windows:', len(windows))
for u in units:
    ds = [f"{d['a']}<->{d['b']}" for d in door_list if d['unit'] == u['id']]
    print(u['id'], u['type'], 'doors:', len(ds), ds)
