"""Side elevations, thresholds and planted lot edges on the mapped street blocks.

Coordinates are metres in the original footprint's local exterior-wall frame.
Window arrangements and gardens are interpretations of neighborhood building types.
The City's historic design guide documents the side-mounted and top-hinged shutters:
https://www.cityofkeywest-fl.gov/DocumentCenter/View/1551/HARC-Guidelines-PDF
"""
from collections import Counter
import json
import math
from pathlib import Path

from KeyWestArchitecture import (_Facade, _Grid, _area, _bbox, _edges,
                                 _inside, _overlaps, _segment_distance)
from KeyWestResidentialStreets import (GLASS, METAL, PLASTER, SHELL_PAINT, SHUTTERS,
                                       TRIM, WOOD, _bays, _cut_wall, panel)

ROOT=Path(__file__).resolve().parents[1]
PAVING='KWF_StreetPaving'
BRICK='KWO_FitzpatrickBrick'
SOIL='KWF_GardenSoil'
LEAF='KWF_StreetLeaf'
RETAIL={'timber_shop','duval_shop','shopping_arcade','lodging_gallery','service_bays'}


def quadrilateral(f,left,right,near,far,z,slot,tint):
    # u cross outward points downward in the Key West north/east frame.
    f.face([(left,far,z),(right,far,z),(right,near,z),(left,near,z)],slot,tint)


class LotClearance:
    """Check the actual land, building and road data, then reserve nearby additions."""
    def __init__(self,safety,grounds,fronts):
        self.safety=safety
        self.index=_Grid()
        self.shapes=[]
        # These two blocks already have surveyed paving, street furniture and gardens.
        for l,b,r,t in ((-746,-3727,-515,-3558),(-765,-3849,-637,-3700)):
            self.reserve([(l,b),(r,b),(r,t),(l,t)],'existing_paving')
        from KeyWestOldTownStreet import KINO_OUTER
        self.reserve(KINO_OUTER,'building')
        for r in fronts:
            f=_Facade(None,r['q'],r['r'])
            self.reserve(f.strip(.18,f.length-.18,.06,r['reach']+.03),r['feature'])
        for route in grounds['pedestrians']:
            path=_Facade(None,route['start'][:2],route['end'][:2])
            self.reserve(path.strip(-.48,path.length+.48,-.48,.48),'pedestrian')
        crowns=json.loads((ROOT/'Art/KeyWestHarbour/Data/canopy.json').read_bytes())
        original=json.loads((ROOT/'Art/KeyWest/Exports/assets.json').read_bytes())['placements']
        for item in (grounds['foliage']+crowns['placements']+
                     [p for p in original if p['asset'].startswith('KW_Palm')]):
            x,y=item['position_m'][:2]
            rad=max(.42,.53*item['scale'][0])
            self.reserve([(x-rad,y-rad),(x+rad,y-rad),(x+rad,y+rad),(x-rad,y+rad)],'trunk')

    def reserve(self,poly,owner):
        bounds=_bbox(poly)
        self.index.add(len(self.shapes),bounds)
        self.shapes.append((poly,bounds,owner))

    def clear(self,poly,row,ground=False):
        if not self.safety.clear(poly,row['index']):
            return False
        extent=_bbox(poly,.045)
        for i in self.index.query(extent):
            other,box,owner=self.shapes[i]
            if (ground and owner==row['feature']) or (owner=='existing_paving' and not ground):
                continue
            if _overlaps(extent,box) and (_inside(other[0],poly) or _inside(poly[0],other) or
                    any(_segment_distance(a,b,c,d)<.045 for a,b in _edges(poly) for c,d in _edges(other))):
                return False
        return True


