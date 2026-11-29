"""Two mapped commercial blocks in Key West, plus the photographed Kino roof.

The January 2023 NAIP mosaic establishes the roof compounds, exposed metal,
turquoise roof and red porch canopy. Cached OSM names locate the shop types.
Unsurveyed openings, heights, goods, colors and unbranded signs are original
interpretations. Galleries and doorways occupy real recesses inside each lot.
"""
import math

from GenerateKeyWest import split_polygon, triangulate_simple
from KeyWestArchitecture import _Facade, _Geometry, _area, _edges, _inside
from KeyWestRoofscape import _quad
from KeyWestWaterfrontBlock import ccw, center, window, WOOD, STONE, GLASS

ROOF='KWO_StandingSeam'
PLAIN='KWQ_Plaster'
IRON='KWQ_Hardware'
CANVAS='KWQ_Canvas'
TRIM=(.59,.55,.46)
MATERIALS={
    ROOF:dict(color=[1,1,1],vertex_color=True,roughness=.69,metallic=.12),
    'KWO_KinoRoof':dict(color=[1,1,1],vertex_color=True,roughness=.76,metallic=.08),
    'KWO_DisplayGlass':dict(color=[.14,.23,.25],roughness=.21),
    'KWO_RecessGlass':dict(color=[.062,.115,.126],roughness=.34),
}
# Name, surveyed frontage edge(s), eave height, roof type, roof finish,
# wall paint, fabric/trim color, storefront wording. Indices follow CCW OSM.
PROFILES={
  878225346:('GreenePastry',(1,),4.25,'hip',(.33,.36,.36),(.51,.34,.18),(.03,.12,.085),'THE BAKLAVA'),
  878225347:('GreeneTrading',(2,),4.85,'gable',(.29,.32,.32),(.18,.26,.21),(.065,.038,.018),'TRADING'),
  878225348:('GreeneCornerStore',(3,4),4.20,'hip',(.28,.34,.32),(.47,.40,.30),(.23,.12,.07),'MARKET'),
  878225349:('FitzpatrickWorkshop',(3,7),4.55,'double',(.32,.34,.32),(.37,.41,.43),(.24,.30,.28),'STUDIO'),
  494966309:('FitzpatrickCourtyard',(13,9),5.65,'courtyard',(.025,.40,.45),(.53,.44,.31),(.10,.24,.22),'CAFE'),
  495777822:('FrontWhiteheadShops',(1,3),7.,'double',(.28,.32,.33),(.51,.49,.42),(.21,.29,.32),'GALLERY'),
  495332220:('DuvalCashKiosk',(3,),2.75,'shed',(.25,.29,.27),(.44,.40,.31),(.15,.22,.18),'ATM'),
  495332221:('DuvalGallery',(4,),5.80,'parapet',(.42,.42,.38),(.49,.48,.41),(.19,.32,.34),'GALLERY'),
  495332222:('DuvalNarrowBar',(2,),4.55,'gable',(.31,.33,.30),(.27,.39,.36),(.18,.25,.18),'BAR'),
  495332223:('DuvalGoods',(2,),4.65,'gable',(.36,.37,.33),(.53,.44,.33),(.34,.15,.11),'GOODS'),
  495332224:('GreeneTortillaBar',(3,),4.75,'bar',(.31,.33,.29),(.55,.41,.25),(.53,.075,.041),'CAFE'),
  495332225:('DuvalApparel',(0,),4.15,'shed',(.34,.37,.35),(.37,.45,.43),(.17,.29,.29),'GOODS'),
  495332226:('DuvalGreeneArcade',(1,),5.15,'double',(.35,.37,.34),(.55,.49,.38),(.25,.19,.13),'MARKET'),
  878225344:('FrontDuvalExchange',(0,6),6.15,'exchange',(.26,.28,.27),(.51,.43,.34),(.36,.22,.14),'ARCADE'),
}
FEATURES={f'way/{k}/0':v[0] for k,v in PROFILES.items()}
SELECTED_IDS=frozenset(FEATURES)
PILOT_IDS=frozenset(('way/878225346/0','way/878225347/0'))
REFERENCES={
   'imagery':'Art/KeyWestDetail/Ground/Data/imagery.json',
   'shop_poi':'Art/KeyWest/Data/raw/osm_*.json',
   'pastry':'https://visitfloridakeys.com/business-directory/the-baklava',
   'historic_fabric':'https://cityofkeywest-fl.gov/DocumentCenter/View/1551/HARC-Guidelines-PDF',
}

# The survey and owners establish the identities. Signs use original type,
# and the surfaces and furnishings are modeled by hand. No photos are shipped.
PLACES={
    878225346:('The Baklava','411 Greene Street',
               'https://visitfloridakeys.com/business-directory/the-baklava',
               'Tourism directory and cached shop point. Shop windows, bakery cases and canopy are interpreted.'),
    495332222:('Smallest Bar','124 Duval Street','https://smallestbar.com/',
               'Operator describes a 72-square-foot bar. Their photo shows the dark counter, open entrance, overhead sign and painted sidewalls. The opening is positioned by the mapped bar point.'),
    495332224:('Amigos Tortilla Bar','425 Greene Street','https://amigostortillabar.com/',
               'Address and street-facing counter seating follow the operator. NAIP shows the red canopy; roof hardware, bay spacing and furnishings are interpreted.'),
    0:('Kino Sandals','107 Fitzpatrick Street','https://kinosandals.com/pages/about-us',
       'The operator identifies its sandal workshop at Kino Plaza. The roof and courtyard are traced in NAIP. Covered work bays, tools and finishes are interpretations.'),
}

def _clean(poly):
    return [p for i,p in enumerate(poly) if math.dist(p,poly[i-1])>.0001]


