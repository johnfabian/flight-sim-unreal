"""Prepare geographically aligned roof paint references from the local NAIP flight."""
import json
import math
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
LIMIT, STEP = 6144, 1.5


def pixel(north, east):
    return round((east + LIMIT) / STEP), round((LIMIT - north) / STEP)


def prepare():
    scene = json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_text())
    fine = json.loads((ROOT/'Art/KeyWestDetail/Ground/Data/imagery.json').read_text())
    photo = Image.new('RGB', (8192, 8192))
    for tile in scene['imagery_tiles'] + fine['tiles']:
        n0, e0, n1, e1 = tile['bounds_ne']
        x, y = pixel(n1, e0)
        end_x, end_y = pixel(n0, e1)
        base = ROOT if 'asset' in tile else ROOT/'Art/KeyWest/Data'
        with Image.open(base/tile['file']) as src:
            photo.paste(src.convert('RGB').resize((end_x-x,end_y-y), Image.Resampling.LANCZOS), (x,y))

    roofs = Image.new('RGB', photo.size, (154, 151, 144))
    for building in scene['buildings']:
        points = [pixel(*p) for p in building['outer']]
        left, top = map(min, zip(*points))
        right, bottom = map(max, zip(*points))
        rect = left-2, top-2, right+3, bottom+3
        crop = np.array(photo.crop(rect), dtype=np.float32)
        mask = Image.new('L', (crop.shape[1],crop.shape[0]))
        draw = ImageDraw.Draw(mask)
        def ring(points):
            return [(x-rect[0],y-rect[1]) for x,y in points]
        draw.polygon(ring(points), fill=255)
        for hole in building.get('holes', []):
            draw.polygon(ring([pixel(*p) for p in hole]), fill=0)
        # Use the brighter interior pixels to ignore tree cover and baked shadows.
        red, green, blue = crop.transpose(2,0,1)
        valid = (np.asarray(mask)>0) & (green < red*1.13+5) & (crop.mean(2)>44)
        sample = crop[valid]
        if len(sample):
            lit = sample[sample.mean(1) >= np.percentile(sample.mean(1), 23)]
            paint = np.median(lit, axis=0)
        else:
            paint = np.array([162,161,156])
        deviation = np.where(valid[:,:,None],np.clip(crop-paint,-58,43),0)
        age = (zlib.crc32(building['id'].encode()) % 101)/100
        # One weathering value per roof keeps adjacent faces continuous.
        cleaned = Image.fromarray(np.uint8(np.clip((paint + .83*deviation)*(.88+.12*age), 36, 238)))
        # Extend edge colors a few pixels for texture filtering at the eaves.
        draw.line(ring(points+[points[0]]), fill=255, width=3)
        roofs.paste(cleaned, rect[:2], mask)

    out = ROOT/'Art/KeyWestHarbour/Exports/Roofs'
    out.mkdir(exist_ok=True, parents=True)
    base_assets = json.loads((ROOT/'Art/KeyWestDetail/Exports/assets.json').read_text())
    positions = {r['asset']:r['position_m'] for r in base_assets['placements']}
    tiles, assignments = {}, {}
    for spec in base_assets['assets']:
        if spec['role'] != 'city_shell':
            continue
        n,e,_ = positions[spec['name']]
        ni,ei = math.floor(n/1024), math.floor(e/1024)
        name = f'Roof_{ni+10:02}_{ei+10:02}'
        assignments[spec['name']] = name
        n0,e0 = ni*1024-256, ei*1024-256
        n1,e1 = n0+1536, e0+1536
        lo,hi = spec['bounds_m']
        if not (n0<=n+lo[0]<=n+hi[0]<=n1 and e0<=e+lo[1]<=e+hi[1]<=e1):
            raise ValueError('Roof sheet does not enclose '+spec['name'])
        if name in tiles:
            continue
        x,y = pixel(n1,e0)
        roofs.crop((x,y,x+1024,y+1024)).save(out/(name+'.png'))
        # Coordinates at the first pixel edge, including raster rounding.
        tiles[name] = [LIMIT-y*STEP, x*STEP-LIMIT, 1536]
    (out/'index.json').write_text(json.dumps(dict(tiles=tiles, meshes=assignments), indent=2))
    print('Prepared',len(tiles),'roof sheets for',len(assignments),'city meshes.')


if __name__ == '__main__':
    prepare()
