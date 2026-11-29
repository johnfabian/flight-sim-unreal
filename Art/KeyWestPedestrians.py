"""Street-scale clothing and walking figures. Coordinates are metres, facing +X."""
import json
import math
from functools import lru_cache
from pathlib import Path

from KeyWestPeople import Wardrobe

SLOT='KWP_Cotton'
SKIN='KWP_AtlasSkin'
GROOM='KWP_Groom'
MATERIALS={name:dict(color=[1,1,1],vertex_color=True,roughness=rough,instanced=True)
           for name,rough in ((SLOT,.80),(SKIN,.54),(GROOM,.56))}
MATERIALS.update(Wardrobe.MATERIALS)
# Face and hand UVs select one masked CC0 skin per outfit. Limb colors are
# linear samples from each atlas tile at the neckline.
OUTFITS={
    'Coral':((.46,.107,.059),(.052,.080,.061),(.687,.347,.244),(.059,.029,.016),(.10,.24,.197)),
    'Harbor':((.10,.27,.29),(.225,.170,.105),(.065,.027,.015),(.029,.017,.011),(.548,.488,.317)),
    'Linen':((.67,.602,.444),(.071,.135,.179),(.651,.369,.242),(.128,.071,.042),(.248,.137,.056)),
    'Marina':((.086,.169,.237),(.068,.085,.087),(.091,.033,.016),(.020,.014,.012),(.316,.177,.081)),
}
PARTS=('Body','Arm','Forearm','Thigh','Shin','Shoe')
WHITE=(1.,1.,1.)
CREAM=(.69,.624,.473)


def shade(c,s):
    return tuple(min(1.,v*s) for v in c)


def rings(batch,sections,c,sides=16,slot=SLOT):
    rows=[[(x+rx*math.cos(a*math.tau/sides),y+ry*math.sin(a*math.tau/sides),z)
           for a in range(sides)] for z,x,y,rx,ry in sections]
    batch.face(rows[0][::-1],slot,c)
    for lower,upper in zip(rows,rows[1:]):
        for i in range(sides):
            j=(i+1)%sides
            batch.face([lower[i],lower[j],upper[j],upper[i]],slot,c)
    batch.face(rows[-1],slot,c)


def profile(batch,c,sections,sides=16):
    rings(batch,[(z,0.,0.,rx,ry) for z,rx,ry in sections],c,sides)


def ellipsoid(batch,center,radius,c,slot=SLOT,sides=10):
    x,y,z=center
    rx,ry,rz=radius
    rings(batch,[(z+rz*h,x,y,rx*s,ry*s) for h,s in
                 ((-.985,.17),(-.71,.704),(-.31,.951),(.18,.984),(.65,.76),(.985,.17))],c,sides,slot)


@lru_cache(maxsize=1)
def anatomy():
    return json.loads((Path(__file__).with_name('KeyWestPeople')/'anatomy.json').read_bytes())


def head_point(p,outfit):
    x,y,z=p
    widths={'Coral':.96,'Harbor':1.08,'Linen':1.,'Marina':1.025}
    lengths={'Coral':.98,'Harbor':1.02,'Linen':1.025,'Marina':1.015}
    jaw=max(0.,min(1.,(.691-z)/.10))
    jaw_width={'Coral':-.07,'Harbor':.075,'Linen':-.035,'Marina':.035}[outfit]
    return x*lengths[outfit],y*widths[outfit]*(1+jaw*jaw_width),.515+(z-.515)*lengths[outfit]


@lru_cache(maxsize=4)
def head_triangles(outfit):
    data=anatomy()['head']
    points=[head_point(tuple(v/100000 for v in p),outfit) for p in data['points']]
    return [tuple(points[j] for j in f[::2]) for f in data['faces']]


def brow_point(y,z,outfit):
    # Project each strand onto the actual brow ridge. A single chord cuts
    # through this surface, especially where the temples begin to curve away.
    front=-1.
    for (x1,y1,z1),(x2,y2,z2),(x3,y3,z3) in head_triangles(outfit):
        det=(y2-y1)*(z3-z1)-(y3-y1)*(z2-z1)
        if abs(det)<1e-10:
            continue
        a=((y-y1)*(z3-z1)-(z-z1)*(y3-y1))/det
        b=((z-z1)*(y2-y1)-(y-y1)*(z2-z1))/det
        if min(a,b,1-a-b)>=-.00001:
            front=max(front,x1+a*(x2-x1)+b*(x3-x1))
    if front<0:
        raise ValueError('Eyebrow projection missed the forehead')
    return front+.0012,y,z


