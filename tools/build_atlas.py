#!/usr/bin/env python3
"""Pack every image the app uses into one sprite atlas (public/atlas/office.png + office.json).

The atlas is what ships in the repo: the art travels as part of the app, never as loose pack files.
Maintainers only: run tools/setup_assets.py with the purchased pack first, then this script.

    python3 tools/build_atlas.py
"""
import json, os, re, sys
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
SRC = os.path.join(ROOT, 'public', 'assets')
OUT = os.path.join(ROOT, 'public', 'atlas')
SCENES = ['open_office', 'break_room', 'meeting_reception', 'ceo_suite']
WIDTH = 4096

html = open(os.path.join(ROOT, 'public', 'index.html')).read()
cast = list(json.loads(re.search(r'const CAST_NAMES = (\{.*?\});', html).group(1)))
emotes = re.findall(r"'(\w+)'", re.search(r'var fs_emotes = \[(.*?)\]', html).group(1))

scenes = json.load(open(os.path.join(SRC, 'scenes.json')))
want = set()
for s in SCENES:
    if s not in scenes: continue
    want.add(f'ground/{s}.png')
    for it in scenes[s]['items']:
        want.add(f"sprites/{it['name']}.png")
        if it.get('anim') and it['anim'] != 'elevator_open': want.add(f"anims/{it['anim']}.png")
        if re.match(r'^window_(wide|city|blinds|curtains)$', it['name']): want.add(f"sprites/{it['name']}_night.png")
want |= {'sprites/phone_desk.png', 'sprites/paper_stack.png', 'anims/phone_ringing.png', 'chars/ceo.png', 'chars/assistant.png', 'actions/assistant.png'}
want |= {f'chars/{c}.png' for c in cast} | {f'actions/{c}.png' for c in cast}
want |= {f'emotes/emote_{e}.png' for e in emotes}
want |= {f'light/{n}.png' for n in ['light_sunbeam', 'light_lamp_glow', 'light_screen_glow', 'light_ceiling_pool']}

missing = [p for p in want if not os.path.exists(os.path.join(SRC, p))]
if missing: sys.exit('missing (run tools/setup_assets.py first): ' + ', '.join(sorted(missing)[:10]))

# shelf packing, tallest first, 1px gap so neighbours never bleed
ims = sorted(((p, Image.open(os.path.join(SRC, p)).convert('RGBA')) for p in want), key=lambda t: (-t[1].height, -t[1].width))
x = y = shelf = 0
rects = {}
for p, im in ims:
    if x + im.width > WIDTH: x, y, shelf = 0, y + shelf + 1, 0
    rects[p] = (x, y, im.width, im.height)
    x += im.width + 1; shelf = max(shelf, im.height)
H = y + shelf
atlas = Image.new('RGBA', (WIDTH, H))
for p, im in ims: atlas.paste(im, rects[p][:2])
os.makedirs(OUT, exist_ok=True)
atlas.save(os.path.join(OUT, 'office.png'), optimize=True)
json.dump({'image': 'office.png', 'frames': {p: list(r) for p, r in sorted(rects.items())}}, open(os.path.join(OUT, 'office.json'), 'w'), separators=(',', ':'))
json.dump({k: scenes[k] for k in SCENES if k in scenes}, open(os.path.join(OUT, 'scenes.json'), 'w'), separators=(',', ':'))
print(f'atlas {WIDTH}x{H}, {len(rects)} images, {os.path.getsize(os.path.join(OUT, "office.png")) // 1024} KB')
