#!/usr/bin/env python3
"""Generate the typical-floor plan model (rooms in meters) from extracted
label anchors + exact room dimensions. Outputs plan.json."""
import json

S = 0.0388  # meters per PDF point
OX, OY = 51.0, 254.0
GRID = 0.05
WALL = 0.15


def M(x_pt, y_pt):
    return ((x_pt - OX) * S, (y_pt - OY) * S)


UNITS = [
    dict(id='U01', name='Unit 01', type='2BHK',
         bounds=(765.4, 295.1, 1080.5, 515.5),
         rooms=[
             ('LIVING', 3.05, 4.90, (1039, 444), 'x'),
             ('KIT', 2.30, 2.75, (964, 367), 'x'),
             ('BED-1', 3.05, 3.20, (891, 361), 'x'),
             ('BED-2', 3.05, 3.75, (805, 380), 'x'),
             ('TOI-1', 2.10, 1.20, (834, 449), 'x'),
             ('TOI-2', 1.20, 2.10, (966, 461), 'x'),
             ('DINING', 4.05, 0.60, (1003, 483), 'x'),
         ]),
    dict(id='U02', name='Unit 02', type='3BHK',
         bounds=(1226.0, 466.0, 1615.1, 658.4),
         rooms=[
             ('LIVING', 3.05, 5.20, (1271, 547), 'x'),
             ('KIT', 2.30, 3.05, (1346, 511), 'x'),
             ('BED-1', 3.05, 3.05, (1419, 511), 'x'),
             ('BED-2', 3.65, 3.05, (1543, 506), 'x'),
             ('BED-3', 3.65, 3.00, (1508, 620), 'x'),
             ('TOI-1', 1.50, 1.80, (1324, 632), 'x'),
             ('TOI-2', 1.20, 2.10, (1364, 610), 'x'),
             ('TOI-3', 1.20, 1.80, (1477, 491), 'x'),
             ('TOI-4', 2.10, 1.20, (1521, 561), 'x'),
             ('DINING', 1.28, 2.05, (1316, 590), 'x'),
         ]),
    dict(id='U03', name='Unit 03', type='2BHK',
         bounds=(1200.0, 607.3, 1533.2, 775.2),
         rooms=[
             ('LIVING', 3.05, 5.20, (1245, 694), 'x'),
             ('KIT', 2.30, 3.05, (1322, 728), 'x'),
             ('BED-1', 3.05, 3.05, (1395, 728), 'x'),
             ('BED-2', 3.65, 3.05, (1487, 702), 'x'),
             ('TOI-1', 2.10, 1.20, (1473, 762), 'x'),
             ('DINING', 2.80, 0.60, (1284, 636), 'x'),
         ]),
    dict(id='U04', name='Unit 04', type='2BHK',
         bounds=(886.9, 554.8, 1201.9, 747.6),
         rooms=[
             ('LIVING', 3.05, 4.90, (929, 664), 'x'),
             ('KIT', 2.30, 3.05, (1003, 708), 'x'),
             ('BED-1', 3.05, 3.05, (1076, 708), 'x'),
             ('BED-2', 3.05, 3.65, (1162, 691), 'x'),
             ('TOI-1', 1.20, 2.10, (1017, 606), 'x'),
             ('TOI-2', 1.20, 2.10, (1156, 607), 'x'),
             ('DINING', 3.10, 1.23, (981, 610), 'x'),
         ]),
    dict(id='U05', name='Unit 05', type='1BHK',
         bounds=(366.1, 554.8, 628.4, 747.6),
         rooms=[
             ('LIVING', 3.05, 4.90, (586, 638), 'x'),
             ('KIT', 2.10, 3.35, (514, 686), 'x'),
             ('BED-1', 3.05, 3.35, (444, 686), 'x'),
             ('TOI-1', 1.20, 2.30, (387, 678), 'x'),
             ('TOI-2', 1.20, 2.10, (526, 608), 'x'),
         ]),
    dict(id='U06', name='Unit 06', type='1BHK',
         bounds=(628.4, 554.8, 886.9, 747.6),
         rooms=[
             ('LIVING', 3.05, 4.90, (667, 638), 'x'),
             ('KIT', 2.10, 3.35, (738, 686), 'x'),
             ('BED-1', 3.05, 3.35, (808, 686), 'x'),
             ('TOI-1', 1.20, 2.30, (867, 678), 'x'),
             ('TOI-2', 1.20, 2.10, (727, 608), 'x'),
         ]),
    dict(id='U07', name='Unit 07', type='2BHK',
         bounds=(51.0, 554.8, 366.1, 775.2),
         rooms=[
             ('LIVING', 3.05, 5.05, (325, 652), 'x'),
             ('DINING', 3.05, 1.23, (272, 593), 'x'),
             ('KIT', 2.30, 2.90, (250, 690), 'x'),
             ('BED-1', 3.05, 2.90, (177, 690), 'x'),
             ('BED-2', 3.05, 3.65, (91, 674), 'x'),
             ('TOI-1', 2.10, 1.20, (192, 607), 'x'),
             ('TOI-2', 1.20, 2.10, (237, 592), 'x'),
         ]),
    dict(id='U08', name='Unit 08', type='2BHK',
         bounds=(51.0, 258.1, 232.8, 565.3),
         rooms=[
             ('LIVING', 4.25, 3.05, (172, 539), 'x'),
             ('KIT', 2.90, 2.30, (130, 450), 'x'),
             ('BED-1', 2.90, 2.75, (130, 381), 'x'),
             ('BED-2', 3.05, 3.05, (154, 299), 'x'),
             ('TOI-1', 1.20, 2.10, (213, 370), 'x'),
             ('TOI-2', 2.20, 1.20, (230, 413), 'x'),
         ]),
    dict(id='U09', name='Unit 09', type='1BHK',
         bounds=(240.0, 283.3, 453.2, 515.5),
         rooms=[
             ('BED-1', 3.05, 3.35, (273, 351), 'x'),
             ('KIT', 2.10, 3.35, (343, 351), 'x'),
             ('LIVING', 3.05, 4.95, (413, 444), 'x'),
             ('TOI-1', 2.10, 1.20, (276, 413), 'x'),
             ('TOI-2', 1.20, 2.10, (337, 413), 'x'),
         ]),
    dict(id='U10', name='Unit 10', type='1BHK',
         bounds=(457.1, 283.3, 677.5, 515.5),
         rooms=[
             ('LIVING', 3.05, 4.95, (497, 444), 'x'),
             ('KIT', 2.10, 3.35, (567, 351), 'x'),
             ('BED-1', 3.05, 3.35, (637, 351), 'x'),
             ('TOI-1', 1.20, 2.10, (573, 413), 'x'),
             ('TOI-2', 2.10, 1.20, (634, 413), 'x'),
         ]),
]

