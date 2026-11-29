"""Original street-facing shop, lodging and service details, in NEU metres.

The City guide (printed p.7) shows Duval's projecting canopies, glazed shop
fronts and cornices. The Petronia shop photograph shows transoms, battens and
blade signs. Searstown's leasing photograph shows separate lengths of low green
metal canopy and colonnades. They inform the district patterns. The shop names
are illustrative. The display material adds the credited panoramas in Art/StreetLife.
"""
import math

from KeyWestRoofscape import _quad


REFERENCES = {
    'duval': 'https://cityofkeywest-fl.gov/DocumentCenter/View/1551/HARC-Guidelines-PDF',
    'petronia': 'https://www.keywestsunshineclub.com/',
    'roosevelt': 'https://transformcoproperties.com/wp-content/uploads/2020/08/searstown-brochure-a.pdf',
    'hotel': 'https://www.opalcollection.com/laureate/stay/',
    'boatyard': 'https://3dboatyard.com/',
}

WOOD, METAL, GLASS = 'KWQ_PaintedWood', 'KWQ_WeatheredMetal', 'KWQ_Glass'
ROOM = 'KWS_ShopRoom'
SIGN = 'KWS_PaintedSign'
MATERIALS = {ROOM:dict(color=[1,1,1], vertex_color=True, roughness=.20),
             SIGN:dict(color=[1,1,1], roughness=.69)}
STUCCO, CLOTH = 'KWQ_Plaster', 'KWQ_Canvas'
SHADOW = (.038,.043,.040)
CREAM = (.67,.63,.50)
SILL = (.32,.29,.245)
ALUMINIUM = (.28,.31,.29)
GLAZING = ((.037,.071,.073),(.051,.079,.076),(.065,.094,.095),(.051,.065,.068))
PAINT = ((.17,.285,.245),(.385,.196,.136),(.31,.362,.34),(.196,.26,.315),(.446,.378,.252))
FABRIC = ((.132,.255,.206),(.39,.134,.097),(.175,.234,.303),(.53,.438,.29))
GOODS = ((.64,.22,.12),(.16,.39,.39),(.67,.48,.22),(.73,.60,.44),(.18,.25,.39))


def _dim(tint, factor):
    return tuple(x*factor for x in tint)


