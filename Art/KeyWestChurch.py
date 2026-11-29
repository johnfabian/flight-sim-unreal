"""1919 St Paul's, 401 Duval. Original model registered to the OSM perimeter.

The parish's modern and historic front elevations show two unequal towers, a
pointed central window and a screened entrance. The local January 2023 NAIP
tile shows the continuous silver roof and transverse gables. Heights, bay
spacing and the nonfigurative glass designs are interpretations.
"""
import math

from GenerateKeyWest import split_polygon
from KeyWestArchitecture import _Facade, _Geometry, _area, _edges
from KeyWestRoofscape import _quad
from KeyWestWaterfrontBlock import ccw, center, GLASS, WOOD

FEATURE='way/461412552/0'
SELECTED_IDS=frozenset((FEATURE,))
PLASTER='KWQ_Plaster'
STONE='KWQ_Limestone'
ROOF='KWO_StandingSeam'
WALL=(.72,.705,.655)
TRIM=(.82,.80,.745)
SHADOW=(.51,.51,.48)
LOUVER=(.105,.057,.042)
SOURCES=[
    'https://stpaulskeywest.org/about-us/our-history/',
    'https://stpaulskeywest.org/our-blog/st-pauls-named-a-2023-partner-project-of-the-national-fund-for-sacred-places/',
    'https://www.fundforsacredplaces.org/participants/st-pauls-episcopal-church-of-key-west/',
    'https://www.openstreetmap.org/way/461412552',
]


def _frame(ring):
    # The long front edge faces west onto Duval. Use an along-street axis
    # pointing north and an inward perpendicular pointing toward the altar.
    candidates=[(a,b) for a,b in _edges(ccw(ring)) if b[0]-a[0]>10 and b[1]<a[1]]
    a,b=min(candidates,key=lambda edge:sum(p[1] for p in edge))
    width=math.dist(a,b)
    u=((b[0]-a[0])/width,(b[1]-a[1])/width)
    v=(-u[1],u[0])
    def project(p):
        return tuple(sum((p[i]-a[i])*axis[i] for i in (0,1)) for axis in (u,v))
    return a,u,v,project


def _clip(poly,plane):
    p=split_polygon(poly,plane,True)
    return [a for i,a in enumerate(p) if math.dist(a,p[i-1])>.0001]


def _roof_height(x,y):
    return 8.45+max(0,5.66-.60*abs(x-7.54),4.60-.60*abs(y-23.70))


def _silver_roof(g,triangles):
    # Cut at ridges and valleys before exporting. This preserves the actual
    # concave cross-plan on all four sides, including the service projections.
    for tri in triangles:
        for sx in (-1,1):
            for sy in (-1,1):
                q=_clip(tri,lambda p:p[1]-2.77)
                q=_clip(q,lambda p:sx*(p[0]-7.54))
                q=_clip(q,lambda p:sy*(p[1]-23.70))
                if len(q)<3:continue
                planes=(lambda p:0., lambda p:5.66-.60*sx*(p[0]-7.54),
                        lambda p:4.60-.60*sy*(p[1]-23.70))
                for i,func in enumerate(planes):
                    face=q
                    for other in planes:
                        if other is not func:face=_clip(face,lambda p:func(p)-other(p))
                    if len(face)>2 and abs(_area(face))>.0001:
                        shade=.43 if i==1 else .47
                        g.face([(*p,8.45+func(p)) for p in ccw(face)],ROOF,(shade,shade+.012,shade+.008))


