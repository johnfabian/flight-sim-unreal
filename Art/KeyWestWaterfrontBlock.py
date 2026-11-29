"""Original Mallory Square architecture on eight mapped Key West footprints.

The 2023 NAIP mosaic supplies roof massing and colors. Facades are artistic
reconstructions informed by the operators' building and historical records.
All geometry uses the existing north/east/up metre Batch interface.
"""
from collections import Counter, defaultdict
import hashlib
import math
from pathlib import Path
import struct

from GenerateKeyWest import clean_ring, split_polygon
from KeyWestArchitecture import (_Facade, _Geometry, _Safety, _area, _details,
                                _edges, _model, _point_distance, _roof_edges)
from KeyWestRoofscape import (_custom_house, _facades, _hood, _quad, _roof_element)

ROOT = Path(__file__).resolve().parents[1]
FEATURES = {
    'way/83421475/0':'CustomHouse', 'way/233822439/0':'NavalStorehouse',
    'way/281907639/0':'Aquarium', 'way/924461634/0':'Cistern',
    'way/83442084/0':'ArtGallery', 'way/281907625/0':'ShipwreckMuseum',
    'way/281907638/0':'ConchFritters', 'relation/7265186/0':'OpalCourtyard',
}
SELECTED_IDS = frozenset(FEATURES)
MATERIALS = {
    'KWQ_'+name:dict(color=[1,1,1],roughness=rough,vertex_color=True,metallic=metal)
    for name,rough,metal in [('PaintedWood',.72,0),('Plaster',.81,0),('Limestone',.85,0),
                             ('Glass',.26,.025),('Hardware',.48,.62),('Canvas',.88,0),
                             ('WeatheredMetal',.71,.12),('Timber',.79,0)]
}
REFERENCES = {
    'custom_house':'https://www.kwahs.org/key-west-museum-of-art-history-at-the-custom-house/',
    'custom_house_survey':'https://tile.loc.gov/storage-services/master/pnp/habshaer/fl/fl0100/fl0139/data/fl0139data.pdf',
    'aquarium':'https://www.keywestaquarium.com/aquarium-history',
    'shipwreck':'https://www.mallorysquare.com/key-west/locals-guide/',
    'shops':'https://catalog.archives.gov/id/77843314',
    'opal':'https://www.opalcollection.com/opal-key/',
}
BRICK, TILE, STONE = 'KWX_Brick','KWX_Terracotta','KWQ_Limestone'
WOOD, METAL, GLASS = 'KWQ_PaintedWood','KWQ_WeatheredMetal','KWQ_Glass'
TRIM = (.73,.70,.59)
BROWN = (.13,.076,.038)
GLAZING = (.033,.071,.082)


def center(ring):
    return tuple(sum(p[i] for p in ring)/len(ring) for i in (0,1))


def ccw(ring):
    points = list(map(tuple,ring))
    return points if _area(points)>0 else points[::-1]


def window(f, x, bottom, w, h, depth=0):
    """Sash, shaded reveals, recessed two-light glass, and occasional drawn blinds."""
    n,e,_=f.point(x,depth,bottom)
    code=(round(n*17)+round(e*7)+round(bottom*37))%11
    glass=[(.019,.038,.050),(.023,.051,.056),(.050,.059,.050),
           (.012,.025,.032),(.032,.054,.059)][code%5]
    inner,outer=depth+.030,depth+.18
    for sign in (-1,1):
        edge=x+sign*w/2
        f.box(edge+sign*.043,(inner+outer)/2,bottom+h/2,.086,outer-inner,h+.13,WOOD,TRIM)
    f.box(x,(inner+outer)/2,bottom+h+.055,w+.17,outer-inner,.11,WOOD,TRIM)
    mid=bottom+h*.5
    _quad(f,x-w/2,x+w/2,inner,bottom,mid,GLASS,glass)
    _quad(f,x-w/2,x+w/2,inner,mid,bottom+h,GLASS,tuple(c*1.22 for c in glass))
    if code in (1,4,7):
        stop=bottom+h*(.43+.13*(code%3))
        _quad(f,x-w/2,x+w/2,inner+.009,stop,bottom+h,'KWQ_Canvas',(.15,.145,.115))
        f.box(x,inner+.025,stop,w,.035,.036,WOOD,(.20,.18,.14))
    f.box(x,inner+.042,mid,w,.058,.063,WOOD,(.38,.38,.32))
    f.box(x,inner+.042,bottom+h/2,.048,.058,h,WOOD,(.40,.39,.33))
    f.box(x,depth+.115,bottom-.09,w+.34,.26,.10,STONE,(.55,.54,.47))