def _roof(g,b,eave,family,roof_color,edge_index):
    ring=ccw(b['outer'])
    edges=list(_edges(ring))
    # Duval's narrow storefront gables face the shop entrance. Elsewhere
    # align standing seams and roof ridges to the photographed long wing.
    if family=='exchange':
        q,r=edges[0]
    elif family=='courtyard':
        q,r=edges[13]
    elif family=='bar':
        q,r=edges[edge_index]
    else:
        q,r=max(edges,key=lambda p:math.dist(*p))
    length=math.dist(q,r)
    u=((r[0]-q[0])/length,(r[1]-q[1])/length)
    v=(-u[1],u[0])
    def along(p): return (p[0]-q[0])*u[0]+(p[1]-q[1])*u[1]
    def side(p): return (p[0]-q[0])*v[0]+(p[1]-q[1])*v[1]
    xmin,xmax=min(map(along,ring)),max(map(along,ring))
    ymin,ymax=min(map(side,ring)),max(map(side,ring))
    if family=='double': bounds=[ymin,ymin+.43*(ymax-ymin),ymax]
    elif family=='courtyard': bounds=[ymin,ymin+6.7,ymax]
    elif family=='exchange': bounds=[ymin,ymin+9.6,ymax]
    elif family=='kino': bounds=[ymin,ymin+12.5,ymin+23.5,ymax]
    else: bounds=[ymin,ymax]
    bands=[]
    for j,(low,high) in enumerate(zip(bounds,bounds[1:])):
        pitch={'gable':.38,'hip':.42,'double':.32,'courtyard':.27,'exchange':.29,
               'shed':.15,'bar':.34,'parapet':.02,'kino':.21}[family]
        if family=='kino' and j: pitch=.13
        planes=[lambda p,i=low,s=pitch:(side(p)-i)*s]
        if family not in ('shed','parapet'):
            planes.append(lambda p,i=high,s=pitch:(i-side(p))*s)
        if family in ('hip','double','exchange','courtyard'):
            planes.extend([lambda p:(along(p)-xmin)*.42,lambda p:(xmax-along(p))*.42])
        color=roof_color
        if family=='courtyard' and j:color=(.43,.44,.39)
        elif j:color=tuple(z*.84 for z in roof_color)
        bands.append((low,high,planes))
        for tri in b['roof_triangles_ne']:
            poly=split_polygon(tri,lambda p:side(p)-low,True)
            poly=split_polygon(poly,lambda p:side(p)-high,False)
            for i,face_plane in enumerate(planes):
                face=poly
                for k,other in enumerate(planes):
                    if k!=i:
                        face=split_polygon(face,lambda p,o=other:o(p)-face_plane(p),True)
                face=_clean(face)
                if len(face)>2 and abs(_area(face))>.00006:
                    g.face([(*p,eave+face_plane(p)) for p in ccw(face)],'KWO_KinoRoof' if family=='kino' else ROOF,color)
    def rise(p):
        for low,high,planes in bands:
            if low-.001<=side(p)<=high+.001: return max(0,min(h(p) for h in planes))
        return 0.
    # Split the gable closure at each actual roof crease, including concave jogs.
    for a,c in edges:
        fractions={0.,1.}
        def cut(left,right):
            if left*right<0:fractions.add(left/(left-right))
        for low,high,planes in bands:
            cut(side(a)-low,side(c)-low)
            for i,p in enumerate(planes):
                for o in planes[:i]:cut(o(a)-p(a),o(c)-p(c))
        chain=[tuple(a[i]+t*(c[i]-a[i]) for i in (0,1)) for t in sorted(fractions)]
        for l,rp in zip(chain,chain[1:]):
            if math.dist(l,rp)<.018:continue
            out=[(*l,eave),(*rp,eave)]
            if rise(rp)>.009:out.append((*rp,eave+rise(rp)))
            if rise(l)>.009:out.append((*l,eave+rise(l)))
            if len(out)>2:g.face(out,WOOD,TRIM)
    return lambda p:eave+rise(p)


# Original small-cap sign lettering, in the signboard's local plane.
LETTERS={
 'A':[[(0,0),(.5,1),(1,0)],[(.21,.42),(.79,.42)]],
 'B':[[(0,0),(0,1),(.67,1),(.91,.85),(.88,.63),(.65,.52),(0,.52)],[(.65,.52),(.95,.42),(.96,.16),(.68,0),(0,0)]],
 'C':[[(1,.85),(.74,1),(.28,.97),(.04,.72),(.03,.28),(.24,.05),(.72,0),(.97,.16)]],
 'D':[[(0,0),(0,1),(.60,1),(.95,.75),(.95,.23),(.63,0),(0,0)]],
 'E':[[(1,1),(0,1),(0,0),(1,0)],[(0,.52),(.80,.52)]],
 'F':[[(1,1),(0,1),(0,0)],[(0,.53),(.78,.53)]],
 'G':[[(1,.83),(.72,1),(.29,.97),(.05,.74),(.04,.28),(.25,.04),(.72,0),(.97,.19),(.97,.48),(.55,.48)]],
 'H':[[(0,0),(0,1)],[(1,0),(1,1)],[(0,.50),(1,.50)]],
 'I':[[(.12,1),(.88,1)],[(.5,1),(.5,0)],[(.12,0),(.88,0)]],
 'K':[[(0,0),(0,1)],[(.95,1),(0,.44)],[(.35,.61),(1,0)]],
 'L':[[(0,1),(0,0),(1,0)]], 'M':[[(0,0),(0,1),(.5,.4),(1,1),(1,0)]],
 'N':[[(0,0),(0,1),(1,0),(1,1)]], 'O':[[ (.26,0),(.01,.22),(.03,.77),(.28,1),(.75,1),(.98,.75),(.98,.24),(.72,0),(.26,0)]],
 'P':[[(0,0),(0,1),(.68,1),(.95,.83),(.95,.61),(.69,.48),(0,.48)]],
 'R':[[(0,0),(0,1),(.65,1),(.94,.82),(.92,.59),(.66,.48),(0,.48)],[(.49,.48),(1,0)]],
 'S':[[(.95,.86),(.72,1),(.26,.98),(.05,.80),(.1,.62),(.86,.38),(.95,.19),(.75,.02),(.27,0),(.04,.13)]],
 'T':[[(0,1),(1,1)],[(.5,1),(.5,0)]], 'U':[[(.02,1),(.02,.24),(.24,.04),(.70,0),(.96,.23),(.96,1)]],
 'V':[[(0,1),(.5,0),(1,1)]], ' ':[],
 'Y':[[(0,1),(.50,.54),(1,1)],[(.5,.54),(.5,0)]],
}


