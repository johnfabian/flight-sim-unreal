"""Planar EYW pavement construction and original airfield lettering, offline only."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GROUND = 2.14
STAND = (-1173., 1390.)
LOUNGE_DOOR = (-1194., 1370.)
# Short out-and-back walks. Keep the pilot's doorway, transient stand and taxi
# lead-in free. Personnel remain on the terminal side of the bridge bogies.
PEDESTRIANS = (
    ('Linen', 'Pilot lounge traveler', (-1191.2, 1375.4), (-1191.2, 1383.1), .99, .27, .96),
    ('Harbor', 'Concourse ramp employee', (-1198.9, 1467.6), (-1198.9, 1480.2), 1.12, .64, 1.03),
    ('Marina', 'Concourse service employee', (-1199.1, 1540.5), (-1199.1, 1554.4), 1.05, .37, 1.01),
)
SIGNS = [
    ("KEY WEST INTERNATIONAL", "CONCOURSE A   /   FLORIDA KEYS"),
    ("PILOT LOUNGE", "GENERAL AVIATION   /   EYW"),
    ("FLIGHT SERVICES", "OPERATIONS   /   PILOT CHECK-IN"),
    ("RAMP ACCESS", "AUTHORIZED PERSONNEL"),
    ("WELCOME TO KEY WEST", "24.56 N    /    81.76 W"),
    ("PILOT BRIEFING", "WEATHER   /   ROUTE PLANNING"),
    ("GA 1", "TRANSIENT PARKING"),
    ("EYW", "AIRFIELD MAINTENANCE"),
] + [(f"A{i}", "KEY WEST   /   GATE") for i in range(1, 9)] + [
    ("A1", "09 - 27"), ("A2", "09 - 27"), ("A3", "09 - 27"), ("A4", "09 - 27"),
    ("HANGAR 01", "GENERAL AVIATION"), ("HANGAR 02", "GENERAL AVIATION"),
    ("HANGAR 03", "GENERAL AVIATION"), ("EYW", "GROUND SERVICES"),
]


def rectangle(south, west, north, east):
    return [(south, west), (north, west), (north, east), (south, east)]


def layout(scene):
    runway, = (r for r in scene['runways'] if r['kind'] == 'runway')
    taxiways = [dict(points=r['points'], width_meters=r['width_m']) for r in scene['runways'] if r['kind']=='taxiway']
    aprons = [rectangle(-1202, 1330, -1072, 1615), rectangle(-1137, 1047, -1071, 1240)]
    return dict(runway=dict(points=runway['points'], width_meters=runway['width_m']),
                taxiways=taxiways, aprons=aprons, surface_height_m=GROUND, stand_ne=STAND)


def triangulate(data):
    from shapely import LineString, Polygon, constrained_delaunay_triangles, union_all
    def ribbon(line):
        return LineString(line['points']).buffer(line['width_meters']/2, cap_style='flat', join_style='round', quad_segs=3)
    asphalt = ribbon(data['runway'])
    concrete = union_all([Polygon(p) for p in data['aprons']]).difference(asphalt)
    taxi = union_all([ribbon(line) for line in data['taxiways']]).difference(concrete.union(asphalt))
    def triangles(shape):
        result = []
        for tri in constrained_delaunay_triangles(shape).geoms:
            points = list(tri.exterior.coords)[:3]
            if tri.area <= .00001:
                continue
            if not tri.exterior.is_ccw:
                points.reverse()
            result.append(points)
        return result
    return {name:triangles(shape) for name,shape in [('Asphalt',asphalt),('Concrete',concrete),('Taxi',taxi)]}


def paint_signs(output):
    from PIL import Image, ImageDraw, ImageFont
    # 2 columns of 12 unique designs. Power of two texture with mip gutters.
    atlas = Image.new('RGB',(1024,2048))
    for i,(title,subtitle) in enumerate(SIGNS):
        x,y = (i%2)*512,(i//2)*160
        bg,ink = ('#173e49','#f5e9cc') if i<8 or i>=20 else ('#293438','#ffce49')
        if i in (3,): bg = '#803f35'
        panel = Image.new('RGB',(512,160),bg)
        pen = ImageDraw.Draw(panel)
        pen.rounded_rectangle((7,7,504,152),radius=8,outline=ink,width=2)
        def text_line(word,center_y,high):
            for size in range(high,12,-1):
                font = ImageFont.load_default(size=size)
                if pen.textlength(word,font=font)<479:
                    break
            pen.text((256,center_y),word,font=font,fill=ink,anchor='mm',stroke_width=int(size>40))
        text_line(title,60,83 if len(title)<5 else 46)
        pen.line((47,99,465,99),fill=ink,width=1)
        text_line(subtitle,127,22)
        atlas.paste(panel,(x,y))
    output.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(output)


if __name__ == '__main__':
    scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_text())
    art=ROOT/'Art/KeyWestAirport'
    paint_signs(art/'EYW_Signs.png')
    print(json.dumps(triangulate(layout(scene)),separators=(',',':')))
