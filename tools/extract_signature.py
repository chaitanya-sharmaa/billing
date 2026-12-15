"""Extract the signature/stamp from the user's Summary Sheet picture -> transparent PNG."""
import sys
from PIL import Image, ImageFilter

src, out = sys.argv[1], sys.argv[2]
box = tuple(int(v) for v in sys.argv[3:7])
im = Image.open(src).convert("RGB").crop(box)
# Upscale for smoother print, then turn near-white paper into transparency, keep ink colours
im = im.resize((im.width * 3, im.height * 3), Image.LANCZOS)
px = im.load()
rgba = Image.new("RGBA", im.size)
rp = rgba.load()
for y in range(im.height):
    for x in range(im.width):
        r, g, b = px[x, y]
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        # alpha ramps from 0 (paper, lum>=215) to 255 (dark ink, lum<=120)
        a = int(max(0, min(255, (215 - lum) * 255 / 95)))
        rp[x, y] = (r, g, b, a) if a else (255, 255, 255, 0)
bbox = rgba.getbbox()
if bbox:
    rgba = rgba.crop(bbox)
rgba.save(out)
print(rgba.size)