def _sign(f,x,z,d,word,width,paint,max_height=.34):
    h=min(max_height,width/(len(word)*.96))
    board_w=h*(len(word)*.90+.45)
    f.box(x,d-.025,z,board_w,.14,h+.28,WOOD,paint)
    for i,ch in enumerate(word):
        start=x-(len(word)*.90-.20)*h/2+i*.90*h
        for stroke in LETTERS[ch]:
            for a,b in zip(stroke,stroke[1:]):
                ax,az=start+a[0]*h*.68,z+(a[1]-.5)*h
                bx,bz=start+b[0]*h*.68,z+(b[1]-.5)*h
                length=math.hypot(bx-ax,bz-az)
                nx,nz=(az-bz)/length*h*.050,(bx-ax)/length*h*.050
                stroke_face=[(ax+nx,az+nz),(ax-nx,az-nz),(bx-nx,bz-nz),(bx+nx,bz+nz)]
                # The geographic-to-Unreal handedness puts increasing facade
                # coordinates to the viewer's left. Keep text readable from outside.
                f.face([(2*x-hx,d+.052,hz) for hx,hz in reversed(stroke_face)],WOOD,(.83,.73,.48))


def _pastry_case(f,x,width,d,z):
    """A low bakery counter with metal trays, layered filo and a brass case frame."""
    f.box(x,d-.71,z+.23,width*.87,.49,.43,WOOD,(.34,.25,.16))
    for j in range(4):
        t=x+width*((j+.5)/4-.5)*.76
        half=width*.091
        f.box(t,d-.71,z+.463,half*2,.34,.030,IRON,(.48,.47,.39))
        for edge in (-.16,.16):
            f.box(t,d-.71+edge,z+.485,half*2,.018,.032,IRON,(.53,.48,.39))
        for col in range(3):
            for row in range(2):
                cx=t+(col-1)*half*.58
                cy=d-.71+(row-.5)*.135
                sign=1 if (row+col)%2 else -1
                points=[(cx-.051,cy-.046*sign),(cx+.056,cy-.042*sign),(cx+.032,cy+.052*sign)]
                if sign<0: points.reverse()
                bottom=z+.478
                for thick,tint in ((.019,(.43,.23,.083)),(.017,(.235,.165,.061)),
                                   (.024,(.66,.355,.103))):
                    top=bottom+thick
                    for i,(ax,ay) in enumerate(points):
                        bx,by=points[(i+1)%3]
                        f.face([(ax,ay,top),(bx,by,top),(bx,by,bottom),(ax,ay,bottom)],PLAIN,tint)
                    bottom=top
                f.face([(ax,ay,top) for ax,ay in reversed(points)],PLAIN,(.64,.37,.137))
                f.box(cx+.013,cy,top+.004,.021,.015,.008,PLAIN,(.26,.27,.105))
    for side in (-1,1):
        t=x+side*width*.438
        for y in (d-.95,d-.46):
            f.box(t,y,z+.715,.023,.023,.55,IRON,(.43,.32,.15))
        f.box(t,d-.705,z+.994,.028,.52,.028,IRON,(.43,.32,.15))
    for y in (d-.95,d-.46):
        f.box(x,y,z+.994,width*.89,.028,.028,IRON,(.43,.32,.15))
    # Slender glazing catches the sky even inside the shaded gallery.
    _quad(f,x-width*.435,x+width*.435,d-.46,z+.52,z+.978,'KWO_RecessGlass')


def _room(f,x,width,d,z,h,pastry):
    """Handmade 2.1 m-deep display, open behind a transparent display pane."""
    far=d-2.10
    a,b=x-width/2,x+width/2
    f.box(x,far,z+h/2,width,.09,h,PLAIN,(.29,.205,.12) if pastry else (.19,.135,.080))
    for t in (a,b):f.box(t,(d+far)/2,z+h/2,.08,d-far,h,WOOD,(.21,.16,.105))
    f.box(x,(d+far)/2,z+.07,width,d-far,.13,WOOD,(.22,.132,.072))
    f.box(x,(d+far)/2,z+h-.07,width,d-far,.13,WOOD,(.36,.30,.23))
    for k in range(3):
        shelf=z+.35+k*.46
        f.box(x,far+.36,shelf,width*.92,.60,.085,WOOD,(.28,.17,.085))
        for j in range(6):
            t=x+width*((j+.5)/6-.5)*.87
            # Shop A's ceramic jars and trays, shop B's stacked, paper-banded boxes.
            y=far+.35+(j%2)*.10
            if pastry:
                rings=[]
                for dz,rad in ((.052,.08),(.077,.115),(.24+(j%3)*.037,.12),(.31+(j%3)*.037,.078)):
                    rings.append([(t+rad*math.cos(v*math.tau/10),y+rad*math.sin(v*math.tau/10),shelf+dz) for v in range(10)])
                jar=[(.47,.29,.12),(.56,.49,.34),(.13,.29,.28)][(k+j)%3]
                for lo,hi in zip(rings,rings[1:]):
                    for n in range(10):f.face([lo[n],hi[n],hi[(n+1)%10],lo[(n+1)%10]],PLAIN,jar)
                f.face(rings[-1][::-1],PLAIN,jar)
            else:
                color=[(.34,.13,.049),(.40,.29,.18),(.23,.095,.043)][(k+j)%3]
                for stack in range(1+(j+k)%3):
                    sz=shelf+.088+stack*.091
                    f.box(t,y,sz,width*.117,.24,.081,WOOD,color)
                    f.box(t,y+.01,sz+.025,width*.045,.25,.022,WOOD,(.58,.45,.26))
    if pastry:
        _pastry_case(f,x,width,d,z)
    _quad(f,a,b,d+.018,z+.08,z+h-.08,'KWO_DisplayGlass',(.10,.15,.16))