def arch(f, left, right, ground, height, recess, brick=True):
    """An open masonry bay, with an extruded soffit and an inset back wall."""
    mid=(left+right)/2
    radius=(right-left)*.367
    spring=ground+height-radius-.53
    thickness=.45
    jamb_depth=.045
    masonry=BRICK if brick else 'KWQ_Plaster'
    wall=(.42,.14,.078) if brick else (.71,.69,.52)
    surround=(.56,.25,.14) if brick else (.78,.75,.61)
    # Side piers are full-depth boxes and stop at the spring line. The curved
    # extrados and its wall above are real geometry; no polygon covers the hole.
    for start,end in ((left,mid-radius),(mid+radius,right)):
        f.box((start+end)/2,-thickness/2,(ground+spring)/2,end-start,thickness,spring-ground,masonry,wall)
        f.box((start+end)/2,-.18,ground+.15,end-start,.50,.30,STONE,surround)
    for i in range(12):
        theta,phi = math.pi*i/12,math.pi*(i+1)/12
        a,b = [(mid+radius*math.cos(s),spring+radius*math.sin(s)) for s in (theta,phi)]
        aa,bb = [(mid+(radius+.26)*math.cos(s),spring+(radius+.26)*math.sin(s)) for s in (theta,phi)]
        f.face([(b[0],0,b[1]),(a[0],0,a[1]),(a[0],0,ground+height),(b[0],0,ground+height)],masonry,wall)
        f.face([(a[0],-thickness,a[1]),(b[0],-thickness,b[1]),(b[0],-thickness,ground+height),(a[0],-thickness,ground+height)],masonry,wall)
        f.face([(a[0],0,a[1]),(b[0],0,b[1]),(b[0],-thickness,b[1]),(a[0],-thickness,a[1])],masonry,tuple(c*.62 for c in wall))
        color = tuple(c*(.88+.12*(i%3)/2) for c in surround)
        f.face([(b[0],jamb_depth,b[1]),(a[0],jamb_depth,a[1]),(aa[0],jamb_depth,aa[1]),(bb[0],jamb_depth,bb[1])],STONE,color)
    for x0,x1 in ((left,mid-radius),(mid+radius,right)):
        _quad(f,x0,x1,0,spring,ground+height,masonry,wall)
        _quad(f,x1,x0,-thickness,spring,ground+height,masonry,wall)
    for z1,z2,d in ((ground,ground+.23,.02),(ground+height-.15,ground+height,.02)):
        f.box(mid,(d-recess)/2,(z1+z2)/2,right-left,d+recess,z2-z1,STONE,TRIM)
    _quad(f,left,right,-recess,ground,ground+height,masonry,tuple(c*.60 for c in wall))
    window(f,mid,ground+.73,min(radius*1.12,1.18),2.05,-recess)


def ridge_roof(g, b, eave, slope, mat, color):
    """Two ridge-clipped planes per source triangle; gables close end walls."""
    ring=ccw(b['outer'])
    q,r=max(_edges(ring),key=lambda edge:math.dist(*edge))
    dx,dy=(r[0]-q[0])/math.dist(q,r),(r[1]-q[1])/math.dist(q,r)
    def across(p): return (p[1]-q[1])*dx-(p[0]-q[0])*dy
    low,high=min(map(across,ring)),max(map(across,ring))
    middle=(low+high)/2
    def offset(p): return across(p)-middle
    def roof_z(p): return eave+slope*((high-low)/2-abs(offset(p)))
    for tri in b['roof_triangles_ne']:
        for sign in (False,True):
            poly=split_polygon(tri,offset,sign)
            poly=[p for i,p in enumerate(poly) if math.dist(p,poly[i-1])>1e-5]
            if len(poly)>2 and abs(_area(poly))>1e-5:
                g.face([(*p,roof_z(p)) for p in ccw(poly)],mat,color)
    for a,bp in _edges(ring):
        chain=[a]
        if offset(a)*offset(bp)<0:
            t=offset(a)/(offset(a)-offset(bp))
            chain.append(tuple(x+t*(y-x) for x,y in zip(a,bp)))
        chain.append(bp)
        for p,s in zip(chain,chain[1:]):
            pts=[(*p,eave),(*s,eave)]
            if roof_z(s)>eave+.001: pts.append((*s,roof_z(s)))
            if roof_z(p)>eave+.001: pts.append((*p,roof_z(p)))
            if len(pts)>2: g.face(pts,WOOD,(.65,.64,.56))
    return roof_z


