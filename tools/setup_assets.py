#!/usr/bin/env python3
"""Unpack the Coppercrumb "Cozy Office & Workplace" pack into public/assets (git-ignored). Maintainers only.

The app itself loads the packed atlas in public/atlas, so you only need this to rebuild that atlas:

    python3 tools/setup_assets.py ~/Downloads/coppercrumb_cozy_office_workplace_v1.0.zip
    python3 tools/build_atlas.py

(or point it at the already-extracted folder). Needs Pillow: pip3 install pillow
"""
import json, os, shutil, subprocess, sys, tempfile, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', 'public', 'assets'))


def extract(zip_path):
    dst = tempfile.mkdtemp(prefix='coppercrumb_')
    with zipfile.ZipFile(zip_path) as z:
        for m in z.infolist():                                  # refuse paths that escape the folder
            target = os.path.realpath(os.path.join(dst, m.filename))
            if not target.startswith(os.path.realpath(dst) + os.sep) and target != os.path.realpath(dst):
                sys.exit(f'unsafe path in zip: {m.filename}')
        z.extractall(dst)
    # the pack may or may not have a single top folder
    entries = [e for e in os.listdir(dst) if not e.startswith('.')]
    if len(entries) == 1 and os.path.isdir(os.path.join(dst, entries[0])) and not os.path.isdir(os.path.join(dst, 'sprites')):
        return os.path.join(dst, entries[0])
    return dst


def copy_pngs(src, dst):
    os.makedirs(dst, exist_ok=True)
    n = 0
    for f in sorted(os.listdir(src)):
        if f.endswith('.png'):
            shutil.copy(os.path.join(src, f), os.path.join(dst, f)); n += 1
    return n


def main():
    if len(sys.argv) != 2: sys.exit(__doc__)
    src = sys.argv[1]
    pack = extract(src) if src.endswith('.zip') else src
    for need in ['sprites', 'animations', 'characters', 'office_actions', 'items', 'godot_demo', 'shadows', 'lighting', 'maps']:
        if not os.path.isdir(os.path.join(pack, need)): sys.exit(f'not the Cozy Office pack? missing folder: {need}')
    os.makedirs(OUT, exist_ok=True)
    counts = {
        'sprites': copy_pngs(os.path.join(pack, 'sprites'), os.path.join(OUT, 'sprites')),
        'anims': copy_pngs(os.path.join(pack, 'animations'), os.path.join(OUT, 'anims')),
        'chars': copy_pngs(os.path.join(pack, 'characters', 'premade'), os.path.join(OUT, 'chars')),
        'actions': copy_pngs(os.path.join(pack, 'office_actions', 'sheets'), os.path.join(OUT, 'actions')),
        'emotes': copy_pngs(os.path.join(pack, 'items', 'emotes'), os.path.join(OUT, 'emotes')),
    }
    # room grounds + furniture layouts from the pack's demo scenes
    os.makedirs(os.path.join(OUT, 'ground'), exist_ok=True)
    demo = json.load(open(os.path.join(pack, 'godot_demo', 'scene.json')))
    scenes = {}
    for sc in demo['scenes']:
        scenes[sc['name']] = {'w': sc['w'], 'h': sc['h'], 'wall_h': sc['wall_h'], 'items': sc['items']}
        shutil.copy(os.path.join(pack, 'godot_demo', sc['name'] + '_ground.png'), os.path.join(OUT, 'ground', sc['name'] + '.png'))
    json.dump(scenes, open(os.path.join(OUT, 'scenes.json'), 'w'))
    shutil.copy(os.path.join(pack, 'LICENSE.txt'), os.path.join(OUT, 'LICENSE.txt'))

    # the boss: a suited character made from the pack's character layers
    from PIL import Image
    L = os.path.join(pack, 'characters', 'layers')
    ceo = None
    for layer in ['body_peach', 'outfit_suit_navy', 'hair_sidepart_black', 'accessory_tie']:
        im = Image.open(os.path.join(L, layer + '.png')).convert('RGBA')
        ceo = im if ceo is None else Image.alpha_composite(ceo, im)
    ceo.save(os.path.join(OUT, 'chars', 'ceo.png'))

    # the office manager: the pack's suited manager, with the navy suit recoloured black (walk + typing sheets)
    navy, black = (Image.open(os.path.join(L, f'outfit_suit_{c}.png')).convert('RGBA') for c in ('navy', 'black'))
    swap = {}
    for xy in ((x, y) for x in range(navy.width) for y in range(navy.height)):
        a, b = navy.getpixel(xy), black.getpixel(xy)
        if a[3] and a != b: swap.setdefault(a, {}).setdefault(b, 0); swap[a][b] += 1
    swap = {k: max(v, key=v.get) for k, v in swap.items()}
    for src, dst in [(os.path.join(pack, 'characters', 'premade', 'npc_manager.png'), os.path.join(OUT, 'chars', 'assistant.png')),
                     (os.path.join(pack, 'office_actions', 'sheets', 'npc_manager.png'), os.path.join(OUT, 'actions', 'assistant.png'))]:
        im = Image.open(src).convert('RGBA'); px = im.load()
        for x in range(im.width):
            for y in range(im.height):
                if px[x, y] in swap: px[x, y] = swap[px[x, y]]
        im.save(dst)

    # the custom CEO suite, night windows and light overlays
    subprocess.run([sys.executable, '-I', os.path.join(HERE, 'build_ceo.py'), pack], check=True)
    print('assets installed:', ', '.join(f'{k} {v}' for k, v in counts.items()), f'| {len(scenes)} scenes + ceo_suite')


if __name__ == '__main__':
    main()