def _shadowbox(f,l,r,d,bottom,head,pastry,index):
    """Shallow glazed bays with a frame, side returns and individually dressed backs."""
    w=r-l
    mid=(l+r)/2
    far=d-(.96 if index%2 else .82)
    h=head-bottom
    wood=(.115,.066,.031)
    f.box(mid,far-.04,bottom+h/2,w,.085,h,WOOD,(.098,.085,.062) if pastry else (.065,.079,.070))
    for edge in (l,r):
        f.box(edge,(d+far)/2,bottom+h/2,.073,d-far,h,WOOD,wood)
    for z in (bottom,head):
        f.box(mid,(d+far)/2,z,w,d-far,.065,WOOD,wood)
    _quad(f,l,r,d+.01,bottom+.02,head-.02,'KWO_RecessGlass')
    if pastry and index%2==0:
        # A modest chalkboard above the counter, with a cream rule and short
        # chalk strokes rather than tiny illegible price text in every bay.
        board=far+.15
        x=mid+w*.12
        z=bottom+h*.59
        f.box(x,board-.07,z,.96,.12,1.22,WOOD,(.255,.145,.066))
        _quad(f,x-.42,x+.42,board,z-.53,z+.53,PLAIN,(.026,.048,.035))
        _sign(f,x,z+.35,board+.01,'MENU',.85,(.050,.088,.065))
        for i in range(3):
            yy=z+.06-i*.15
            f.box(x-.077,board+.020,yy,.43-.05*(i%2),.022,.024,PLAIN,(.55,.50,.37))
            f.box(x+.258,board+.020,yy,.10,.022,.024,PLAIN,(.55,.50,.37))
        f.box(mid,d-.43,bottom+.31,w*.88,.40,.12,WOOD,(.30,.175,.080))
    elif pastry:
        # One half curtain, with a scalloped hanging edge and actual pleats.
        width=w*.48
        for k in range(12):
            ax=l+width*k/12; bx=l+width*(k+1)/12
            az=bottom+h*(.40+.055*math.cos(k*math.pi/3))
            bz=bottom+h*(.40+.055*math.cos((k+1)*math.pi/3))
            da=d-.20+.052*(k%2); db=d-.20+.052*((k+1)%2)
            tint=(.43,.32,.20) if k%2 else (.56,.44,.30)
            f.face([(ax,da,az),(bx,db,bz),(bx,db,head-.15),(ax,da,head-.15)],CANVAS,tint)
        f.box(mid,far+.44,bottom+.42,w*.80,.48,.095,WOOD,(.27,.17,.082))
        for k,col in enumerate(((.36,.19,.085),(.16,.30,.27),(.54,.41,.25))):
            x=mid+w*(k-1)*.22
            f.box(x,far+.47,bottom+.54,.17,.145,.16,PLAIN,col)
            f.box(x,far+.47,bottom+.636,.20,.165,.042,PLAIN,col)
    else:
        # Keep the trading windows visually distinct: a framed original
        # two-sail print in one and a few open presentation boxes in the next.
        if index%2:
            z=bottom+h*.62; x=mid-w*.11; plane=far+.115
            f.box(x,far+.045,z,1.06,.11,.97,WOOD,(.28,.165,.067))
            _quad(f,x-.47,x+.47,plane,z-.41,z+.41,PLAIN,(.25,.33,.31))
            f.face([(x-.37,plane+.012,z-.12),(x+.36,plane+.012,z-.12),
                    (x+.22,plane+.012,z-.23),(x-.21,plane+.012,z-.23)],WOOD,(.11,.052,.022))
            for a,b,hh,tint in ((-.30,.015,.35,(.69,.59,.42)),(.055,.33,.23,(.50,.36,.19))):
                f.face([(x+a,plane+.013,z-.08),(x+b,plane+.013,z-.08),
                        (x+(.015 if a<0 else .055),plane+.013,z+hh)],CANVAS,tint)
        shelf=bottom+.51
        f.box(mid,d-.52,shelf,w*.92,.53,.095,WOOD,(.29,.17,.082))
        for k in range(3):
            x=mid+(k-1)*w*.276
            z=shelf+.12+(k%2)*.08
            f.box(x,d-.52,z,w*.21,.28,.17,WOOD,(.30,.13,.048))
            f.box(x,d-.62,z+.18,w*.21,.055,.26,WOOD,(.42,.24,.11))
            f.box(x,d-.52,z+.094,.082,.285,.016,CANVAS,(.58,.40,.19))
    for x in (l+w*.33,l+w*.67):
        f.box(x,d+.026,(bottom+head)/2,.042,.063,h,WOOD,(.25,.22,.16))


def _portal(f,t,z,d,h,accent):
    width=1.18
    f.box(t,d-.20,z+h/2,width,.085,h,WOOD,(.11,.15,.13))
    _quad(f,t-.44,t+.44,d-.148,z+.94,z+h-.17,GLASS,(.021,.046,.047))
    stile=tuple(c*.81 for c in accent)
    for x in (t-.46,t+.46):
        f.box(x,d-.132,z+(h+.77)/2,.047,.041,h-1.06,WOOD,stile)
    f.box(t,d-.130,z+h-.44,.92,.038,.037,WOOD,stile)
    f.box(t,d-.131,z+h-.315,.036,.039,.22,WOOD,stile)
    for x in (t-.221,t+.221):
        f.box(x,d-.143,z+.49,.38,.044,.58,WOOD,stile)
        f.box(x,d-.111,z+.49,.315,.026,.505,WOOD,accent)
    f.box(t,d-.132,z+.117,width-.13,.048,.115,IRON,(.29,.23,.15))
    for x in (t-width/2,t+width/2):
        f.box(x,d-.09,z+h/2,.10,.24,h+.12,WOOD,accent)
    f.box(t,d-.09,z+h+.045,width+.10,.24,.10,WOOD,accent)
    f.box(t+.49,d-.131,z+1.02,.067,.048,.24,IRON,(.26,.20,.12))
    for dz in (-.075,.075):
        f.box(t+.49,d-.088,z+1.02+dz,.036,.092,.032,IRON,(.42,.32,.17))
    f.box(t+.49,d-.039,z+1.02,.032,.030,.18,IRON,(.50,.39,.23))
    f.box(t,d-.04,z+.032,width,.30,.065,STONE,(.37,.32,.24))


