#!/usr/bin/env python3
import json
from PIL import Image, ImageDraw, ImageFont

plan = json.load(open('/workspace/plan.json'))
S = plan['scale']
PPM = 28  # px per meter
W = int(64 * PPM); H = int(23 * PPM)
img = Image.new('RGB', (W, H), 'white')
dr = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
    small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 10)
except Exception:
    font = small = None

colors = {'U01': '#ffd9b3', 'U02': '#c8e6c9', 'U03': '#b3e5fc', 'U04': '#fff9c4',
          'U05': '#f8bbd0', 'U06': '#f8bbd0', 'U07': '#d1c4e9', 'U08': '#d1c4e9',
          'U09': '#ffe0b2', 'U10': '#ffe0b2'}

def to_px(x, z):
    return (x * PPM + 20, z * PPM + 20)

# passages band (z 10.15-11.67 approx)
p0 = to_px(7.3, 10.15); p1 = to_px(48.2, 11.67)
dr.rectangle([p0, p1], fill='#eeeeee', outline='#999')
img.paste('P', None) if False else None
dr.text(((p0[0]+p1[0])/2-40, (p0[1]+p1[1])/2-8), "5' PASSAGE", fill='#555', font=font)

for u in plan['units']:
    col = colors[u['id']]
    b = u['bounds']
    dr.rectangle([to_px(b[0], b[1]), to_px(b[2], b[3])], outline='#333', width=3)
    for r in u['rooms']:
        a = to_px(r['x0'], r['z0']); c = to_px(r['x1'], r['z1'])
        dr.rectangle([a, c], fill=col, outline='#444')
        cx, cy = (a[0]+c[0])/2, (a[1]+c[1])/2
        dr.text((cx-22, cy-8), r['name'], fill='#222', font=small)
    t = to_px(b[0]+0.3, b[1]+0.2)
    dr.text(t, f"{u['id']} {u['type']}", fill='#000', font=font)

img.save('/workspace/plan_debug.png')
print('saved', img.size)