def custom_house(g,b,Batch):
    ground=b['ground_m']
    eave=ground+13.1
    # Retain the verified upper hip and cross gables from the previous museum.
    # All structural walls below the eave are rebuilt, exposing the veranda.
    def roof_only(name,source,position,**kwargs):
        for face,slot,col in zip(source.faces,source.face_slots,source.colors):
            points=[tuple(x+y for x,y in zip(source.vertices[i],position)) for i in face]
            if min(p[2] for p in points)>=eave-.001:
                g.face(points,source.slots[slot],col)
    _custom_house(b,Batch,roof_only)
    # HABS FL-187 pp. 5–6: an east/west gabled central block, stone coping,
    # five attic openings, banded arched sash, and hipped side wings.
    bounds=b['outer']
    north=(min(p[0] for p in bounds)+max(p[0] for p in bounds))/2
    west=min(p[1] for p in bounds)-.45
    east=max(p[1] for p in bounds)+.45
    half=5.85
    foot=eave+.55
    peak=eave+9.85
    coping=(.48,.27,.165)
    for a,c,az,cz in ((north-half,north,foot,peak),(north,north+half,peak,foot)):
        g.face([(a,west-.24,az),(c,west-.24,cz),(c,east+.24,cz),(a,east+.24,az)],
               TILE,(.40,.097,.046))
    for sign,edge in ((1,west),(-1,east)):
        f=_Facade(g,(north-sign*half,edge),(north+sign*half,edge))
        start=ground+4.87
        f.face([(0,0,start),(2*half,0,start),(2*half,0,foot),(half,0,peak),(0,0,foot)],
               BRICK,(.39,.097,.049))
        for x in (0,2*half):
            cheek=[(x,0,start),(x,-2.8,start),(x,-2.8,foot),(x,0,foot)]
            f.face(cheek if x==0 else cheek[::-1],BRICK,(.35,.094,.051))
        for x0,x1,z0,z1 in ((0,half,foot,peak),(half,2*half,peak,foot)):
            f.face([(x0,.29,z0),(x1,.29,z1),(x1,.29,z1+.22),(x0,.29,z0+.22)],STONE,coping)
            f.face([(x0,.29,z0+.22),(x1,.29,z1+.22),(x1,-.30,z1+.22),(x0,-.30,z0+.22)],STONE,coping)
        for j in range(5):
            x=half+(j-2)*1.72
            if j!=2:
                window(f,x,ground+5.32,1.09,2.37)
            window(f,x,ground+9.37,1.14,2.27)
            # Shallow masonry arch and central keystone over the third-floor sash.
            for k in range(8):
                lo,hi=math.pi*k/8,math.pi*(k+1)/8
                def arch_pt(theta,r):
                    return (x+r*math.cos(theta),.22,ground+11.68+r*math.sin(theta))
                f.face([arch_pt(lo,.64),arch_pt(lo,.82),arch_pt(hi,.82),arch_pt(hi,.64)],STONE,coping)
            attic_x=half+(j-2)*.76
            _quad(f,attic_x-.19,attic_x+.19,.035,foot+1.5,foot+3.1,'KWQ_Timber',(.04,.022,.013))
        for level in (ground+8.86,foot+.65):
            width=2*half if level<foot else 2*half-1.25
            f.box(half,.04,level,width,.45,.17,STONE,coping)
        for x in (.10,2*half-.10):
            f.box(x,.13,foot+.04,.50,.53,.43,STONE,coping)
    # Two rear stacks and one front stack are documented. The old hip supplies
    # two stacks already; this corbeled third chimney flanks the west gable.
    stack=(north+7.2,west+5.05)
    for z,w,h,color in ((eave+3.65,1.12,6.8,(.39,.11,.063)),(eave+6.97,1.37,.31,coping),
                        (eave+7.23,1.48,.20,(.43,.15,.083))):
        g.box((*stack,z),(w,w*1.13,h),BRICK,color)
    holes=0
    for q,r in _edges(ccw(b['outer'])):
        f=_Facade(g,q,r)
        length=f.length
        count=max(1,round(length/4.5))
        if length>7:
            for j in range(count):
                arch(f,j*length/count,(j+1)*length/count,ground,4.85,2.65)
                holes+=1
        else:
            _quad(f,0,length,0,ground,ground+4.85,BRICK,(.45,.13,.073))
        _quad(f,0,length,0,ground+4.85,eave,BRICK,(.45,.13,.073))
        for level in (4.92,8.97,12.94):
            f.box(length/2,.035,ground+level,length+.06,.35,.18,STONE,(.51,.25,.15))
        if length>3:
            for j in range(count):
                t=(j+.5)*length/count
                for z in (5.36,9.43):
                    window(f,t,ground+z,min(1.33,length/count*.52),2.35)
                    f.box(t,.105,ground+z+2.50,1.72,.23,.13,STONE,(.51,.27,.18))
        if length>12:
            f.box(length*.96,.13,ground+7.0,.13,.14,12.9,'KWQ_Hardware',(.17,.11,.07))
            # Broad, shallow entry flight with stone nosings at the central bay.
            for z,d in ((.08,1.20),(.16,.78)):
                f.box(length/2,d/2,ground+z/2,3.15,d,z,STONE,(.49,.44,.36))
    return dict(open_arcade_bays=holes,arcade_depth_m=2.65,central_gable_rise_m=peak-eave)


