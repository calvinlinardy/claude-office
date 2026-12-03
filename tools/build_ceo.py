#!/usr/bin/env python3
"""Builds the custom CEO suite (floor/wall ground + furniture list) from the Coppercrumb pack.

Usage: python3 -I tools/build_ceo.py <path to extracted pack (folder with sprites/, shadows/, lighting/)>
Writes public/assets/ground/ceo_suite.png, adds 'ceo_suite' to public/assets/scenes.json,
and copies the lighting overlays + night window variants into public/assets.
"""
import json, os, shutil, sys
from PIL import Image

PACK = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'public', 'assets')
W, H, WALL = 224, 240, 48

def sp(name): return Image.open(os.path.join(PACK, 'sprites', name + '.png')).convert('RGBA')

# collision boxes from the pack's Tiled tileset
tmj = json.load(open(os.path.join(PACK, 'maps', 'executive_it.tmj')))
BOX = {}
for t in tmj['tilesets'][0]['tiles']:
    n = os.path.basename(t['image'])[:-4]
    o = (t.get('objectgroup') or {}).get('objects') or []
    if o: BOX[n] = [o[0]['x'], o[0]['y'], o[0]['width'], o[0]['height']]

# ---- furniture (top-left x, y). sort defaults to the sprite's bottom edge.
ITEMS = [
    # wall
    ('window_wide', 8, -4, 44), ('clock_office', 92, 10, 30), ('plant_hanging', 104, 2, 46),
    ('tv_wall', 142, 8, 38), ('fridge_office', 190, 12, None),
    # executive corner
    ('cabinet_credenza', 20, 34, 66), ('binders_row', 14, 33, 66.1), ('photo_desk', 50, 32, 66.2),
    ('plant_ficus', 74, 22, None),
    ('chair_exec_front', 44, 70, None), ('desk_executive', 28, 90, 122),
    ('monitor_back', 24, 85, 122.1), ('nameplate', 60, 96, 122.2), ('lamp_desk', 72, 70, 122.3), ('mouse_pad', 8, 0, None),
    ('chair_visitor_back', 32, 114, 146), ('chair_visitor_back', 72, 114, 146),
    ('plant_snake', 4, 52, None), ('lamp_floor', 98, 60, None),
    # lounge
    ('table_coffee', 152, 68, None), ('sofa_lounge_back', 136, 104, None), ('armchair_lounge', 192, 76, None),
    ('lamp_arc', 118, 88, None), ('plant_monstera', 196, 108, None),
    # bottom: aquarium wall + plants
    ('aquarium', 128, 168, None), ('plant_palm', 4, 170, None),
    # the office manager's desk in the bottom-left corner, facing into the room
    ('chair_office_front', 56, 162, None), ('desk_walnut', 40, 188, 220),
    ('laptop_back', 44, 184, 220.1), ('plant_desk', 74, 184, 220.2), ('mug_desk', 66, 190, 220.3),
    ('plant_snake', 104, 192, None), ('plant_snake', 180, 192, None), ('magazine_rack', 192, 186, None),
    ('coat_rack', 4, 120, None),
]
ITEMS = [i for i in ITEMS if i[0] != 'mouse_pad']
ANIM = {'aquarium': 'aquarium_swim'}
FLAT = [('rug_persian', 0, 88), ('rug_warm_round', 128, 62)]
NO_SHADOW = {'window_wide', 'clock_office', 'plant_hanging', 'tv_wall', 'binders_row', 'photo_desk', 'monitor_back',
             'nameplate', 'lamp_desk', 'laptop_back', 'plant_desk', 'mug_desk'}