def _awning(f,l,r,top,reach,accent):
    runs=max(1,round((r-l)/.37))
    for i in range(runs):
        a=l+(r-l)*i/runs; b=l+(r-l)*(i+1)/runs
        color=accent if i%3 else tuple(min(.70,c*1.65+.085) for c in accent)
        # Both ends stay within the footprint. Pitch the awning out from the
        # recessed transom, keeping the public sidewalk overhead unobstructed.
        f.face([(a,-reach,top),(a,-.04,top-.40),(b,-.04,top-.40),(b,-reach,top)],CANVAS,color)
        _quad(f,a,b,-.04,top-.56,top-.40,CANVAS,color)

def _projecting_canopy(f,l,r,depth,top,drop,material,palette,band=2.3):
    """Outward sloping weather roof, including a front hem and end returns."""
    strips=max(1,round((r-l)/band))
    for i in range(strips):
        a=l+(r-l)*i/strips
        b=l+(r-l)*(i+1)/strips
        color=palette[i%len(palette)]
        f.face([(a,0,top),(b,0,top),(b,depth,top-drop),(a,depth,top-drop)][::-1],
               material,color)
        if material==CANVAS and band<.5:
            # Sewn scallops hang below the front tube. Keep the crown within
            # each stripe so the contrasting cloth panels join at the seams.
            for k in range(4):
                u,v=k/4,(k+1)/4
                x0,x1=a+(b-a)*u,a+(b-a)*v
                hem=top-drop-.11
                f.face([(x0,depth,hem-.075*math.sin(math.pi*u)),
                        (x1,depth,hem-.075*math.sin(math.pi*v)),
                        (x1,depth,top-drop),(x0,depth,top-drop)],material,color)
        else:
            _quad(f,a,b,depth,top-drop-.17,top-drop,material,color)
    for side,t in enumerate((l,r)):
        triangle=[(t,0,top),(t,depth,top-drop),(t,0,top-drop)]
        f.face(triangle if side else triangle[::-1],material,palette[0])


def _bottle_shelf(f,t,d,z,width):
    f.box(t,d,z,width,.32,.085,WOOD,(.24,.12,.052))
    colors=((.075,.16,.073),(.42,.24,.088),(.12,.18,.19),(.37,.33,.25))
    for i in range(7):
        x=t+width*((i+.5)/7-.5)*.91
        h=.16+.037*(i%3)
        tint=colors[i%len(colors)]
        f.box(x,d,z+.045+h/2,.084,.079,h,GLASS,tint)
        f.box(x,d,z+.080+h,.039,.042,.083,IRON,tint)


def _open_room(f,l,r,depth,base,top,wall,paint,floor):
    mid=(r+l)/2
    width=r-l
    height=top-base
    f.box(mid,-depth,base+height/2,width,.095,height,wall,paint)
    for edge in (l,r):
        f.box(edge,-depth/2,base+height/2,.09,depth,height,wall,paint)
    f.box(mid,-depth/2,base+.045,width,depth,.09,STONE,floor)
    f.box(mid,-depth/2,top,width,depth,.11,WOOD,(.30,.23,.16))


def _smallest_bar(f,z,height,paint):
    # The feature point sits at the south end of this shared frontage. Give
    # only the six-foot slot to the bar; the adjoining business has its own door.
    width=1.8288
    depth=3.6576
    r=f.length-.29
    l=r-width
    mid=(l+r)/2
    top=z+2.73
    sage=(.29,.43,.32)
    _quad(f,0,l,0,z,z+height,WOOD,paint)
    _quad(f,r,f.length,0,z,z+height,WOOD,paint)
    _quad(f,l,r,0,top,z+height,WOOD,paint)
    _open_room(f,l,r,depth,z,top,WOOD,(.34,.34,.23),(.35,.34,.26))
    # Original broad horizontal mural of sea, mangroves and a sunset. It
    # runs on the bar walls inside the aperture, clear of the sidewalk.
    for x in (l+.048,r-.048):
        rings=(-0.05,-.9,-1.7,-2.6,-depth+.10)
        def stripe(lower,upper,color):
            for i,(a,b) in enumerate(zip(rings,rings[1:])):
                points=[(x,a,z+lower[i]),(x,b,z+lower[i+1]),
                        (x,b,z+upper[i+1]),(x,a,z+upper[i])]
                f.face(points if x<mid else points[::-1],WOOD,color)
        water=[.89,.92,.90,.95,.94]
        ridge=[1.07,1.19,1.08,1.18,1.09]
        stripe([.10]*5,water,(.095,.32,.33))
        stripe(water,ridge,(.083,.21,.104))
        stripe(ridge,[1.52]*5,(.58,.28,.13))
        stripe([1.52]*5,[2.58]*5,(.20,.30,.50))
    f.box(mid,-1.82,z+.55,width-.12,.60,.94,WOOD,(.036,.075,.061))
    f.box(mid,-1.82,z+1.05,width-.09,.68,.10,WOOD,(.35,.17,.068))
    for shelf in (1.17,1.65,2.12):_bottle_shelf(f,mid,-depth+.20,z+shelf,width-.25)
    for x in (l,r):
        f.box(x,.056,z+1.42,.12,.18,2.81,WOOD,sage)
        f.box(x,-.22,z+2.53,.10,.07,.31,IRON,(.16,.14,.10))
    _sign(f,mid,z+2.60,-.21,'SMALLEST BAR',width-.16,(.09,.105,.073))
    _projecting_canopy(f,l-.17,r+.14,.73,z+3.23,.19,CANVAS,[(.67,.45,.13)])
    _portal(f,l*.30,z+.08,.04,2.23,(.19,.31,.25))
    window(f,l*.73,z+.64,min(1.59,l*.30),1.40)
    _projecting_canopy(f,.16,l-.17,.95,z+3.02,.36,CANVAS,[(.17,.28,.23),(.57,.56,.42)],.40)
    f.box(l/2,.015,z+height-.38,l,.20,.20,WOOD,sage)
    return True