# manual nudges (unit, room, field, value) applied after tiling — fixes isolated
# toilets / door spans while staying true to the drawing
NUDGES = [
    ('U01', 'TOI-2', 'dx', 0.55),
    ('U08', 'TOI-1', 'x0', 4.66),
    ('U08', 'TOI-1', 'x1', 5.86),
    ('U08', 'TOI-2', 'x0', 4.66),
    ('U08', 'TOI-2', 'x1', 5.86),
    ('U08', 'TOI-2', 'z0', 6.60),
    ('U08', 'TOI-2', 'z1', 8.70),
    ('U09', 'LIVING', 'z0', 4.20),
    ('U10', 'LIVING', 'z0', 4.20),
]

units_out = []
for u in UNITS:
    bx0, by0, bx1, by1 = u['bounds']
    X0, Z0 = M(bx0, by0)
    X1, Z1 = M(bx1, by1)
    rooms = []
    for name, w, d, (ax, ay), waxis in u['rooms']:
        cx, cz = M(ax, ay)
        rw, rd = (w, d) if waxis == 'x' else (d, w)
        rooms.append(dict(name=name, x0=cx - rw / 2, z0=cz - rd / 2, x1=cx + rw / 2, z1=cz + rd / 2))
    rooms.sort(key=lambda r: -(r['x1'] - r['x0']) * (r['z1'] - r['z0']))
    placed = []
    for r in rooms:
        for _ in range(80):
            hit = None
            for p in placed:
                ox = min(r['x1'], p['x1']) - max(r['x0'], p['x0'])
                oz = min(r['z1'], p['z1']) - max(r['z0'], p['z0'])
                if ox > 0.02 and oz > 0.02:
                    hit = (p, ox, oz)
                    break
            if not hit:
                break
            p, ox, oz = hit
            if ox <= oz:
                if (r['x0'] + r['x1']) / 2 < (p['x0'] + p['x1']) / 2:
                    sh = (r['x1'] - p['x0']) + WALL
                    r['x0'] -= sh; r['x1'] -= sh
                else:
                    sh = (p['x1'] - r['x0']) + WALL
                    r['x0'] += sh; r['x1'] += sh
            else:
                if (r['z0'] + r['z1']) / 2 < (p['z0'] + p['z1']) / 2:
                    sh = (r['z1'] - p['z0']) + WALL
                    r['z0'] -= sh; r['z1'] -= sh
                else:
                    sh = (p['z1'] - r['z0']) + WALL
                    r['z0'] += sh; r['z1'] += sh
        placed.append(r)
    for r in placed:
        r['x0'] = max(X0, r['x0']); r['x1'] = min(X1, r['x1'])
        r['z0'] = max(Z0, r['z0']); r['z1'] = min(Z1, r['z1'])
    for r in placed:
        for k in ('x0', 'z0', 'x1', 'z1'):
            r[k] = round(r[k] / GRID) * GRID
    for (uid, rname, field, val) in NUDGES:
        if uid != u['id']:
            continue
        r = next(x for x in placed if x['name'] == rname)
        if field == 'dx':
            r['x0'] += val; r['x1'] += val
        else:
            r[field] = val
        for k in ('x0', 'z0', 'x1', 'z1'):
            r[k] = round(r[k] / GRID) * GRID
    bad = []
    for i in range(len(placed)):
        for j in range(i + 1, len(placed)):
            a, b = placed[i], placed[j]
            ox = min(a['x1'], b['x1']) - max(a['x0'], b['x0'])
            oz = min(a['z1'], b['z1']) - max(a['z0'], b['z0'])
            if ox > 0.02 and oz > 0.02:
                bad.append((a['name'], b['name'], round(ox, 2), round(oz, 2)))
    if bad:
        print(u['id'], 'OVERLAPS:', bad)
    units_out.append(dict(id=u['id'], name=u['name'], type=u['type'],
                          bounds=[round(X0, 2), round(Z0, 2), round(X1, 2), round(Z1, 2)],
                          rooms=placed))

plan = dict(scale=S, wall=WALL, units=units_out)
json.dump(plan, open('/workspace/plan.json', 'w'), indent=1)
print('units:', len(units_out), 'rooms:', sum(len(u['rooms']) for u in units_out))
