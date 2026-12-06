import sys, os
from PIL import Image, ImageEnhance
src = sys.argv[1]
satur, contr = float(sys.argv[2]), float(sys.argv[3])
if os.path.isdir(src):
    files = sorted(f for f in os.listdir(src) if f.endswith('.png'))
    for f in files:
        p = os.path.join(src, f)
        im = Image.open(p).convert('RGB')
        im = ImageEnhance.Color(im).enhance(satur)
        im = ImageEnhance.Contrast(im).enhance(contr)
        im.save(p)
    print(f'postprocessed {len(files)} files in {src}')
else:
    im = Image.open(src).convert('RGB')
    im = ImageEnhance.Color(im).enhance(satur)
    im = ImageEnhance.Contrast(im).enhance(contr)
    im.save(src)
    print('postprocessed', src)
