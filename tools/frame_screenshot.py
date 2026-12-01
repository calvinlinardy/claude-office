#!/usr/bin/env python3
"""Give a README screenshot a dark backdrop, rounded corners and a soft shadow.

    python3 tools/frame_screenshot.py raw.png docs/screenshots/out.png [padding]
"""
import sys
from PIL import Image, ImageDraw, ImageFilter

def frame(src, dst, pad=36, radius=14):
    im = Image.open(src).convert('RGB')
    W, H = im.width + pad * 2, im.height + pad * 2
    out = Image.new('RGB', (W, H), (15, 14, 19))
    shadow = Image.new('L', (W, H), 0)
    ImageDraw.Draw(shadow).rounded_rectangle((pad, pad + 10, pad + im.width, pad + im.height + 10), radius, fill=160)
    out.paste((0, 0, 0), (0, 0), shadow.filter(ImageFilter.GaussianBlur(14)))
    mask = Image.new('L', im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius, fill=255)
    out.paste(im, (pad, pad), mask)
    ImageDraw.Draw(out).rounded_rectangle((pad, pad, pad + im.width - 1, pad + im.height - 1), radius, outline=(52, 49, 62), width=2)
    out.save(dst, optimize=True)

if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    frame(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 36)