def _amigos(f,z,height,paint):
    # Open counter bays face Greene. Continuous café fascia and the
    # returning red canopy are visible before the plane reaches the street.
    l,r=.37,f.length-.37
    depth=2.63
    head=z+2.88
    accent=(.38,.065,.043)
    _open_room(f,l,r,depth,z,head,WOOD,(.29,.23,.15),(.28,.24,.17))
    for a,b in ((0,l),(r,f.length)):
        _quad(f,a,b,0,z,z+height,WOOD,paint)
    _quad(f,l,r,0,head,z+height,WOOD,paint)
    span=r-l
    # The opening has a walk-through at the end. Stools and foot rails sit
    # behind the building line so there is no ground geometry in the roadway.
    start=l+1.22
    counter=(start+r)/2
    f.box(counter,-.83,z+.55,r-start,.46,.95,WOOD,(.24,.125,.055))
    f.box(counter,-.80,z+1.065,r-start+.07,.61,.10,WOOD,(.44,.252,.10))
    f.box(counter,-.37,z+.36,r-start,.055,.055,IRON,(.26,.25,.21))
    count=max(3,int((r-start)/.88))
    for i in range(count):
        t=start+(i+.5)*(r-start)/count
        f.box(t,-.16,z+.38,.09,.09,.67,IRON,(.15,.15,.13))
        f.box(t,-.16,z+.10,.27,.25,.095,IRON,(.21,.20,.17))
        f.box(t,-.16,z+.75,.34,.32,.085,WOOD,(.38,.19,.072))
    for i in range(1,4):
        t=l+span*i/4
        f.box(t,-.77,z+1.91,.11,.15,1.83,WOOD,(.15,.10,.064))
        f.box(t,-.18,z+2.83,.11,.91,.13,WOOD,(.26,.17,.11))
    _bottle_shelf(f,l+span*.68,-depth+.20,z+1.73,span*.46)
    f.box(l+span*.25,-depth+.11,z+1.37,span*.31,.10,1.03,IRON,(.36,.37,.33))
    _sign(f,(l+r)/2,z+3.84,.07,'AMIGOS TORTILLA BAR',span*.95,accent,.50)
    _projecting_canopy(f,l-.13,r+.13,1.10,z+3.29,.42,CANVAS,
                       [( .45,.053,.032),(.43,.048,.027),(.48,.064,.040)])
    return True


def _kino_workshop(f,z,height,paint):
    l,r=1.53,f.length-1.53
    bays=4
    w=(r-l)/bays
    head=z+2.93
    depth=2.25
    _open_room(f,l,r,depth,z,head,PLAIN,(.30,.25,.18),(.28,.24,.20))
    for a,b in ((0,l),(r,f.length)):
        _quad(f,a,b,0,z,z+height,PLAIN,paint)
    _quad(f,l,r,0,head,z+height,WOOD,paint)
    roof=(.42,.42,.35)
    _projecting_canopy(f,l-.27,r+.27,1.88,z+3.55,.50,'KWO_KinoRoof',[roof,(.39,.40,.34)])
    for i in range(bays+1):
        x=l+i*w
        f.box(x,1.74,z+1.48,.145,.145,2.94,WOOD,(.37,.28,.17))
        f.box(x,1.74,z+.17,.26,.26,.30,STONE,(.40,.34,.27))
        f.box(x,.87,z+3.00,.12,1.74,.15,WOOD,(.29,.22,.14))
        if i==bays:continue
        t=x+w/2
        f.box(t,-.86,z+.94,w*.77,.65,.105,WOOD,(.39,.25,.14))
        for end in (-.32,.32):
            f.box(t+end*w,-.86,z+.50,.11,.53,.86,WOOD,(.29,.19,.11))
        # Alternating leather cutting rolls and stacked sandal lasts on the
        # work benches, spaced sufficiently to see their shadows at a low pass.
        for k in range(4):
            tx=t+(k-1.5)*w*.15
            tint=((.27,.105,.046),(.46,.29,.15),(.105,.068,.049))[(k+i)%3]
            f.box(tx,-.85,z+1.035,.14,.31,.07,WOOD,tint)
            f.box(tx,-.85,z+1.10,.135,.10,.09,WOOD,tint)
        _quad(f,t-w*.34,t+w*.34,-depth+.053,z+1.25,z+2.37,GLASS,(.045,.078,.071))
    # Roof fascia is viewed across the courtyard. Name sign sits on the front
    # beam rather than on a wall obscured by the roof.
    f.box((l+r)/2,1.74,z+2.84,r-l+.30,.18,.32,WOOD,(.24,.15,.084))
    _sign(f,(l+r)/2,z+2.85,1.85,'KINO SANDALS',r-l-.55,(.22,.13,.064),.45)
    return True