def shutter_hood(f,t,z,width,reach,tint):
    """A top-hinged Bahama shutter with tilted, individually spaced blades."""
    bottom=z-.58
    front=min(reach-.025,.59)
    near=.19
    for i in range(6):
        v=i/6
        d=near+(front-near)*v
        y=z+(bottom-z)*v
        f.face([(t-width/2,d+.048,y-.067),(t+width/2,d+.048,y-.067),
                (t+width/2,d,y),(t-width/2,d,y)],WOOD,tint)
    for edge in (t-width/2,t+width/2):
        f.face([(edge-.036,front,bottom),(edge+.036,front,bottom),
                (edge+.036,near,z),(edge-.036,near,z)],WOOD,tint)
    panel(f,t-width/2-.035,t+width/2+.035,front,bottom-.05,bottom+.03,WOOD,tint)


def side_window(f,op,hood,tint,reach,key):
    a,b,lo,hi,_,idx=op
    # Cut-wall skin lies at 13 cm. Front casing and drip sill project beyond it.
    depth=.172
    back=.068
    outer=((a-.062,lo-.06),(b+.062,lo-.06),(b+.062,hi+.06),(a-.062,hi+.06))
    inner=((a,lo),(b,lo),(b,hi),(a,hi))
    for i in range(4):
        j=(i+1)%4
        v,w=outer[i],outer[j]
        p,q=inner[i],inner[j]
        f.face([(v[0],depth,v[1]),(w[0],depth,w[1]),(q[0],depth,q[1]),(p[0],depth,p[1])],WOOD,TRIM)
        f.face([(p[0],depth,p[1]),(q[0],depth,q[1]),(q[0],back,q[1]),(p[0],back,p[1])],WOOD,(.35,.32,.27))
    pane=((.035,.071,.079),(.07,.113,.112),(.051,.083,.091))[(key+idx)%3]
    panel(f,a,b,back,lo,hi,GLASS,pane)
    mid=(a+b)/2
    panel(f,mid-.027,mid+.027,.093,lo,hi,WOOD,TRIM)
    y=lo+(hi-lo)*.52
    panel(f,a,b,.097,y-.026,y+.026,WOOD,TRIM)
    if key%4==idx%4:
        panel(f,a,b,.079,hi-.24*(hi-lo),hi,WOOD,(.30,.285,.215))
    f.box(mid,.172,lo-.068,b-a+.22,.16,.07,WOOD,TRIM)
    if hood:
        shutter_hood(f,mid,hi+.09,b-a+.17,reach,tint)