def _arch(f,t,bottom,width,height,kind):
    # Angular lancet heads, the distinctive shape in the modern parish photo.
    # The proud, beveled surround casts a shadow around the glazed inset.
    half=width/2
    def contour(w,z,h):
        return [(t-w,z),(t+w,z),(t+w,z+h*.70),(t+w*.72,z+h*.82),
                (t,z+h),(t-w*.72,z+h*.82),(t-w,z+h*.70)]
    inner=contour(half,bottom,height)
    outer=contour(half+.11,bottom-.10,height+.26)
    for i in range(len(inner)):
        j=(i+1)%len(inner)
        f.face([(outer[i][0],.17,outer[i][1]),(outer[j][0],.17,outer[j][1]),
                (inner[j][0],.067,inner[j][1]),(inner[i][0],.067,inner[i][1])],PLASTER,TRIM)
    base_color=LOUVER if kind=='louver' else (.046,.077,.083)
    f.face([(x,.053,z) for x,z in inner],WOOD if kind=='louver' else GLASS,base_color)
    if kind=='louver':
        rows=max(3,round(height/.23))
        for i in range(rows):
            h=(i+.45)/rows
            w=half*min(.94,(1-h)/.3*.88)
            _quad(f,t-w,t+w,.094,bottom+height*h,bottom+height*h+.037,WOOD,(.18,.103,.074))
    else:
        for j in range(3):
            x=t+(j-1)*half*.59
            for i in range(4):
                z=bottom+height*(.125+i*.174+(j%2)*.022)
                tone=((.145,.215,.24),(.265,.178,.112),(.192,.106,.124),
                      (.29,.28,.18),(.107,.198,.184))[(i+2*j)%5]
                w=half*.255
                h=height*.075
                f.face([(x-w,.065,z),(x,.065,z-h),(x+w,.065,z),(x,.065,z+h)],GLASS,tone)
        for x in (t-half*.32,t+half*.32):
            f.box(x,.099,bottom+height*.414,.039,.06,height*.82,WOOD,LOUVER)
        for frac in (.34,.70):
            f.box(t,.10,bottom+frac*height,width*.99,.06,.055,WOOD,LOUVER)


def _tower(g,x,y,top,tall):
    w,d=4.32,4.80
    walls=[(x-w/2,y-d/2),(x+w/2,y-d/2),(x+w/2,y+d/2),(x-w/2,y+d/2)]
    g.box((x,y,top/2),(w,d,top),PLASTER,WALL)
    g.box((x,y,top-.23),(w+.26,d+.26,.28),PLASTER,SHADOW)
    # Recessed dark shutters with narrow white uprights and cast-cement caps.
    for i,(a,b) in enumerate(_edges(walls)):
        f=_Facade(g,a,b)
        active=(i!=2)
        if active:
            for j in range(3):
                t=f.length*(j+.5)/3
                _arch(f,t,top-5.62,1.00,2.88,'louver')
                if i==0:_quad(f,t-.50,t+.50,.040,4.40,7.13,WOOD,LOUVER)
            for j in range(2):
                t=f.length*(j+.5)/2
                _arch(f,t,top-2.25,1.13,1.41,'louver')
        f.box(f.length/2,.006,top+.13,f.length,.17,.61,PLASTER,TRIM)
        f.box(f.length/2,.003,top+.49,f.length+.12,.25,.13,PLASTER,TRIM)
        for j in range(max(3,round(f.length/.50))):
            t=(j+.5)*f.length/max(3,round(f.length/.50))
            _quad(f,t-.115,t+.115,.096,top+.045,top+.31,WOOD,(.25,.245,.21))
    for a,b in walls:
        g.box((a,b,top/2+.29),(.27,.31,top+.58),PLASTER,TRIM)
        g.box((a,b,top+.64),(.46,.45,.18),PLASTER,TRIM)
    if tall:
        for a,b in _edges(walls):
            g.face([(*a,top+.30),(*b,top+.30),(x,y,top+2.58)],ROOF,(.50,.51,.49))
        _cross(g,x,y,top+2.57,1.04)


def _cross(g,x,y,z,h):
    g.box((x,y,z+h*.50),(.16,.14,h),PLASTER,TRIM)
    g.box((x,y,z+h*.68),(h*.57,.15,.14),PLASTER,TRIM)