def _frontage(f,ring,base,height,paint,accent,word,number,hero,second):
    # Cut the gallery back from the building line. Fit both ends to the lot
    # even where a trapezoidal parcel leaves an acute wedge at the corner.
    reach=1.64 if hero else min(1.85,max(.78,f.length*.075))
    left,right=.44,f.length-.44
    room_depth=2.35 if hero else .33
    while left<right and not _inside(f.point(left,-reach-room_depth,base)[:2],ring):left+=.25
    while right>left and not _inside(f.point(right,-reach-room_depth,base)[:2],ring):right-=.25
    if right-left<3.25:return False
    floor=base+.12
    ceiling=min(base+height-.35,base+(3.45 if height>5.5 else 3.13))
    d=-reach
    _quad(f,0,left,0,base,base+height,WOOD,paint)
    _quad(f,right,f.length,0,base,base+height,WOOD,paint)
    _quad(f,left,right,0,ceiling,base+height,WOOD,paint)
    f.box((left+right)/2,d/2,base+.06,right-left,reach,.12,STONE,(.32,.30,.25))
    f.box((left+right)/2,d/2,ceiling+.04,right-left,reach,.095,WOOD,(.34,.29,.20))
    for xx in (left,right):f.box(xx,d/2,(ceiling+floor)/2,.11,reach,ceiling-floor,WOOD,paint)
    span=right-left
    bays=max(2,min(8,round(span/3.25)))
    bay=span/bays
    doorbay=1 if bays>2 else 0
    if second:doorbay=bays//2
    for i in range(bays):
        a=left+i*bay; b=a+bay; mid=(b+a)/2
        if i==doorbay:
            _quad(f,a,mid-.61,d,floor,ceiling,WOOD,paint)
            _quad(f,mid+.61,b,d,floor,ceiling,WOOD,paint)
            doorh=min(2.22,ceiling-floor-.18)
            _quad(f,mid-.61,mid+.61,d,floor+doorh,ceiling,WOOD,paint)
            if ceiling-floor-doorh>.45:
                sill=floor+doorh+.14
                top=ceiling-.085
                _quad(f,mid-.53,mid+.53,d+.012,sill,top,GLASS,(.039,.068,.062))
                for offset in (-.53,-.178,.178,.53):
                    f.box(mid+offset,d+.035,(sill+top)/2,.043,.064,top-sill,WOOD,accent)
                for edge in (sill,top):
                    f.box(mid,d+.035,edge,1.11,.065,.052,WOOD,accent)
            _portal(f,mid,floor,d,doorh,accent)
        else:
            l,r=a+.20,b-.20
            bottom=floor+.45; head=ceiling-.34
            _quad(f,a,l,d,floor,ceiling,WOOD,paint)
            _quad(f,r,b,d,floor,ceiling,WOOD,paint)
            _quad(f,l,r,d,floor,bottom,WOOD,paint)
            _quad(f,l,r,d,head,ceiling,WOOD,paint)
            if hero and i==(0 if doorbay!=0 else 1):
                _room(f,mid,r-l,d,bottom,head-bottom,number==878225346)
            elif hero:
                _shadowbox(f,l,r,d,bottom,head,number==878225346,i)
            else:
                for pane in range(3):
                    x0=l+(r-l)*pane/3; x1=l+(r-l)*(pane+1)/3
                    tint=[(.011,.035,.041),(.029,.048,.043),(.043,.054,.045)][(i+pane+number)%3]
                    _quad(f,x0,x1,d-.12,bottom,head,GLASS,tint)
                    if pane:f.box(x0,d-.04,(bottom+head)/2,.044,.085,head-bottom,WOOD,TRIM)
                if (number+i)%2:
                    shade_y=head-.28-.20*(i%3)
                    _quad(f,l,r,d-.085,shade_y,head,CANVAS,(.21,.18,.13))
                    f.box(mid,d-.062,shade_y,r-l,.052,.04,WOOD,(.16,.115,.078))
            for x in (l,r):f.box(x,d-.048,(head+bottom)/2,.085,.21,head-bottom+.08,WOOD,accent)
            for zz in (bottom,head):f.box(mid,d-.035,zz,r-l+.10,.23,.09,WOOD,TRIM)
            f.box(mid,d-.008,head-.35,r-l,.074,.043,WOOD,TRIM)
            if hero:
                for w in range(2):
                    t=l+(w+.5)*(r-l)/2
                    f.box(t,d+.012,floor+.24,(r-l)*.46,.073,.29,WOOD,accent)
                    f.box(t,d+.050,floor+.24,(r-l)*.42,.032,.205,WOOD,tuple(c*1.30 for c in accent))
        if i:
            t=a
            f.box(t,-.14,(ceiling+floor)/2,.16,.20,ceiling-floor,WOOD,accent)
            f.box(t,-.14,floor+.34,.26,.28,.68,WOOD,TRIM)
            f.box(t,-.14,ceiling-.11,.32,.31,.20,WOOD,TRIM)
    if number in (878225346,495332224,495332223,494966309):
        _awning(f,left,right,ceiling+.13,reach,accent)
        _sign(f,(left+right)/2,ceiling+.47,.035,word,span*.9,accent)
    else:
        _sign(f,(left+right)/2,ceiling+.23,.035,word,span*.90,accent)
        for j in range(bays):
            x=left+(j+.5)*bay
            f.box(x,-.025,ceiling+.14,bay-.09,.12,.055,WOOD,TRIM)
    if hero:
        # Deep painted fascia with two stepped moldings frames both signboards.
        f.box((left+right)/2,-.024,ceiling+.29,right-left,.085,.69,WOOD,accent)
        for band,dep in ((ceiling+.67,.16),(ceiling-.065,.19)):
            f.box((left+right)/2,.028,band,right-left+.08,dep,.083,WOOD,tuple(c*.80 for c in accent))
    if number==878225346:
        # Two pitched sidewalk shades frame the central pedestrian entrance.
        # The open break keeps the raised nameboard visible on the approach.
        door=left+(doorbay+.5)*bay
        for a,b in ((left,door-.70),(door+.70,right)):
            _projecting_canopy(f,a,b,.93,ceiling+.15,.36,CANVAS,
                               [( .067,.17,.11),(.57,.53,.37)],.37)
    if height>5.4:
        for i in range(bays):
            window(f,left+(i+.5)*bay,ceiling+.87,min(bay*.51,1.38),min(1.34,base+height-ceiling-1.05))
    return True


def _rooftop_fittings(g,b,roof,family,num):
    ring=ccw(b['outer'])
    q,r=max(_edges(ring),key=lambda e:math.dist(*e))
    f=_Facade(g,q,r)
    if family in ('parapet','exchange','kino','double','courtyard'):
        for i,frac in enumerate((.19,.43,.71,.85)):
            t=f.length*frac
            d=-(2.35+1.50*(i%2))
            corners=[f.point(t+dt,d+dd,0)[:2] for dt in (-.80,.80) for dd in (-.63,.63)]
            if not all(_inside(p,ring) for p in corners):continue
            z=max(roof(p) for p in corners)
            f.box(t,d,z+.05,1.50,1.13,.30,IRON,(.17,.18,.16))
            f.box(t,d,z+.28,1.36,.97,.36,IRON,(.32,.33,.28))
            for k in range(7):
                f.box(t-.51+k*.17,d,z+.469,.066,.78,.025,IRON,(.14,.16,.15))
    elif family=='hip':
        t=f.length*.54
        d=-2.40
        p=f.point(t,d,0)[:2]
        if _inside(p,ring):
            z=roof(p)
            f.box(t,d,z+.09,.62,.54,.38,IRON,(.22,.23,.22))
            f.box(t,d,z+.31,.65,.58,.11,IRON,(.29,.29,.27))
    elif family=='bar':
        # Cookline exhaust: raised curb, duct elbow and broad upblast cap.
        # Keep the entire equipment base within the surveyed kitchen roof.
        t=f.length*.48
        d=-2.25
        corners=[f.point(t+a,d+b,0)[:2] for a in (-1.35,1.35) for b in (-.62,.62)]
        if all(_inside(p,ring) for p in corners):
            z=max(roof(p) for p in corners)
            f.box(t,d,z+.03,2.63,1.16,.33,IRON,(.24,.25,.22))
            f.box(t,d,z+.34,2.38,.75,.45,IRON,(.36,.35,.30))
            f.box(t-.74,d,z+.69,.64,.65,.60,IRON,(.32,.31,.28))
            f.box(t-.74,d,z+1.00,.94,.91,.16,IRON,(.42,.42,.37))
    if family=='exchange':
        # The pointed Front/Duval end in NAIP has a small clay-red roof cap.
        corner=max(ring,key=lambda p:p[0])
        c=center(ring)
        x,y=(corner[i]+(c[i]-corner[i])*.24 for i in (0,1))
        z=roof((x,y))
        loop=[(x+2.05*math.cos(k*math.tau/8),y+2.05*math.sin(k*math.tau/8)) for k in range(8)]
        if all(_inside(p,ring) for p in loop):
            for a,c in _edges(loop):
                g.face([(*a,z-.35),(*c,z-.35),(*c,z+.68),(*a,z+.68)],WOOD,TRIM)
                g.face([(*a,z+.68),(*c,z+.68),(x,y,z+2.13)],ROOF,(.38,.125,.058))