def balcony(f, ground, height, paint):
    """Full-height recessed hotel rooms, flanked by corner masonry returns."""
    length=f.length
    reach=min(1.38,length*.10)
    bay=length/max(1,round(length/4.7))
    floors=3
    for i in range(floors):
        z0=ground+height*i/floors
        z1=ground+height*(i+1)/floors
        f.box(length/2,-reach/2,z0+.1,length,reach,.2,STONE,TRIM)
        _quad(f,0,length,-reach,z0+.2,z1,'KWQ_Plaster',paint)
        for j in range(round(length/bay)):
            x=(j+.5)*bay
            window(f,x,z0+.45,bay*.59,2.20,-reach)
            if i:
                f.box(x,-.075,z0+1.22,bay,.1,.11,WOOD,TRIM)
                f.box(x,-.075,z0+.39,bay,.08,.07,WOOD,TRIM)
                for k in range(8):
                    f.box(x+bay*((k+.5)/8-.5),-.07,z0+.80,.047,.052,.81,WOOD,TRIM)
            f.box(x-bay/2+.10,-.11,(z0+z1)/2,.20,.23,z1-z0,WOOD,TRIM)
        for x in (0,length):
            f.box(x,-reach/2,(z0+z1)/2,.14,reach,z1-z0,'KWQ_Plaster',paint)
    f.box(length/2,-reach/2,ground+height-.06,length,reach,.12,STONE,TRIM)


def courtyard_roof(g,b,eave):
    rings=[ccw(b['outer'])]+[ccw(h) for h in b['holes']]
    edges=[edge for ring in rings for edge in _edges(ring)]
    def surface(p):
        return eave+min(5.6,.62*min(_point_distance(p,*edge) for edge in edges))
    # Sample the footprint's own triangulation, so the interior courtyard and
    # perimeter notches remain open. Equal-depth subdivision avoids T junctions.
    for tri in b['roof_triangles_ne']:
        row=ccw(tri)
        n=12
        def point(i,j):
            p=tuple(row[0][k]+(row[1][k]-row[0][k])*i/n+(row[2][k]-row[0][k])*j/n for k in range(2))
            return (*p,surface(p))
        grid={(i,j):point(i,j) for i in range(n+1) for j in range(n+1-i)}
        for i in range(n):
            for j in range(n-i):
                g.face([grid[i,j],grid[i+1,j],grid[i,j+1]],METAL,(.215,.264,.250))
                if j<n-i-1:
                    g.face([grid[i+1,j],grid[i+1,j+1],grid[i,j+1]],METAL,(.215,.264,.250))
    return surface