def _reveal(f,left,right,bottom,top,front,rear,trim,pane,divisions,display=False,shop_key=0):
    """Build front casing, four deep reveals and two bands of actual glazing."""
    border=min(.096,(right-left)*.07,(top-bottom)*.06)
    l,r,b,t=left+border,right-border,bottom+border,top-border
    # Narrow sills cast a real shadow. The back pane sits ahead of the shell's
    # original 25 mm windows, so this assembly also works on a split gable wall.
    outer=((left,bottom),(right,bottom),(right,top),(left,top))
    inner=((l,b),(r,b),(r,t),(l,t))
    for i,(x,z) in enumerate(outer):
        j=(i+1)%4
        a,c=inner[i],inner[j]
        f.face([(x,front,z),(outer[j][0],front,outer[j][1]),(c[0],front,c[1]),(a[0],front,a[1])],WOOD,trim)
        f.face([(a[0],front,a[1]),(c[0],front,c[1]),(c[0],rear,c[1]),(a[0],rear,a[1])],WOOD,_dim(trim,.60))
    rail=t-min(.32,(t-b)*.22)
    if display:
        # One room spans the transom and every mullion of this shop window.
        # The linear vertex channels store pane dimensions and panorama view.
        room=1 if shop_key%3==1 else 0
        orientation=(shop_key//3)%4
        encoded=(min((r-l)/24.,1.),min((t-b)/6.,1.),(room*4+orientation+.5)/8.)
        _quad(f,l,r,rear,b,t,ROOM,encoded)
    else:
        _quad(f,l,r,rear,b,rail,GLASS,pane)
        _quad(f,l,r,rear,rail,t,GLASS,_dim(pane,1.55))
    sash=front-.016 if display else rear+.014
    _quad(f,l,r,sash,rail-.031,rail+.031,WOOD,trim)
    for i in range(1,divisions):
        x=l+(r-l)*i/divisions
        _quad(f,x-.030,x+.030,sash+.010,b,t,WOOD,trim)
    return l,r,b,rail


def _vessel(f,x,depth,at,radius,relief,height,rings,mat,tint,cap=True):
    """Turn the visible half of a pot or hat; its open back faces the display wall."""
    def point(angle,r,h):
        return x+radius*r*math.cos(angle),depth+relief*r*math.sin(angle),at+height*h
    for (r0,h0),(r1,h1) in zip(rings,rings[1:]):
        for i in range(5):
            a,b=math.pi*i/5,math.pi*(i+1)/5
            f.face([point(b,r0,h0),point(a,r0,h0),point(a,r1,h1),point(b,r1,h1)],mat,tint)
    if cap:
        r,h=rings[-1]
        f.face([point(math.pi*i/5,r,h) for i in range(5,-1,-1)],mat,_dim(tint,.58))


def _shirt(f,x,d,z,scale,color):
    """Camp shirt on a rail, with dropped sleeves, a turned collar and a placket."""
    def patch(points,layer,tint):
        f.face([(x+a*scale,d+layer,z+b*scale) for a,b in points],CLOTH,tint)
    patch([(-.21,0),(.21,0),(.24,.53),(.10,.63),(-.10,.63),(-.24,.53)],.009,color)
    patch([(-.36,.38),(-.23,.32),(-.19,.50),(-.13,.61),(-.24,.56)],.004,_dim(color,.81))
    patch([(.23,.32),(.36,.38),(.24,.56),(.13,.61),(.19,.50)],.004,_dim(color,.84))
    patch([(-.10,.63),(0,.50),(-.015,.60)],.017,CREAM)
    patch([(.015,.60),(0,.50),(.10,.63)],.017,CREAM)
    _quad(f,x-.012*scale,x+.012*scale,d+.022,z+.09*scale,z+.51*scale,CLOTH,_dim(color,.55))
    _quad(f,x-.014,x+.014,d,z+.62*scale,z+.735*scale,METAL,ALUMINIUM)


def _display(f,opening,back,frame,divisions,key,detail):
    left,right,bottom,rail=opening
    span=right-left
    height=rail-bottom
    depth=back+.019
    relief=min(.082,(frame-depth)*.64)
    kind=key%3
    count=min(divisions,3 if detail else 2)
    # Center each stand inside a pane so a street viewer can see past its mullions.
    selected=([divisions//2] if count==1 else
              [round(i*(divisions-1)/(count-1)) for i in range(count)])
    pitch=span/divisions
    shelf=bottom+min(.44,height*.30)
    if kind==0:
        scale=min(1.14,pitch*1.04,height*.84)
        hanger=bottom+height*.69
        f.box((left+right)/2,depth+.023,hanger,span*.87,.046,.032,METAL,ALUMINIUM)
        for i,p in enumerate(selected):
            x=left+(p+.5)*pitch
            _shirt(f,x,depth+.026,hanger-.733*scale,scale,GOODS[(key//3+i)%len(GOODS)])
        return

    f.box((left+right)/2,depth+.028,shelf-.041,span*.90,.066,.080,WOOD,(.36,.23,.14))
    if kind==1:
        # Turned pottery in mixed profiles and sizes on a wooden display shelf.
        for i,p in enumerate(selected):
            x=left+(p+.50)*pitch
            tint=GOODS[(key//7+i)%len(GOODS)]
            jug=(i+key//5)%2==0
            profile=(((.56,0),(1,.24),(.91,.61),(.42,.79),(.42,1),(.51,1.02)) if jug
                     else ((.55,0),(.85,.19),(1,.68),(.87,.91),(.70,1)))
            h=min(height*.48,.53 if jug else .36)
            _vessel(f,x,depth,shelf,min(pitch*.25,.21),relief,h,profile,STUCCO,tint)
            if detail and pitch>1.04:
                bx=x+min(.35,pitch*.30)
                _vessel(f,bx,depth+.009,shelf,.11,relief*.67,h*.39,
                        ((.48,0),(.94,.80),(1.,1.)),STUCCO,CREAM)
        if detail and span>1.80:
            # An asymmetric high shelf leaves a clear patch of reflected glass.
            a=left+pitch*.17
            w=min(.98,span*.56)
            ledge=bottom+height*.69
            f.box(a+w/2,depth+.026,ledge-.03,w,.065,.06,WOOD,(.36,.23,.14))
            for k in (0,1):
                _vessel(f,a+w*(.23+.48*k),depth,ledge,w*.13,relief*.62,height*.13,
                        ((.43,0),(.82,.34),(1,1.)),STUCCO,GOODS[(key+k+1)%len(GOODS)])
    else:
        for i,p in enumerate(selected):
            x=left+(p+.50)*pitch
            # A short riser under each hat lets the crown and its contrasting
            # grosgrain band read against the lower window, even in bright sun.
            lift=min(height*.21,.32) if i%2==0 else .05
            f.box(x,depth+.027,shelf+lift/2,min(.22,pitch*.29),.045,lift,WOOD,(.34,.32,.24))
            radius=min(.29,pitch*.38)
            h=min(.21,height*.25)
            _vessel(f,x,depth,shelf+lift,radius,relief,h,
                    ((.98,0),(1,.13),(.57,.22),(.53,.81),(.39,1)),CLOTH,(.68,.50,.25))
            _vessel(f,x,depth+.003,shelf+lift,radius,relief,h,
                    ((.58,.28),(.57,.51)),CLOTH,GOODS[(key//5+i)%len(GOODS)],False)


def _canopy(f,left,right,edge,top,drop,tint,material,stripes=False):
    """Shed canopy with fascia, closed end returns and a visible soffit."""
    back=.113
    depth=edge-back
    lip=min(.18,max(.09,depth*.13))
    low=top-drop
    bands=max(1,round((right-left)/.39)) if stripes else 1
    for i in range(bands):
        a=left+(right-left)*i/bands
        b=left+(right-left)*(i+1)/bands
        paint=CREAM if stripes and i%2 else tint
        f.face([(a,back,top),(a,edge,low),(b,edge,low),(b,back,top)],material,paint)
        _quad(f,a,b,edge,low-lip,low,material,_dim(paint,.73))
    f.face([(left,back,top-lip),(right,back,top-lip),(right,edge,low-lip),(left,edge,low-lip)],
           material,_dim(tint,.53))
    for x,flip in ((left,False),(right,True)):
        pts=[(x,back,top),(x,edge,low),(x,edge,low-lip),(x,back,top-lip)]
        f.face(pts if flip else list(reversed(pts)),material,_dim(tint,.73))
    return low-lip


def _door(f,left,right,z,head,face,back,trim,key):
    _reveal(f,left,right,z+.031,head,face,back,trim,GLAZING[key%len(GLAZING)],1)
    _quad(f,left+.07,right-.07,back+.021,z+.11,z+.49,WOOD,_dim(trim,.67))
    handle=right-.17
    f.box(handle,back+.039,z+1.06,.037,.035,.29,METAL,ALUMINIUM)


def _store(f,m,key,detail,reach,style):
    z=m['ground']; width=f.length-.44
    usable=min(m['top'](f.q),m['top'](f.r))-z
    head=min(2.83,usable-.34)
    frame=min(.27,reach*.64)
    back=.081
    base=PAINT[(key//7)%len(PAINT)]
    trim=CREAM if style=='timber_shop' or key%3 else ALUMINIUM
    finish=WOOD if style=='timber_shop' else STUCCO
    end=.22+width
    # One continuous ground-floor bulkhead hides the inherited window grid
    # across the thresholds and at the joins between tenancy modules.
    _quad(f,.22,end,.062,z+.015,z+head+.16,finish,base)
    _quad(f,.22,end,.069,z+.015,z+.17,finish,_dim(base,.60))
    ideal=6.9 if style=='shopping_arcade' else 5.6
    count=max(1,min(8 if detail else 4,int(width/ideal+.45)))
    pitch=width/count
    leaf=FABRIC[(key//11)%len(FABRIC)]
    for j in range(count):
        a=.22+j*pitch+.12; b=.22+(j+1)*pitch-.12
        # Wide tenant bays have a slim inset side entrance and a larger display.
        # A long shopping frontage retains paired doors within an actual bay.
        span=b-a
        door_w=min(1.24,span*.36)
        if (key+j)%2:
            dl,dr=a,a+door_w
            wl,wr=dr+.13,b
        else:
            dl,dr=b-door_w,b
            wl,wr=a,dl-.13
        _door(f,dl,dr,z,z+head,frame,back,trim,key+j+1)
        sill=z+(.48 if style=='timber_shop' else .30)
        divisions=max(1,min(5,round((wr-wl)/(1.45 if detail else 2.5))))
        opening=_reveal(f,wl,wr,sill,z+head,frame,back,trim,GLAZING[(key+j)%len(GLAZING)],divisions,True,key+j)
        _display(f,opening,back,frame,divisions,key+j,detail)
        available=usable-head-.45
        if detail and available>.32 and (j==0 or style=='shopping_arcade' and j%2==0):
            height=min(.86,available,pitch*.84/4.)
            w=height*4.
            middle=(a+b)/2
            lower=z+head+.25
            f.box(middle,.107,lower+height*.5,w+.062,.10,height+.058,WOOD,_dim(trim,.63))
            design=((key//17+j)%5)*3+(key+j)%3
            _quad(f,middle-w*.5,middle+w*.5,.163,lower,lower+height,SIGN,(1.,1.,(design+.5)/16.))
        f.box((wl+wr)/2,frame-.023,sill-.045,wr-wl+.06,.075,.09,WOOD,trim)
        if style=='timber_shop' and detail:
            n=max(1,min(12,round((wr-wl)/.37)))
            for i in range(n):
                x=wl+(i+.5)*(wr-wl)/n
                _quad(f,x-.018,x+.018,.089,z+.17,sill-.095,WOOD,_dim(base,.69))
        if style=='timber_shop' and j==0 and detail and reach>.80 and head>2.4:
            # Projecting two-sided shop marker with a hanging round panel.
            x=dl+.12; at=z+head+.015
            f.box(x,reach*.48,at,.045,reach*.80,.044,METAL,SHADOW)
            center=reach*.61
            radius=min(.215,reach*.18)
            for offset in (-.012,.012):
                pts=[(x+offset,center+radius*math.cos(i*math.tau/12),at-radius-.05+radius*math.sin(i*math.tau/12))
                     for i in range(12)]
                f.face(pts if offset<0 else list(reversed(pts)),WOOD,leaf)
            for d in (center-radius*.45,center+radius*.45):
                f.box(x,d,at-.055,.025,.025,.095,METAL,SHADOW)

    crown=z+head+.17
    if style=='timber_shop' and key%3:
        # The Petronia photograph has free-standing blade signs and exposed
        # transoms. A narrow shared drip cap preserves this silhouette.
        _canopy(f,.20,end+.02,min(reach,.46),crown+.06,.055,base,METAL)
    else:
        is_arcade=style=='shopping_arcade'
        edge=min(reach,2.06 if is_arcade else 1.60)
        for j in range(count):
            left=.22+j*pitch+.025
            right=.22+(j+1)*pitch-.025
            fall=min(edge*.22,.39)
            low=_canopy(f,left,right,edge,crown,fall,leaf,METAL if is_arcade else CLOTH,
                        stripes=not is_arcade and key%4==1 and detail>0)
            if is_arcade and edge>.74:
                # Each column sits below the fascia, grounded at the pavement.
                f.box(left+.13,edge-.14,(low+z)*.5,.19,.20,low-z,STUCCO,CREAM)
                f.box(left+.13,edge-.14,z+.25,.29,.28,.50,STUCCO,SILL)
        if is_arcade and edge>.74:
            f.box(end-.14,edge-.14,(low+z)*.5,.19,.20,low-z,STUCCO,CREAM)

    # Terminate broad flat tops with a lipped stucco coping and reveal line;
    # pitched cottages keep the actual gable profile.
    if not m['pitched'] and usable>3.35 and style!='timber_shop':
        cap=z+usable
        f.box(f.length/2,.114,cap-.12,width,.109,.21,STUCCO,_dim(base,.72))
        f.box(f.length/2,.156,cap+.015,width+.05,.18,.105,STUCCO,CREAM)


def _lodging(f,m,key,detail,reach):
    z=m['ground']; width=f.length-.48
    clear=min(m['top'](f.q),m['top'](f.r))-z
    count=max(1,min(9 if detail else 5,round(width/3.66)))
    floors=max(1,min(4 if detail else 3,int(clear/2.65)))
    floor_h=min(3.06,clear/floors)
    left=.24
    deck=min(reach,1.50)
    color=PAINT[key%len(PAINT)]
    for floor in range(floors):
        bottom=z+floor*floor_h
        top=bottom+min(2.46,floor_h-.19)
        _quad(f,left,left+width,.062,bottom+.015,top+.09,STUCCO,_dim(color,.84))
        pitch=width/count
        for j in range(count):
            a=left+pitch*j
            _reveal(f,a+.20,a+pitch-.20,bottom+.10,top,min(.205,reach*.57),.084,
                    CREAM,GLAZING[(key+j+floor)%len(GLAZING)],2)
        if floor==0:
            continue
        if deck>.6:
            f.box(f.length/2,(deck+.058)/2,bottom-.05,width,deck-.058,.145,METAL,CREAM)
            f.box(f.length/2,deck-.056,bottom+.99,width,.068,.068,METAL,CREAM)
            f.box(f.length/2,deck-.056,bottom+.16,width,.056,.046,METAL,ALUMINIUM)
            for j in range(count):
                # Group the hotel rails into readable bays and shade screens.
                a=left+j*pitch
                f.box(a+.09,deck-.060,bottom+.52,.073,.082,1.0,METAL,CREAM)
                rails=max(2,min(14,round(pitch/(.24 if detail else .45))))
                for i in range(1,rails):
                    x=a+pitch*i/rails
                    _quad(f,x-.016,x+.016,deck-.053,bottom+.18,bottom+.96,METAL,ALUMINIUM)
                f.box(a+.09,(deck+.08)/2,bottom+.54,.105,deck-.08,1.15,STUCCO,_dim(color,.89))
            f.box(left+width-.06,deck-.060,bottom+.52,.073,.082,1.0,METAL,CREAM)
    _canopy(f,left,left+width,deck,z+floors*floor_h-.04,min(.23,deck*.21),color,METAL)


def _service(f,m,key,detail,reach):
    """Steel rolling doors, head boxes and contrasting pedestrian entrances."""
    z=m['ground']; width=f.length-.5
    top=min(m['top'](f.q),m['top'](f.r))
    opening=min(4.55,top-z-.36)
    n=max(1,min(4 if detail else 2,int(width/5.8)))
    pitch=width/n
    paint=PAINT[key%len(PAINT)]
    _quad(f,.25,.25+width,.062,z+.015,z+opening+.17,METAL,paint)
    for j in range(n):
        a=.25+j*pitch+.20; b=a+min(5.2,pitch*.74)
        _quad(f,a-.09,b+.09,.114,z+.025,z+opening+.10,METAL,SHADOW)
        _quad(f,a,b,.141,z+.045,z+opening,METAL,ALUMINIUM)
        ribs=max(3,round(opening/(.20 if detail else .45)))
        for i in range(1,ribs):
            level=z+opening*i/ribs
            _quad(f,a,b,.152,level-.017,level+.017,METAL,_dim(ALUMINIUM,.55))
        f.box((a+b)/2,.187,z+opening+.075,b-a+.15,.15,.17,METAL,_dim(paint,.82))
        if pitch-(b-a)>1.68:
            _door(f,b+.24,b+1.20,z,z+min(opening,2.19),min(.19,reach*.64),.084,CREAM,key+j)
    _canopy(f,.24,.26+width,min(reach,.69),z+opening+.25,min(.105,reach*.25),paint,METAL)


def decorate(g,b,model,facade,key,detail_level):
    """Decorate a clearance-checked _Facade. All dimensions are metres.

    The caller removes prior decorative overlays on this edge. The shell and
    its 25 mm glass rectangles stay intact. Returns the fitted family name.
    """
    reach=min(2.1,getattr(facade,'clearance_m',1.45))
    h=min(model['top'](facade.q),model['top'](facade.r))-model['ground']
    if facade.length<3.6 or h<2.40 or reach<.32:
        return None
    detail=int(detail_level)
    kind=model.get('street_use') or b.get('kind','')
    if kind in ('warehouse','industrial','service','hangar','garage'):
        _service(facade,model,key,detail,reach)
        return 'service_bays'
    if kind=='hotel' and h>=5.3:
        _lodging(facade,model,key,detail,reach)
        return 'lodging_gallery'
    if b.get('zone')=='old_town':
        style='timber_shop' if model['pitched'] or (facade.length<12 and key%3==0) else 'duval_shop'
    else:
        style='shopping_arcade' if facade.length>=9 else 'duval_shop'
    _store(facade,model,key,detail,reach,style)
    return style