def skin_mesh(batch,part,outfit):
    data=anatomy()[part]
    vertices=[tuple(k/100000 for k in p) for p in data['points']]
    if part=='head':
        vertices=[head_point(p,outfit) for p in vertices]
        # The cropped source includes the first shoulder crease at the back.
        # Taper the final two centimetres into an anatomical neck before it
        # enters the collar, so the cropped shoulder cannot protrude sideways.
        for i,(x,y,z) in enumerate(vertices):
            w=max(0.,min(1.,(.55-z)/.025))
            t=math.atan2(y,(x+.030)*1.13)
            vertices[i]=((1-w)*x+w*(-.023+.047*math.cos(t)),
                         (1-w)*y+w*.051*math.sin(t),z-.008*w)
    tile=list(OUTFITS).index(outfit)
    uvs=[((u/65535+tile%2)/2,(v/65535+1-tile//2)/2) for u,v in data['uv']]
    if not hasattr(batch,'face_uvs'):
        batch.face_uvs={}
    for tri in data['faces']:
        batch.face_uvs[len(batch.faces)]=[uvs[i] for i in tri[1::2]]
        batch.face([vertices[i] for i in tri[::2]],SKIN,WHITE)
    if part=='head':
        # Close the open neck of the cropped mesh inside the shirt. Reuse
        # each edge direction so the bridging quads face out like the skin.
        boundary={}
        for face in data['faces']:
            ids=face[::2]
            for a,b in zip(ids,ids[1:]+ids[:1]):
                if (b,a) in boundary:
                    del boundary[b,a]
                else:
                    boundary[a,b]=True
        def bottom(p):
            return -.019+.84*(p[0]+.035),p[1]*.84,.492
        for a,b in boundary:
            pa,pb=vertices[a],vertices[b]
            batch.face([pb,pa,bottom(pa),bottom(pb)],SLOT,OUTFITS[outfit][2])


def hair(batch,outfit,c):
    data=anatomy()['head']
    points=[tuple(v/100000 for v in p) for p in data['points']]
    # Cut the cap from the actual scalp so the forehead, temples and ears stay
    # exposed. Extend the cap away from the skin along its curved surface.
    def line(p):
        x,y,z=p
        forehead=max(0.,min(1.,(x+.045)/.13))
        temple=abs(y)/.102
        return z-(.652+.092*forehead+.011*temple+.004*math.sin(58*y))
    for tri in data['faces']:
        face=[points[i] for i in tri[::2]]
        cut=[]
        for a,b in zip(face,face[1:]+face[:1]):
            va,vb=line(a),line(b)
            if va>=0:
                cut.append(a)
            if (va<0)!=(vb<0):
                mix=va/(va-vb)
                cut.append(tuple(a[i]+mix*(b[i]-a[i]) for i in range(3)))
        if len(cut)<3:
            continue
        shell=[]
        for x,y,z in cut:
            curl=(.0045*math.sin(x*203+y*47)*math.cos(y*157-z*111) if outfit=='Marina' else 0.)
            scale=1+curl/.10
            shell.append(head_point((x*1.054*scale-.001,y*1.064*scale,.70+(z-.70)*1.067*scale+.002),outfit))
        batch.face(shell,GROOM,c)
    if outfit=='Coral':
        ellipsoid(batch,(-.100,0,.678),(.051,.062,.071),shade(c,.82),GROOM,14)
        rings(batch,[(.618,-.104,0,.030,.038),(.626,-.11,0,.036,.036)],(.14,.063,.031),12)


def eyes(batch,outfit):
    for side in (-1,1):
        x,y,z=head_point(((1.246-.55)*.105,side*.3077*.113,.52+(7.2841-5.86)*.1065),outfit)
        # The eyelids are integral to the anatomical mesh; the globe and iris
        # sit behind them, only the true aperture is open.
        ellipsoid(batch,(x,y,z),(.0158,.0158,.0149),(.39,.35,.29),GROOM,14)
        ellipsoid(batch,(x+.0148,y,z),(.0018,.0065,.0065),(.044,.026,.014),GROOM,12)
        ellipsoid(batch,(x+.0163,y,z),(.0010,.0030,.0030),(.006,.005,.004),GROOM,10)
        edge=[]
        for lateral,top,thick in ((.014,.687,.002),(.022,.693,.004),(.032,.695,.005),(.044,.696,.005),
                                  (.053,.694,.0035),(.062,.690,.0012)):
            _,yy,zz=head_point((0,side*lateral,top),outfit)
            edge.append((brow_point(yy,zz-thick,outfit),brow_point(yy,zz,outfit)))
        for (a,b),(c,d) in zip(edge,edge[1:]):
            verts=[a,c,d,b]
            batch.face(verts if side>0 else verts[::-1],GROOM,shade(OUTFITS[outfit][3],1.45))


def hat(batch,outfit,c):
    if outfit=='Linen':
        # Flared, wavy straw brim and a contrasting narrow hat band.
        rings(batch,[(.746,.010,0,.137,.133),(.751,.011,0,.157,.144),
                     (.759,.009,0,.153,.141),(.765,.006,0,.107,.095),
                     (.817,-.001,0,.092,.084),(.829,-.005,0,.066,.066)],(.54,.408,.235),24)
        rings(batch,[(.765,.006,0,.109,.097),(.779,.004,0,.105,.094)],c,24)
    elif outfit=='Harbor':
        # A baseball bill projects ahead of the brow; its underside is a
        # distinct dark color visible from the sidewalk.
        rings(batch,[(.748,.095,0,.095,.087),(.754,.096,0,.096,.088)],shade(c,.49),18)
        rings(batch,[(.753,.096,0,.096,.088),(.758,.093,0,.092,.086)],c,18)
        rings(batch,[(.741,.008,0,.108,.103),(.754,.006,0,.111,.105),
                     (.786,-.005,0,.102,.092),(.816,-.009,0,.070,.070),
                     (.826,-.01,0,.032,.034)],c,20)


def clothing(batch,outfit):
    shirt,pants,skin,hair_color,accent=OUTFITS[outfit]
    width={'Coral':.93,'Harbor':1.10,'Linen':1.02,'Marina':1.04}[outfit]
    hem={'Coral':.075,'Harbor':.011,'Linen':-.018,'Marina':.084}[outfit]
    profile(batch,pants,[(-.055,.114,.157),(.039,.135,.169),(.122,.112,.146)])
    # Shaped seams, hem folds and a sloping shoulder line. The upper shoulder
    # width always reaches the fixed elbow/upper arm chain.
    regular=[(hem,.141,.175),(hem+.016,.143,.177),(hem+.032,.137,.171),
             (.172,.130,.151),(.253,.131,.155),(.358,.153,.176),
             (.412,.146,.194),(.461,.129,.201),(.485,.106,.167),(.514,.067,.075)]
    if outfit=='Marina':
        bands=[(.265,.020),(.315,.015),(.368,.013)]
    elif outfit=='Coral':
        bands=[(.125,.009),(.145,.006)]
    else:
        bands=[]
    def section(z):
        for (a,x,y),(b,xx,yy) in zip(regular,regular[1:]):
            if z<=b:
                f=max(0.,(z-a)/(b-a))
                return x+(xx-x)*f,(y+(yy-y)*f)*min(width,1.015 if z>.41 else width)
        return regular[-1][1:]
    def location(z,theta,offset=0.):
        x,y=section(z)
        pleat=.004*(.55+.45*math.cos(theta)**2)*math.sin(9*theta+3*z)*max(.1,min(1.,(.44-z)*5))
        return (x+pleat+offset)*math.cos(theta),(y+pleat+offset)*math.sin(theta),z
    heights=sorted(set([r[0] for r in regular]+[z for start,w in bands for z in (start,start+w)]))
    batch.face([location(heights[-1],j*math.tau/24) for j in range(24)],SLOT,skin)
    for lo,hi in zip(heights,heights[1:]):
        stripe=any(a<=(lo+hi)/2<a+w for a,w in bands)
        color=(CREAM if outfit=='Marina' else shade(shirt,.51)) if stripe else shirt
        for j in range(24):
            a,b=j*math.tau/24,(j+1)*math.tau/24
            batch.face([location(lo,a),location(lo,b),location(hi,b),location(hi,a)],SLOT,color)
    def patch(points,c,offset=.002):
        # Cut applique and seams on the same rings as the underlying shirt.
        # Otherwise the surface curves through a long flat pocket or placket.
        def above(poly,axis,cut,sign=1):
            result=[]
            for a,b in zip(poly,poly[1:]+poly[:1]):
                va,vb=(a[axis]-cut)*sign,(b[axis]-cut)*sign
                if va>=0: result.append(a)
                if va*vb<0:
                    f=va/(va-vb)
                    result.append(tuple(a[i]+f*(b[i]-a[i]) for i in (0,1)))
            return result
        step=math.tau/48
        first=math.floor(min(t for t,z in points)/step)
        last=math.ceil(max(t for t,z in points)/step)
        for lo,hi in zip(heights,heights[1:]):
            row=above(above(points,1,lo),1,hi,-1)
            if len(row)<3: continue
            for j in range(first,last):
                cell=above(above(row,0,j*step),0,(j+1)*step,-1)
                if len(cell)<3: continue
                area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(cell,cell[1:]+cell[:1]))
                if abs(area)<1e-9: continue
                if area<0: cell.reverse()
                batch.face([location(z,t,offset) for t,z in cell],SLOT,c)
    if outfit in ('Harbor','Linen'):
        inner=(.365,.383,.322) if outfit=='Linen' else shade(shirt,.60)
        patch([(-.12,hem+.012),(.12,hem+.012),(.15,.45),(.0,.486),(-.15,.45)],inner)
        for side in (-1,1):
            theta=.60*side
            # Small placket, pocket flap, collar leaves, and stitched yoke.
            edges=[theta-.17,theta+.17]
            patch([(edges[0],.294),(theta,.284),(edges[1],.294),(edges[1],.374),(edges[0],.374)],shade(shirt,.89))
            patch([(edges[0],.356),(theta,.347),(edges[1],.356),(edges[1],.372),(edges[0],.372)],shade(shirt,1.13),.004)
            leaf=[(-.08,.440),(-.56,.478),(-.54,.494),(-.15,.505)]
            if side>0: leaf=[(-a,z) for a,z in reversed(leaf)]
            patch(leaf,shade(shirt,1.18),.003)
        for z in (.124,.209,.29,.383):
            x,_,_=location(z,0,.006)
            ellipsoid(batch,(x,0,z),(.003,.005,.005),CREAM,GROOM,7)
    elif outfit=='Coral':
        # Repeated printed leaves follow the drape and wrap around the back.
        for row in range(3):
            for j in range(12):
                a=(j+.5*(row%2))*math.tau/12
                z=.208+row*.068
                patch([(a-.12,z),(a-.045,z+.022),(a+.12,z+.026),(a+.04,z+.005)],shade(shirt,1.42))
    else:
        # Day pack and two curved shoulder straps. The bag has a zip pocket,
        # making rear and oblique profiles distinct from the front.
        ellipsoid(batch,(-.142,0,.254),(.085,.135,.163),accent,SLOT,14)
        ellipsoid(batch,(-.198,0,.209),(.045,.111,.089),shade(accent,.79),SLOT,14)
        for side in (-1,1):
            for a,b in ((.20,.34),(.34,.44),(.44,.48)):
                t=side*.73
                patch([(t-.060,a),(t+.060,a),(t+.060,b),(t-.060,b)],shade(accent,.68),.005)
    skin_mesh(batch,'head',outfit)
    eyes(batch,outfit)
    hair(batch,outfit,hair_color)
    hat(batch,outfit,accent)


def shoe(batch,outfit,accent):
    # Ring footprint retains the original ankle-to-floor contact used by the
    # animated heel and toe rocker.
    outline=[(.179,0),(.169,.037),(.134,.057),(.070,.060),(.006,.047),
             (-.047,.046),(-.072,.030),(-.077,0),(-.072,-.030),(-.047,-.046),
             (.006,-.047),(.070,-.060),(.134,-.057),(.169,-.037)]
    sole=(.12,.107,.085) if outfit=='Harbor' else (.53,.508,.438)
    rows=[[(x,y,-.074) for x,y in outline],[(x,y,-.054) for x,y in outline],
          [(x*.96,y*.965,-.040+max(0.,.07-x)*.045) for x,y in outline],
          [(x*.81-.004,y*.77,-.028+max(0.,.09-x)*.20) for x,y in outline],
          [(x*.40-.012,y*.58,-.001+max(0.,.10-x)*.14) for x,y in outline]]
    batch.face(rows[0][::-1],SLOT,sole)
    for k,(a,b) in enumerate(zip(rows,rows[1:])):
        c=sole if k==0 else (shade(accent,.65) if k==1 else accent)
        for i in range(len(a)):
            j=(i+1)%len(a)
            batch.face([a[i],a[j],b[j],b[i]],SLOT,c)
    batch.face(rows[-1],SLOT,accent)
    if outfit in ('Harbor','Marina'):
        for i in range(3):
            x=.048+i*.012
            z=.007-i*.003
            batch.face([(x-.003,-.025,z),(x+.004,-.025,z),(x+.013,.025,z),(x+.005,.025,z)],SLOT,shade(CREAM,.73))


def model(part,outfit,batch):
    if Wardrobe.model(batch,outfit,part):
        return
    shirt,pants,skin,_,accent=OUTFITS[outfit]
    if part=='Body':
        clothing(batch,outfit)
    elif part=='Arm':
        profile(batch,skin,[(-.300,.039,.040),(-.271,.048,.047),(-.188,.059,.052),(-.085,.059,.057),(-.029,.064,.061)])
        cuff={'Coral':-.087,'Harbor':-.189,'Linen':-.226,'Marina':-.139}[outfit]
        profile(batch,shirt,[(cuff,.060,.063),(cuff+.009,.072,.073),(cuff+.032,.074,.070),(-.025,.076,.073),
                             (.002,.065,.060),(.019,.050,.045),(.031,.031,.027),(.035,.014,.013)])
        if outfit in ('Harbor','Linen'):
            profile(batch,shade(shirt,1.18),[(cuff+.006,.073,.074),(cuff+.039,.075,.073)])
    elif part=='Forearm':
        rings(batch,[(-.218,.002,0,.033,.030),(-.190,.002,0,.034,.033),(-.130,-.001,0,.047,.043),
                     (-.069,-.006,0,.055,.048),(-.012,0,0,.046,.044),(.016,0,0,.034,.035)],skin)
        skin_mesh(batch,'hand',outfit)
    elif part=='Thigh':
        profile(batch,skin,[(-.437,.054,.051),(-.399,.066,.063),(-.267,.083,.070),(-.124,.092,.081)])
        long=outfit in ('Harbor','Linen','Marina')
        hem=-.427 if long else -.224
        profile(batch,pants,[(hem,.068 if long else .091,.070 if long else .085),(hem+.019,.076 if long else .099,.079 if long else .091),
                             (-.198,.093,.090),(-.08,.105,.091),(.023,.090,.080)])
    elif part=='Shin':
        if outfit=='Coral':
            profile(batch,skin,[(-.397,.035,.032),(-.294,.042,.039),(-.170,.064,.055),(-.072,.064,.056),(.014,.051,.050)])
            bottom=-.348
        else:
            bottom=-.273 if outfit=='Linen' else -.374
            profile(batch,skin, [(-.402,.035,.036),(-.27,.045,.043),(-.21,.056,.052)])
            profile(batch,pants,[(bottom,.058,.055),(bottom+.012,.066,.06),(bottom+.039,.061,.058),
                                  (-.142,.073,.065),(-.045,.072,.063),(.014,.060,.055)])
        if outfit in ('Coral','Marina'):
            profile(batch,shade(CREAM,.77),[(-.399,.040,.038),(-.375,.046,.041),(bottom+.006,.044,.040)])
    elif part=='Shoe':
        shoe(batch,outfit,accent)
    else:
        raise ValueError('Unknown pedestrian part '+part)


def build(Batch,export):
    for outfit in OUTFITS:
        for part in PARTS:
            batch=Batch()
            model(part,outfit,batch)
            export(f'KWP_{outfit}_{part}',batch,role='pedestrian_part',collision=False,
                   metadata=dict(outfit=outfit,part=part))
    # Routes 18/19 pass the Greene street camera together. Keep texture-tile
    # indices independent of this street-level rotation.
    return dict(outfits=['Linen','Marina','Coral','Harbor'],parts=list(PARTS))