def _entry(g):
    # The porch is the forward projection in OSM. Leave the floor-to-head
    # volume open behind the piers, and place the heavy doors on the back wall.
    face=_Facade(g,(-.01,2.77),(15.60,2.77))
    _quad(face,0,face.length,0,0,8.45,PLASTER,WALL)
    for a,b in ((0,7.55),(7.55,face.length)):
        face.face([(a,0,8.45),(b,0,8.45),(b,0,_roof_height(b-.01,2.77)),
                   (a,0,_roof_height(a-.01,2.77))],PLASTER,WALL)
    front=_Facade(g,(0,.16),(15.60,.16))
    g.box((7.80,1.45,3.75),(15.60,2.57,.36),PLASTER,TRIM)
    for t in (.22,3.56,6.38,9.23,12.06,15.36):
        front.box(t,-.15,1.87,.39,.42,3.71,PLASTER,WALL)
        front.box(t,-.15,.40,.54,.55,.80,PLASTER,TRIM)
        front.box(t,-.15,3.22,.59,.60,.26,PLASTER,TRIM)
    for l,r in zip((.22,3.56,6.38,9.23,12.06),(3.56,6.38,9.23,12.06,15.36)):
        mid=(l+r)/2
        for a,b,za,zb in ((l,mid,3.04,3.54),(mid,r,3.54,3.04)):
            front.face([(a,0,za),(b,0,zb),(b,0,3.61),(a,0,3.61)],PLASTER,TRIM)
        _arch(face,mid,.48,1.47,2.48,'louver')
    for i in range(3):
        g.box((7.8,.26+i*.23,.085+i*.12),(15.50,.41,.15),STONE,(.42,.29,.21))
    g.box((7.8,1.77,.35),(15.52,2.00,.18),STONE,(.50,.37,.27))
    _arch(face,7.74,4.09,5.36,6.84,'glass')
    for t in (4.30,11.18):_arch(face,t,4.15,.87,3.10,'glass')
    # Gabled front parapet and pilasters. The three-dimensional cap and
    # inset triangular spandrel are legible above the porch in a flypast.
    for x0,x1,z0,z1 in ((3.85,7.74,11.25,14.57),(7.74,11.63,14.57,11.25)):
        face.face([(x0,.11,z0-.20),(x1,.11,z1-.20),(x1,.11,z1),(x0,.11,z0)],PLASTER,TRIM)
        face.face([(x0,.11,z0),(x1,.11,z1),(x1,-.24,z1),(x0,-.24,z0)],PLASTER,TRIM)
    face.face([(3.85,.045,10.75),(11.63,.045,10.75),(7.74,.045,14.36)],PLASTER,WALL)
    for t in (3.88,11.61):
        face.box(t,.10,8.63,.31,.41,9.31,PLASTER,TRIM)
        face.box(t,.10,13.40,.46,.55,.21,PLASTER,TRIM)
    _cross(g,7.74,2.55,14.48,1.06)


def build(scene,Batch,export):
    b,=(b for b in scene['buildings'] if b['id']==FEATURE)
    origin,u,v,project=_frame(b['outer'])
    ring=ccw([project(p) for p in b['outer']])
    g=_Geometry()
    _silver_roof(g,[[project(p) for p in tri] for tri in b['roof_triangles_ne']])
    # The street facade is authored independently. Build the rear and side
    # walls up to the roof at every change in pitch, including the transepts.
    for a,c in _edges(ring):
        if max(a[1],c[1])<2.79:continue
        f=_Facade(g,a,c)
        count=math.ceil(f.length/.58)
        for i in range(count):
            l,r=f.length*i/count,f.length*(i+1)/count
            x,y=f.point(l,0,0)[:2]
            X,Y=f.point(r,0,0)[:2]
            zl,zr=_roof_height(x,y),_roof_height(X,Y)
            f.face([(l,0,0),(r,0,0),(r,0,zr),(l,0,zl)],PLASTER,WALL)
            f.face([(l,.08,zl-.16),(r,.08,zr-.16),(r,.08,zr),(l,.08,zl)],PLASTER,TRIM)
        if f.length>7.35:
            bays=max(1,round(f.length/4.0))
            for j in range(bays):
                t=f.length*(j+.5)/bays
                if f.point(t,0,0)[1]<8.8:continue
                _arch(f,t,2.25,1.62,4.52,'glass')
            for j in range(1,bays):
                t=f.length*j/bays
                f.box(t,.13,3.16,.39,.35,6.32,PLASTER,TRIM)
                f.box(t,.17,1.18,.55,.44,2.36,PLASTER,WALL)
    _tower(g,.20,5.52,14.52,False)
    _tower(g,15.00,5.52,15.67,True)
    _entry(g)
    pivot=center(ccw(b['outer']))
    batch=Batch()
    for face,mat,color in g.faces:
        batch.face([(origin[0]-pivot[0]+x*u[0]+y*v[0],origin[1]-pivot[1]+x*u[1]+y*v[1],
                     b['ground_m']+z) for x,y,z in face],mat,color)
    metadata=dict(osm_feature=FEATURE,place_name="St. Paul's Episcopal Church",street='401 Duval Street',
                  reference_urls=SOURCES,cull_distance_m=2800,triangles=g.triangles,
                  reconstruction='OSM perimeter and January 2023 NAIP silver cross-gable roof. Modern parish facade and conservation photos guide the unequal towers, Duval porch, corner piers and lancets. Heights, bays and abstract stained glass are interpreted.')
    export('KWO_StPaulsChurch',batch,position=(*pivot,0),role='historic_house',collision=True,metadata=metadata)
    return [dict(name='KWO_StPaulsChurch',**metadata)]