def side_elevation(f,model,style,key,reach):
    ground=model['ground']
    height=min(model['top'](f.q),model['top'](f.r))-ground
    home=style not in RETAIL
    count=min(6,max(1,round((f.length-1.65)/(3.15 if home else 4.30))))
    floors=min(3,max(1,int((height+.21)/2.83)))
    openings=[]
    margin=.72
    pitch=(f.length-margin*2)/count
    for floor in range(floors):
        low=ground+(1.04 if home else 1.32)+floor*2.88
        high=min(low+(1.22 if home else .98),ground+height-.28)
        if high<low+.42:
            continue
        for j in range(count):
            center=margin+(j+.5)*pitch
            width=min(pitch*.64,1.09 if home else 1.46)
            openings.append((center-width/2,center+width/2,low,high,'window',j+floor*count))
    paint=SHELL_PAINT[model['wall_color']]
    material=WOOD if home and style!='bungalow' else PLASTER
    _cut_wall(f,model,openings,.17,f.length-.17,.13,material,paint,[])
    leaf=SHUTTERS[(key//17)%len(SHUTTERS)]
    hoods=0
    for op in openings:
        hood=home and reach>.52 and ((key>>5)+op[-1])%3!=1
        side_window(f,op,hood,leaf,reach,key)
        hoods+=int(hood)
    # Downpipe, gathering shoe and straps stop short of the ground plane.
    x=.32 if key%2 else f.length-.32
    top=model['top'](f.point(x,0,ground)[:2])-.14
    low=ground+.21
    f.box(x,.184,(top+low)/2,.10,.087,top-low,METAL,(.34,.35,.32))
    f.box(x,.213,low,.109,.145,.091,METAL,(.29,.29,.26))
    for z in (low+.35,top-.55):
        f.box(x,.186,z,.126,.11,.048,METAL,(.24,.245,.22))
    meter=key%3!=2 and height>2.7
    if meter:
        # Keep the hand-sized meter in the end pier, clear of all glazed bays.
        x=.64 if x>f.length*.5 else f.length-.64
        trim=(.246,.267,.242)
        f.box(x,.18,ground+.63,.047,.064,1.13,METAL,trim)
        f.box(x,.195,ground+1.36,.34,.12,.46,METAL,(.34,.357,.327))
        f.face([(x+.102*math.cos(i*math.tau/10),.265,ground+1.40+.102*math.sin(i*math.tau/10))
                for i in range(10)],WOOD,(.112,.123,.109))
        f.face([(x+.078*math.cos(i*math.tau/10),.272,ground+1.40+.078*math.sin(i*math.tau/10))
                for i in range(10)],GLASS,(.22,.258,.222))
        panel(f,x-.044,x+.044,.278,ground+1.397,ground+1.416,WOOD,(.052,.054,.044))
    return len(openings),hoods,meter


def plant(f,x,d,z,size,key):
    """Broad folded tropical leaves rise in a rosette, with contrasting lit ribs."""
    hue=((.072,.222,.075),(.092,.258,.119),(.164,.257,.074))[(key//5)%3]
    for j in range(8):
        angle=key%360*.01745+j*2.39996
        co,si=math.cos(angle),math.sin(angle)
        length=size*(.84+.09*(j%3))
        mid=length*.49
        w=length*.16
        start=(x,d,z+.02)
        ridge=(x+co*mid,d+si*mid,z+length*.72)
        left=(ridge[0]-si*w,ridge[1]+co*w,ridge[2]-.15*length)
        right=(ridge[0]+si*w,ridge[1]-co*w,ridge[2]-.15*length)
        tip=(x+co*length,d+si*length,z+length*(.38+.14*(j%3)))
        f.face([start,left,tip,ridge],LEAF,hue)
        f.face([start,ridge,tip,right],LEAF,tuple(v*.66 for v in hue))


def planted_bed(f,a,b,near,far,z,key):
    if b-a<1.02 or far-near<1.0:
        return 0
    quadrilateral(f,a,b,near,far,z+.055,SOIL,(.215,.15,.087))
    # The segmented stone edge separates the planting bed from its walk.
    mid=(a+b)/2
    f.box(mid,far-.040,z+.068,b-a,.078,.112,PAVING,(.50,.45,.36))
    for x in (a+.040,b-.040):
        f.box(x,(near+far-.078)/2,z+.066,.078,far-near-.078,.107,PAVING,(.51,.47,.39))
    count=min(6,max(1,int((b-a)/1.10)))
    spacing=(b-a-.16)/count
    size=min(.63,(far-near)*.40,spacing*.43)
    for j in range(count):
        x=a+.08+(j+.5)*spacing
        d=(near+far)*.5+(-.07 if j%2 else .07)
        plant(f,x,d,z+.055,size,key+j*17)
    return count


def forecourt(f,model,row,style,key,far):
    z=model['ground']
    a,b=.30,f.length-.30
    near=.080
    counts=Counter()
    if style in RETAIL:
        base=(.45,.416,.348) if style!='service_bays' else (.31,.323,.308)
        # Paving follows the lot/front alignment. Expansion joints subdivide large
        # spans, with a slightly downhill bevel at the outer concrete edge.
        n=max(1,round((b-a)/2.15))
        rows=max(1,round((far-near)/1.80))
        quadrilateral(f,a,b,near,far,z+.035,PAVING,(.225,.203,.175))
        brick=style=='timber_shop' and key%3==0
        for j in range(n):
            left=a+j*(b-a)/n+.011
            right=a+(j+1)*(b-a)/n-.011
            for i in range(rows):
                lower=near+(far-near)*i/rows+.009
                upper=near+(far-near)*(i+1)/rows-.009
                shade=.89+.026*((key+j*3+i*7)%6)
                tone=(.45,.292,.179) if brick else base
                quadrilateral(f,left,right,lower,upper,z+.058,BRICK if brick else PAVING,
                              tuple(c*shade for c in tone))
        counts['shop_forecourts']=1
    else:
        bays,entry=_bays(.20,f.length-.20,style in ('bungalow','walkup'),style,key,2)
        door=bays[entry][0]
        half=min(.71,door-a,b-door)
        # Two planted/graveled yard panels meet the concrete path and carry
        # high-frequency ground normals all the way to the bottom step. Use
        # imagery beneath the lot again beyond the edges of this private plot.
        gravel=(key>>12)%4==0
        ground_color=(.43,.385,.292) if gravel else ((.215,.278,.130),(.252,.275,.149),
                                                     (.174,.224,.098))[(key>>6)%3]
        for l,r in ((a,door-half),(door+half,b)):
            if r-l>.07:
                quadrilateral(f,l,r,near,far,z+.024,PAVING if gravel else SOIL,ground_color)
        n=max(1,round((far-near)/1.10))
        quadrilateral(f,door-half,door+half,near,far,z+.032,PAVING,(.19,.175,.147))
        for i in range(n):
            lower=near+(far-near)*i/n+.010
            upper=near+(far-near)*(i+1)/n-.010
            tone=.97+.027*((key+i*3)%4)
            quadrilateral(f,door-half,door+half,lower,upper,z+.052,PAVING,
                          tuple(c*tone for c in (.49,.465,.398)))
        counts['entrance_walks']=1
        # The deck, open stair and a full walk stay clear of all leaves.
        near_bed=max(row['reach']+.12,far-1.54)
        for j,(left,right) in enumerate(((a,door-half-.10),(door+half+.10,b))):
            count=planted_bed(f,left,right,near_bed,far,z,key+j*41)
            counts['rosettes']+=count
            counts['planting_beds']+=bool(count)
    return counts


def decorate(g,row,model,style,key,context):
    front=_Facade(g,row['q'],row['r'])
    record=dict(sides=[],forecourt_depth_m=0.)
    counts=Counter()
    # Select only the adjacent exterior returns. Preserve party walls, inner
    # courtyards and short jogs. A narrow side yard permits sash but no hoods.
    outer=model['outer'] if _area(model['outer'])>0 else model['outer'][::-1]
    for q,r in _edges(outer):
        if not (tuple(r)==tuple(front.q) or tuple(q)==tuple(front.r)) or not 4.2<=math.dist(q,r)<=38.:
            continue
        f=_Facade(g,q,r)
        if abs(sum(front.u[i]*f.u[i] for i in (0,1)))>.77:
            continue
        for reach in (.65,.31):
            strip=f.strip(.145,f.length-.145,.055,reach)
            if not context.clear(strip,row):
                continue
            windows,hoods,meter=side_elevation(f,model,style,key+len(record['sides'])*23,reach)
            record['sides'].append(dict(q=q,r=r,reach=reach))
            counts.update(side_elevations=1,side_windows=windows,bahama_shutters=hoods,
                          downpipes=1,meter_boxes=int(meter))
            context.reserve(strip,row['feature'])
            break
    # Try whole useful slabs rather than clipping isolated triangles into lanes.
    # Outermost limit is the street setback, capped for lots without parcel data.
    for depth in (6.,4.6,3.55,2.6,1.85,1.1):
        strip=front.strip(.275,front.length-.275,.065,depth+.035)
        if context.clear(strip,row,ground=True):
            counts.update(forecourt(front,model,row,style,key,depth))
            record['forecourt_depth_m']=depth
            context.reserve(strip,row['feature'])
            break
    return record,counts
