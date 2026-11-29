"""Reassemble the two UV-mapped clothes on the existing six animation pivots."""
from functools import lru_cache
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
LOOKS={'Coral':'Boardwalk','Harbor':'Dockhand'}
MATERIALS={'KWP_'+name:dict(color=[1,1,1],roughness=.79,instanced=True,
                            color_texture='T_'+name+'_Color',normal_texture='T_'+name+'_Normal')
           for name in LOOKS.values()}

@lru_cache(maxsize=1)
def source():return json.loads((HERE/'wardrobe.json').read_bytes())

@lru_cache(maxsize=4096)
def skin_rgb(code):
    def linear(v):
        c=v/255
        return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    return tuple(linear(int(code[j:j+2],16)) for j in (0,2,4))


def denim_fly(batch):
    # Overlap the source's open-fly styling with a narrow, stitched facing.
    # The facing moves with the waistband and retains real denim color and weave.
    rows=[(-.085,.094,.006),(-.070,.108,.012),(-.047,.120,.017),
          (-.028,.127,.016),(-.015,.128,.016),(.006,.122,.014),(.015,.104,.012)]
    for (za,xa,wa),(zb,xb,wb) in zip(rows,rows[1:]):
        corners=[(xa-.003,-wa,za),(xa,wa,za),(xb,wb,zb),(xb-.003,-wb,zb)]
        batch.face_uvs[len(batch.faces)]=[(.668+z*.27,.242+y*.31) for x,y,z in corners]
        batch.face(corners,'KWP_Boardwalk',(1.,1.,1.))


def model(batch,key,part):
    if key not in LOOKS or part=='Shoe':return False
    import KeyWestPedestrians as people
    skin=people.OUTFITS[key][2]
    if part=='Arm':
        # Round the humerus ends inside the fixed sleeve and elbow socket.
        # These contours stay continuous when the forearm swings forward.
        cuff=-.141 if key=='Coral' else -.182
        people.rings(batch,[(-.302,.001,0,.032,.033),(-.286,.001,0,.041,.039),
                            (-.267,-.002,0,.044,.042),(-.225,-.002,0,.046,.042),
                            (cuff-.015,-.003,0,.038,.034),(cuff+.009,-.002,0,.032,.026),
                            (cuff+.028,-.001,0,.019,.017)],skin,16)
        binding=(.239,.069,.046) if key=='Coral' else (.83,.83,.80)
        people.rings(batch,[(cuff-.002,-.003,0,.038,.032),(cuff+.010,-.002,0,.034,.029),
                            (cuff+.029,-.001,0,.020,.018)],binding,16)
        return True
    if part=='Forearm':
        people.rings(batch,[(-.217,.002,0,.028,.029),(-.188,.001,0,.032,.031),
                            (-.147,-.002,0,.039,.035),(-.092,-.005,0,.047,.042),
                            (-.049,-.005,0,.048,.042),(-.014,-.001,0,.043,.039),
                            (.005,0,0,.040,.038),(.017,.001,0,.034,.032),
                            (.029,.001,0,.022,.021)],skin,16)
        people.skin_mesh(batch,'hand',key)
        return True
    data=source()[key][part]
    points=[tuple(k/100000 for k in p) for p in data['points']]
    uvs=[tuple(k/65535 for k in p) for p in data['uv']]
    if not hasattr(batch,'face_uvs'):batch.face_uvs={}
    for color,*corners in data['faces']:
        if color=='cloth':
            batch.face_uvs[len(batch.faces)]=[uvs[i] for i in corners[1::2]]
            slot,tint='KWP_'+LOOKS[key],people.WHITE
        else:
            # The original color varies over an arm or shin. Soften the
            # per-face sample at this LOD to avoid angular color boundaries.
            slot=people.SLOT
            tint=tuple(a*.35+b*.65 for a,b in zip(skin_rgb(color),skin))
        batch.face([points[i] for i in corners[::2]],slot,tint)
    if part=='Body':
        if key=='Coral':
            denim_fly(batch)
        people.skin_mesh(batch,'head',key)
        people.eyes(batch,key)
        people.hair(batch,key,people.OUTFITS[key][3])
        people.hat(batch,key,people.OUTFITS[key][4])
    elif part=='Thigh':
        # Cover the open knee in flexion while allowing the calf to rotate.
        people.ellipsoid(batch,(-.008,-.003,-.419),(.066,.053,.050),skin,people.SLOT,16)
    return True