# ---- ground
g = Image.new('RGBA', (W, H))
tiles = {r: sp(n) for r, n in [(0, 'wall_cap_wood'), (1, 'wall_wood_panel'), (2, 'wall_base_wood')]}
floor = sp('floor_wood_herringbone')
for ty in range(H // 16):
    for tx in range(W // 16):
        g.alpha_composite(tiles.get(ty, floor), (tx * 16, ty * 16))
for n, x, y in FLAT: g.alpha_composite(sp(n), (x, y))
# soft shadows under furniture (same rule as the pack's maps: centred, 4px above the bottom)
for n, x, y, *_ in ITEMS:
    if n in NO_SHADOW: continue
    p = os.path.join(PACK, 'shadows', n + '_shadow.png')
    if not os.path.exists(p): continue
    s, im = Image.open(p).convert('RGBA'), sp(n)
    sx, sy = x + (im.width - s.width) // 2, y + im.height - 4
    if sx >= 0 and sy + s.height <= H: g.alpha_composite(s, (sx, sy))
# room edges
for ty in range(H // 16 - 1):
    g.alpha_composite(sp('edge_auto_07'), (0, ty * 16)); g.alpha_composite(sp('edge_auto_13'), (W - 16, ty * 16))
for tx in range(1, W // 16 - 1): g.alpha_composite(sp('edge_auto_11'), (tx * 16, H - 16))
g.alpha_composite(sp('edge_auto_03'), (0, H - 16)); g.alpha_composite(sp('edge_auto_09'), (W - 16, H - 16))
g.save(os.path.join(OUT, 'ground', 'ceo_suite.png'))

# ---- scene entry
scenes = json.load(open(os.path.join(OUT, 'scenes.json')))
out = []
for n, x, y, sort in ITEMS:
    im = sp(n)
    out.append({'name': n, 'x': x, 'y': y, 'sort': sort if sort is not None else y + im.height,
                'anim': ANIM.get(n), 'box': BOX.get(n) if n not in NO_SHADOW else None})
    dst = os.path.join(OUT, 'sprites', n + '.png')
    if not os.path.exists(dst): shutil.copy(os.path.join(PACK, 'sprites', n + '.png'), dst)
scenes['ceo_suite'] = {'w': W, 'h': H, 'wall_h': WALL, 'items': out}
json.dump(scenes, open(os.path.join(OUT, 'scenes.json'), 'w'))

# ---- lighting overlays
os.makedirs(os.path.join(OUT, 'light'), exist_ok=True)
for n in ['light_sunbeam', 'light_lamp_glow', 'light_ceiling_pool', 'light_screen_glow']:
    shutil.copy(os.path.join(PACK, 'lighting', n + '.png'), os.path.join(OUT, 'light', n + '.png'))
for a in ANIM.values():
    dst = os.path.join(OUT, 'anims', a + '.png')
    if not os.path.exists(dst): shutil.copy(os.path.join(PACK, 'animations', a + '.png'), dst)

# ---- night versions of every daytime window: learn day->night colours from window_wide vs window_wide_night
day, night = sp('window_wide'), sp('window_wide_night')
cmap = {}
for xy in [(x, y) for x in range(day.width) for y in range(day.height)]:
    a, b = day.getpixel(xy), night.getpixel(xy)
    if a[3] and a != b: cmap.setdefault(a, {}).setdefault(b, 0); cmap[a][b] += 1
cmap = {k: max(v, key=v.get) for k, v in cmap.items()}
def nightify(im, glass=None):
    """Recolour only the glass (bounding box of the sky colour), and light up building windows."""
    im = im.copy(); px = im.load()
    counts = {}
    for x in range(im.width):
        for y in range(im.height):
            c = px[x, y]
            if c in cmap: counts[c] = counts.get(c, 0) + 1
    mid = {}                                                 # sky = commonest mapped colour in the middle of the glass
    for x in range(im.width // 4, im.width * 3 // 4):
        for y in range(im.height // 6, im.height // 2):
            c = px[x, y]
            if c in cmap and c[0] + c[1] + c[2] < 600: mid[c] = mid.get(c, 0) + 1
    sky = max(mid, key=mid.get)
    pts = [(x, y) for x in range(im.width) for y in range(im.height) if px[x, y] == sky]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    src = im.copy().load()
    lum = lambda c: c[0] + c[1] + c[2]
    if glass: x0, y0, x1, y1 = glass
    fc = src[x0 - 1, (y0 + y1) // 2]                         # frame / mullion colour
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            c = src[x, y]
            up, dn = src[x, y - 1], src[x, y + 1]
            if c == fc and up == fc and dn == fc: continue    # mullion
            if lum(c) > 600 and lum(up) < 600 and lum(dn) < 600 and up != sky and dn != sky:
                px[x, y] = (245, 211, 107, 255)               # lit office window on a building
            elif c in cmap: px[x, y] = cmap[c]
    return im
GLASS = {'window_city': (7, 3, 40, 27), 'window_blinds': (7, 3, 40, 27)}
for n in ['window_city', 'window_blinds', 'window_curtains']:
    nightify(sp(n), GLASS.get(n)).save(os.path.join(OUT, 'sprites', n + '_night.png'))
shutil.copy(os.path.join(PACK, 'sprites', 'window_wide_night.png'), os.path.join(OUT, 'sprites', 'window_wide_night.png'))
print('built ceo_suite', W, 'x', H, 'with', len(out), 'items;', len(cmap), 'night colours')