def _produce(b,Batch,export,profile,neighbours):
    name,fronts,height,family,roof_color,paint,accent,word=profile
    number=int(b['id'].split('/')[1]) if b['id'].startswith('way/') else 0
    g=_Geometry()
    z=b['ground_m']
    ring=ccw(b['outer'])
    roof=_roof(g,b,z+height,family,roof_color,fronts[0])
    count=0
    for j,(a,r) in enumerate(_edges(ring)):
        f=_Facade(g,a,r)
        if number==0 and j==11:
            count+=int(_kino_workshop(f,z,height,paint))
        elif number==495332224 and j==fronts[0]:
            count+=int(_amigos(f,z,height,paint))
        elif number==495332222 and j==fronts[0]:
            count+=int(_smallest_bar(f,z,height,paint))
        elif j in fronts and _frontage(f,ring,z,height,paint,accent,word,number,b['id'] in PILOT_IDS and j==fronts[0],j!=fronts[0]):
            count+=1
        else:
            _quad(f,0,f.length,0,z,z+height,PLAIN if family in ('parapet','exchange','kino') else WOOD,paint)
            for k in range(max(0,int((f.length-1)/3.5))):
                t=2.0+k*3.5
                if t>f.length-.95:continue
                # A shared party wall needs no trim crossing the property line.
                outside=f.point(t,.48,0)[:2]
                if any(_inside(outside,p) for p in neighbours):continue
                if (j+k+number)%5==0:continue
                window(f,t,z+1.24,1.04,1.25)
                if family in ('hip','gable','bar'):
                    for side in (-1,1):
                        x=t+side*.72
                        f.box(x,.076,z+1.87,.32,.11,1.27,WOOD,accent)
                        for s in range(7):f.box(x,.142,z+1.35+s*.16,.27,.045,.037,WOOD,tuple(v*.76 for v in accent))
        if f.length>.42:
            f.box(f.length/2,.014,z+height-.09,f.length,.18,.18,WOOD,TRIM)
            if family=='parapet':
                f.box(f.length/2,-.08,z+height+.22,f.length,.21,.55,PLAIN,paint)
                f.box(f.length/2,-.08,z+height+.54,f.length,.30,.095,IRON,(.31,.32,.28))
    _rooftop_fittings(g,b,roof,family,number)
    origin=center(ring)
    batch=Batch()
    for points,mat,tint in g.faces:
        batch.face([(n-origin[0],e-origin[1],h) for n,e,h in points],mat,tint)
    metadata=dict(building_name=name,osm_feature=b['id'] if number else None,
                  footprint_source='cached OSM' if number else 'January 2023 USGS/USDA NAIP reconstruction',
                  frontages=count,fully_modeled_displays=int(b['id'] in PILOT_IDS),cull_distance_m=2800)
    if number in PLACES:
        place,address,url,provenance=PLACES[number]
        metadata.update(place_name=place,address=address,place_reference=url,interpretation=provenance)
    export('KWO_'+name,batch,position=(*origin,0),role='block_building',collision=True,metadata=metadata)
    return dict(**metadata,triangles=g.triangles)


def make_buildings(scene,Batch,export,feature_ids=None):
    from KeyWestOldTownStreet import KINO_OUTER
    selected=SELECTED_IDS if feature_ids is None else frozenset(feature_ids)
    if not selected<=SELECTED_IDS:raise ValueError('Unknown Old Town footprint')
    buildings={b['id']:b for b in scene['buildings'] if b['id'] in SELECTED_IDS}
    if set(buildings)!=SELECTED_IDS:raise ValueError('Incomplete Old Town source')
    kino=dict(id='photo/kino',outer=KINO_OUTER,holes=[],ground_m=scene['terrain']['land_height_m'],
              roof_triangles_ne=triangulate_simple(ccw(KINO_OUTER)))
    records=[]
    for id in FEATURES:
        if id not in selected:continue
        b=buildings[id]
        neighbours=[t['outer'] for t in [*buildings.values(),kino] if t is not b]
        records.append(_produce(b,Batch,export,PROFILES[int(id.split('/')[1])],neighbours))
    if selected==SELECTED_IDS:
        ring=ccw(KINO_OUTER)
        # Rear long shop and the two yard fronts follow the photographic outline.
        fronts=tuple(i for i,(p,q) in enumerate(_edges(ring))
                     if math.dist(p,q)>12 and (p[1]+q[1])/2< -3642)
        if not fronts:raise ValueError('Expected a Kino courtyard frontage')
        profile=('KinoShowroom',fronts,4.05,'kino',(.45,.43,.375),(.46,.39,.29),(.24,.19,.12),'MARKET')
        records.append(_produce(kino,Batch,export,profile,[t['outer'] for t in buildings.values()]))
    return dict(buildings=records,mapped_footprints=len(selected),photo_reconstructions=int(selected==SELECTED_IDS),
                source_urls=REFERENCES)