def dormer(f,t,z):
    w=1.36
    f.face([(t-w,-1.8,z),(t+w,-1.8,z),(t+w,-1.8,z+1.3),
            (t,-1.8,z+2.3),(t-w,-1.8,z+1.3)],WOOD,(.81,.78,.66))
    window(f,t,z+.15,1.15,1,-1.8)
    for sign in (-1,1):
        e=t+sign*w
        roof=[(t,-1.55,z+2.36),(e,-1.55,z+1.32),(e,-5.5,z+1.32),(t,-5.5,z+2.36)]
        face=[(e,-1.8,z),(e,-5.5,z),(e,-5.5,z+1.3),(e,-1.8,z+1.3)]
        f.face(roof if sign>0 else roof[::-1],METAL,(.29,.32,.305))
        f.face(face if sign>0 else face[::-1],WOOD,TRIM)


def resort(g,b):
    z=b['ground_m']
    top=z+10.9
    surface=courtyard_roof(g,b,top)
    count=0
    for ring in [ccw(b['outer'])]+[ccw(h)[::-1] for h in b['holes']]:
        for q,r in _edges(ring):
            f=_Facade(g,q,r)
            if f.length>=7:
                balcony(f,z,top-z,(.69,.64,.50))
                for j in range(int(f.length//9)):
                    t=f.length*(j+.5)/int(f.length//9)
                    x,y,_=f.point(t,-2.2,0)
                    dormer(f,t,surface((x,y))-.25)
                    count+=1
            else:
                _quad(f,0,f.length,0,z,top,'KWQ_Plaster',(.70,.65,.55))
            f.box(f.length/2,-.02,top-.13,f.length,.46,.26,WOOD,TRIM)
    return dict(roof_dormers=count,open_courtyards=len(b['holes']))


def tower(g,b,z):
    ring=ccw(b['outer'])
    target=center(ring)
    # Place the four feet in one broad mapped roof section near the western end.
    q,r=max(_edges(ring),key=lambda edge:math.dist(*edge))
    u=((r[0]-q[0])/math.dist(q,r),(r[1]-q[1])/math.dist(q,r))
    v=(-u[1],u[0])
    def pt(x,y,h):
        return (target[0]+u[0]*x+v[0]*y,target[1]+u[1]*x+v[1]*y,z+h)
    def rod(a,b,radius):
        # Use the recording Batch's regular octagonal timber beam.
        from GenerateKeyWestDetail import Batch
        beam=Batch()
        beam.rod(a,b,radius,'KWQ_Timber',sides=6)
        for face in beam.faces: g.face([beam.vertices[i] for i in face],'KWQ_Timber',BROWN)
    corners=[(-1,-1),(1,-1),(1,1),(-1,1)]
    def half(height): return 3.05-.055*(height-4)
    for x,y in corners:
        rod(pt(x*half(3),y*half(3),3),pt(x*half(19.8),y*half(19.8),19.8),.16)
    for h,up in ((4,8.8),(8.8,13.4),(13.4,17.8)):
        for (x,y),(xx,yy) in zip(corners,corners[1:]+corners[:1]):
            a,b=pt(x*half(h),y*half(h),h),pt(xx*half(up),yy*half(up),up)
            rod(a,b,.11)
            rod(pt(xx*half(h),yy*half(h),h),pt(x*half(up),y*half(up),up),.11)
            rod(pt(x*half(up),y*half(up),up),b,.14)
    # Timber lookout platform, rails and four stair flights.
    for x in range(17):
        a=-2.7+x*.32
        g.face([pt(a,-2.7,18.0),pt(a+.29,-2.7,18.0),
                pt(a+.29,2.7,18.0),pt(a,2.7,18.0)],'KWQ_Timber',(.28,.18,.10))
    for (x,y),(xx,yy) in zip(corners,corners[1:]+corners[:1]):
        rod(pt(x*2.6,y*2.6,19.1),pt(xx*2.6,yy*2.6,19.1),.077)
        for k in range(9):
            t=k/9
            X,Y=(x+t*(xx-x))*2.6,(y+t*(yy-y))*2.6
            rod(pt(X,Y,18),pt(X,Y,19.12),.043)
    for j in range(4):
        for k in range(16):
            x=(-1 if j%2 else 1)*(-1.85+k*.24)
            y=-.75 if j%2 else .75
            h=4.4+(j*16+k)*.2125
            g.face([pt(x-.12,y-.60,h),pt(x+.12,y-.60,h),pt(x+.12,y+.60,h),pt(x-.12,y+.60,h)],'KWQ_Timber',(.28,.17,.09))


def cistern(g,b):
    ring=ccw(b['outer'])
    z=b['ground_m']
    cx,cy=center(ring)
    for a,r in _edges(ring):
        f=_Facade(g,a,r)
        _quad(f,0,f.length,0,z,z+3.52,'KWQ_Plaster',(.51,.48,.37))
        for h in (.35,2.75,3.5):
            f.box(f.length/2,0,z+h,f.length+.04,.16,.13,STONE,(.60,.55,.43))
        g.face([(*a,z+3.56),(*r,z+3.56),(cx,cy,z+4.04)],METAL,(.31,.295,.25))
    g.box((cx-.75,cy,z+4.07),(1.3,.84,.18),'KWQ_Hardware',(.16,.16,.15))
    return {}


def store(g,b,kind):
    # Heights are inferred from the historic type and aerial ridge appearance.
    profiles={
        'NavalStorehouse':(7.75,.38,BRICK,(.45,.23,.15),(.205,.245,.238)),
        'Aquarium':(4.95,.27,'KWQ_Plaster',(.67,.63,.46),(.41,.44,.419)),
        'ArtGallery':(4.25,.49,WOOD,(.69,.71,.56),(.30,.32,.30)),
        'ConchFritters':(3.10,.39,WOOD,(.75,.64,.43),(.23,.30,.24)),
        'ShipwreckMuseum':(5.60,.46,'KWQ_Timber',(.30,.19,.095),(.23,.22,.16)),
    }
    height,slope,wall,paint,roof=profiles[kind]
    z=b['ground_m']
    roof_z=ridge_roof(g,b,z+height,slope,METAL,roof)
    count=0
    ring=ccw(b['outer'])
    if kind=='NavalStorehouse':
        # The aerial shows a row of spaced rooftop projections. Heights and
        # louver details are inferred; their feet intersect the correct pitch.
        q,r=max(_edges(ring),key=lambda edge:math.dist(*edge))
        roof_frame=_Facade(g,q,r)
        for fraction in (.14,.32,.51,.70,.87):
            t=roof_frame.length*fraction
            d=-10.5
            top=roof_z(roof_frame.point(t,d,0)[:2])+.49
            roof_frame.box(t,d,top-.58,1.23,1.02,.70,'KWQ_Hardware',(.17,.18,.16))
            roof_frame.box(t,d,top-.17,.96,.76,.42,'KWQ_Hardware',(.115,.14,.14))
            for louver in range(3):
                roof_frame.box(t,d,top-.27+louver*.11,1.06,.84,.037,METAL,(.27,.29,.29))
            roof_frame.box(t,d,top+.075,1.22,.99,.11,METAL,(.32,.35,.33))
    for q,r in _edges(ring):
        f=_Facade(g,q,r)
        length=f.length
        n=max(1,round(length/(5.4 if kind=='NavalStorehouse' else 3.4)))
        if kind=='Aquarium' and length>9:
            for i in range(n):
                arch(f,i*length/n,(i+1)*length/n,z,4.4,.86,False)
                count+=1
            _quad(f,0,length,0,z+4.4,z+height,wall,paint)
        else:
            _quad(f,0,length,0,z,z+height,wall,paint)
            for i in range(n):
                t=(i+.5)*length/n
                if length/n<2.0: continue
                if kind=='NavalStorehouse':
                    f.box(t,.074,z+1.65,2.1,.15,3.16,WOOD,(.15,.21,.18))
                    window(f,t,z+4.65,1.54,1.79)
                    f.box(t,.15,z+3.37,2.44,.25,.25,STONE,(.55,.47,.38))
                else:
                    window(f,t,z+1.10,min(1.75,length/n-.65),1.44)
                    if kind in ('ArtGallery','ConchFritters') and length/n>2.5:
                        _hood(f,t-.97,t+.97,.64,z+2.95,.37,(.21,.40,.31),striped=True)
                count+=1
        f.box(length/2,0,z+height-.09,length,.33,.19,WOOD,TRIM)
        if length>6:
            f.box(length-.45,.112,z+height*.48,.096,.12,height*.92,'KWQ_Hardware',(.26,.28,.24))
    if kind=='ShipwreckMuseum':
        tower(g,b,z)
    return dict(facade_bays=count)


def make_buildings(scene,Batch,export):
    buildings={b['id']:b for b in scene['buildings'] if b['id'] in FEATURES}
    if set(buildings)!=SELECTED_IDS:
        raise ValueError('Expected eight mapped waterfront footprints')
    report=[]
    for feature,name in FEATURES.items():
        b=buildings[feature]
        g=_Geometry()
        if name=='CustomHouse': stats=custom_house(g,b,Batch)
        elif name=='OpalCourtyard': stats=resort(g,b)
        elif name=='Cistern': stats=cistern(g,b)
        else: stats=store(g,b,name)
        origin=center(b['outer'])
        batch=Batch()
        for points,mat,tint in g.faces:
            batch.face([(n-origin[0],e-origin[1],z) for n,e,z in points],mat,tint)
        meta=dict(osm_feature=feature, building_name=name,cull_distance_m=4300,**stats)
        export('KWQ_'+name,batch,position=(*origin,0),role='block_building',collision=True,metadata=meta)
        report.append(dict(**meta,triangles=g.triangles))
    return report


def tile_for(b, size):
    return tuple(math.floor(v/size) for v in center(clean_ring(b['outer'])))


def tile_name(prefix,tile):
    def label(v): return ('p' if v>=0 else 'm')+f'{abs(v):03d}'
    return prefix+'N'+label(tile[0])+'_E'+label(tile[1])


def face_key(points):
    # The saved Blender mesh stores IEEE floats. Normalizing at that same
    # precision preserves coincident party walls with opposite face winding.
    corners=tuple(struct.pack('<fff',*p) for p in points)
    start=min(range(len(corners)),key=corners.__getitem__)
    return corners[start:]+corners[:start]


def old_detail_faces(scene, additional_ids=(), frontages=()):
    """Original cosmetic faces for just the new footprints, grouped by old tile."""
    selected=SELECTED_IDS.union(additional_ids)
    street_walls={row['feature']:row for row in frontages}
    safety=_Safety(scene)
    by_tile=defaultdict(Counter)
    def remember(b,prefix,size,faces):
        tile=tile_for(b,size)
        ox,oy=(v*size for v in tile)
        keys=by_tile[tile_name(prefix,tile)]
        for points,mat,_ in faces:
            if b['id'] in street_walls:
                from KeyWestStreetFrontages import on_frontage
                if not on_frontage(points,street_walls[b['id']]):
                    continue
            keys[face_key([(x-ox,y-oy,z) for x,y,z in points]),mat]+=1
    for i,b in enumerate(scene['buildings']):
        if b['id'] not in selected and b['id'] not in street_walls: continue
        model=_model(b)
        g,_,_=_details(b,model,safety,i)
        faces=g.faces
        if b['id'] in street_walls:
            # _details begins with complete roof-edge assemblies. Keep their
            # returns and outward faces together even if part is on this wall.
            roof=_Geometry()
            _roof_edges(roof,model,safety,i,Counter())
            if faces[:len(roof.faces)]!=roof.faces:
                raise ValueError('Roof geometry ordering changed for '+b['id'])
            faces=faces[len(roof.faces):]
        remember(b,'KWD_Architecture_',256,faces)
        if FEATURES.get(b['id'])=='CustomHouse' or model['area']<36: continue
        # Original roofscape build can skip the building by region, type or hash;
        # unmatched candidates are left alone in the source mesh.
        key=int.from_bytes(hashlib.sha256(b['id'].encode()).digest()[:6],'big')
        tags=b.get('source_tags',{})
        commercial=b.get('kind') in ('retail','commercial','hotel','apartments','office',
            'warehouse','industrial','airport','hangar') or bool(tags.get('shop')) or tags.get('amenity')=='restaurant'
        g=_Geometry()
        _facades(g,model,key,safety,i,commercial)
        broad=not model['pitched'] and model['area']>280
        pitched=model['pitched'] and model['area']>=68 and b.get('zone')=='old_town'
        if b['id'] not in street_walls and ((pitched and key%3!=1) or (broad and (commercial or key%3==0))):
            _roof_element(g,model,key,broad)
        remember(b,'KWD_Roofscape_',512,g.faces)
    return by_tile


def filtered_shells(scene,Batch,export,additional_ids=()):
    """Rebuild only occupied 256m tiles from their original geographic input."""
    import KeyWestShells as shells
    import json
    old=json.loads((ROOT/'Art/KeyWestDetail/Exports/assets.json').read_text())
    old_slots={s['name']:s['materials'] for s in old['assets'] if s['role']=='city_shell'}
    selected=SELECTED_IDS.union(additional_ids)
    touched={tile_for(b,256) for b in scene['buildings'] if b['id'] in selected}
    keep=[b for b in scene['buildings'] if b['id'] not in selected and tile_for(b,256) in touched]
    emitted=[]
    def swap(name,batch,position,**kwargs):
        original=old_slots[name]
        batch.face_slots=[original.index(batch.slots[i]) for i in batch.face_slots]
        batch.slots=list(original)
        meta={'replaces_mesh':name,'cull_distance_m':0,'original_slots':old_slots[name]}
        export(name.replace('KWD_','KWQ_Filtered_'),batch,position=position,role='block_replacement',
               collision=True,metadata=meta)
        emitted.append(name)
    shells.build({'buildings':keep},Batch,swap)
    if len(emitted)!=len(touched): raise ValueError('Expected surviving city tiles surrounding block')
    return emitted


def filtered_overlays(scene,Batch,export,additional_ids=(),frontages=()):
    """Keep the exact neighboring geometry and per-corner tints from saved art."""
    import bpy
    by_tile=old_detail_faces(scene,additional_ids,frontages)
    counts={}
    for folder,prefix,size in [('KeyWestDetail','KWD_Architecture_',256),('KeyWestHarbour','KWD_Roofscape_',512)]:
        names=[name for name,keys in by_tile.items() if keys and name.startswith(prefix)]
        with bpy.data.libraries.load(str(ROOT/'Art'/folder/(folder+'.blend')),link=False) as (source,loaded):
            loaded.meshes=[name for name in names if name in source.meshes]
        for mesh in loaded.meshes:
            name=mesh.name.split('.')[0]
            keys=by_tile[name].copy()
            suffix=name[len(prefix):]
            tag=lambda part: (-1 if part[1]=='m' else 1)*int(part[2:])
            origin=tuple(tag(part)*size for part in suffix.split('_'))
            # Names receive a numeric suffix when an imported material exists.
            slots=[m.name.split('.')[0] for m in mesh.materials]
            out=Batch()
            out.slots.extend(slots)
            colors=mesh.color_attributes['Color'].data
            removed=0
            for face in mesh.polygons:
                points=[tuple(mesh.vertices[i].co) for i in face.vertices]
                slot=slots[face.material_index]
                key=(face_key(points),slot)
                if keys[key]:
                    keys[key]-=1
                    removed+=1
                else:
                    tint=tuple(colors[face.loop_start].color)[:3]
                    out.face(points,slot,tint)
            if removed:
                if not out.faces: raise ValueError('Empty shared overlay '+name)
                meta=dict(replaces_mesh=name,removed_faces=removed,original_slots=slots,
                          cull_distance_m=1250 if size==256 else 1650)
                export(name.replace('KWD_','KWQ_Filtered_'),out,position=(*origin,0),
                       role='block_replacement',collision=False,metadata=meta)
                counts[name]=removed
            bpy.data.meshes.remove(mesh)
    if not counts: raise ValueError('Existing block detail did not match its saved source')
    return counts


def build(scene,Batch,export):
    buildings=make_buildings(scene,Batch,export)
    shells=filtered_shells(scene,Batch,export)
    overlays=filtered_overlays(scene,Batch,export)
    return dict(buildings=buildings,filtered_city_tiles=shells,removed_cosmetic_faces=overlays,
                superseded_landmark='KWD_CustomHouseMuseum',reference_urls=REFERENCES)
