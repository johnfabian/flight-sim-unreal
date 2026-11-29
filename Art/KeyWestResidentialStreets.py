"""Original Key West house fronts, registered to an existing outward wall.

The street photographs guide proportions and facade types; the mapped houses
are not surveyed replicas. Geometry stays within the caller's cleared rectangle.
The layer contains a cut wall, recessed openings and open galleries. Underlying
city-shell walls and collision are retained. All dimensions are in metres.
"""
from KeyWestArchitecture import WALL_PALETTE
import KeyWestPorchFurniture as porch_furniture


REFERENCES = {
    'historic_types': 'https://www.cityofkeywest-fl.gov/DocumentCenter/View/1551/HARC-Guidelines-PDF',
    'eyebrow_street_photos_page_95': 'https://www.floridabuilding.org/fbc/commission/FBC_1023/Acc_Adv_Council/637/637_1_ADDITION_DOC_Bishop-House-HSR-2020-0403-Part-1.pdf',
    'caroline_porch': 'https://www.floridamemory.com/items/show/100236',
    'frances_fleming_street_photos': 'https://keywest.legistar.com/View.ashx?GUID=624C337A-075B-4EF7-9278-C385493D833B&ID=13780681&M=F',
}
WOOD, METAL, GLASS, PLASTER = ('KWQ_PaintedWood', 'KWQ_WeatheredMetal',
                               'KWQ_Glass', 'KWQ_Plaster')
# The city material decodes these five original shell colors into paint. This
# front's joinery material consumes the decoded linear RGB directly.
SHELL_PAINT = dict(zip(WALL_PALETTE, (
    (.80,.73,.59), (.31,.57,.48), (.73,.43,.29), (.36,.53,.65), (.64,.48,.55),
)))
SHUTTERS = ((.048,.103,.078),(.09,.17,.20),(.22,.27,.24),
            (.23,.105,.081),(.41,.45,.40))
ROOFS = ((.48,.51,.50),(.41,.49,.47),(.31,.37,.39),(.49,.36,.31))
TRIM = (.77,.755,.684)
DARK = (.115,.117,.103)


def panel(f,a,b,d,z0,z1,mat,col):
    f.face([(a,d,z0),(b,d,z0),(b,d,z1),(a,d,z1)],mat,col)


def roof_band(f,a,b,back,front,back_z,front_z,thickness,mat,col):
    """Visible metal top, shaded soffit, front fascia and both end faces."""
    f.face([(a,front,front_z),(b,front,front_z),(b,back,back_z),(a,back,back_z)],mat,col)
    f.face([(a,back,back_z-thickness),(b,back,back_z-thickness),
            (b,front,front_z-thickness),(a,front,front_z-thickness)],WOOD,(.265,.265,.22))
    panel(f,a,b,front,front_z-thickness,front_z,WOOD,TRIM)
    for x,flip in ((a,False),(b,True)):
        end=[(x,back,back_z),(x,back,back_z-thickness),
             (x,front,front_z-thickness),(x,front,front_z)]
        f.face(end[::-1] if flip else end,mat,col)


def _cut_wall(f,model,openings,start,end,skin,material,paint,shades):
    ground=model['ground']
    # Include the original roof ridge where it splits a gable-facing wall.
    stops={start,end}
    stops.update(x for l,r,_ in shades for x in (l,r))
    for p,q,exterior in model['segments']:
        if not exterior:
            continue
        for n,e in (p,q):
            dn,de=n-f.q[0],e-f.q[1]
            t=dn*f.u[0]+de*f.u[1]
            if start<t<end and abs(dn*f.n[0]+de*f.n[1])<.001:
                stops.add(t)
    stops.update(x for a,b,_,_,_,_ in openings for x in (a,b))
    roof=lambda t:model['top'](f.point(t,0,ground)[:2])-.025
    xs=sorted(stops)
    for a,b in zip(xs,xs[1:]):
        if b-a<.001:
            continue
        ceiling=next((z for l,r,z in shades if l<(a+b)*.5<r),ground)
        # Under a real overhang, indirect daylight reaches the foot of the
        # wall much more readily than its junction with the porch ceiling.
        shadow=tuple(c*.64 for c in paint)
        foot=tuple(c*.78 for c in paint)
        def fill(lower,upper):
            for lo,hi,tint in ((lower,min(upper,ground+.76,ceiling),foot),
                               (max(lower,ground+.76),min(upper,ceiling),shadow),
                               (max(lower,ceiling),upper,paint)):
                if hi-lo>.0001:
                    panel(f,a,b,skin,lo,hi,material,tint)
        bottom=ground+.025
        for left,right,low,high,_,_ in openings:
            if left<(a+b)*.5<right:
                if low>bottom+.001:
                    fill(bottom,low)
                bottom=high
        if bottom<ceiling:
            cap=min(ceiling,roof(a),roof(b))
            fill(bottom,cap)
            bottom=max(bottom,cap)
        f.face([(a,skin,bottom),(b,skin,bottom),(b,skin,roof(b)),(a,skin,roof(a))],material,paint)
        f.face([(a,skin,roof(a)),(b,skin,roof(b)),(b,0,roof(b)),(a,0,roof(a))],material,paint)
    for t,orient in ((start,False),(end,True)):
        pts=[(t,0,ground+.025),(t,skin,ground+.025),(t,skin,roof(t)),(t,0,roof(t))]
        f.face(pts[::-1] if orient else pts,material,paint)


def _opening(f,op,skin,leaf,key,tier,modern):
    left,right,z,h,kind,index=op
    trim=skin+.027
    back=.064
    mid=(left+right)*.5
    rim=.071 if not modern else .06
    # The recess sides are measured between the back face and raised casing.
    f.face([(left,trim,z),(left,back,z),(left,back,h),(left,trim,h)],WOOD,(.44,.43,.37))
    f.face([(right,back,z),(right,trim,z),(right,trim,h),(right,back,h)],WOOD,(.50,.49,.43))
    f.face([(left,trim,z),(right,trim,z),(right,back,z),(left,back,z)],WOOD,TRIM)
    f.face([(left,back,h),(right,back,h),(right,trim,h),(left,trim,h)],WOOD,(.41,.40,.35))
    panel(f,left-rim,left,trim,z,h,WOOD,TRIM)
    panel(f,right,right+rim,trim,z,h,WOOD,TRIM)
    panel(f,left-rim,right+rim,trim,h,h+rim,WOOD,TRIM)
    panel(f,left-rim,right+rim,trim,z-rim*.65,z,WOOD,TRIM)
    if kind=='door':
        panel(f,left,right,back,z,h,WOOD,leaf)
        if tier:
            panel(f,left+.085,right-.085,back+.008,z+.15,z+.74,WOOD,tuple(c*.78 for c in leaf))
            panel(f,left+.085,right-.085,back+.008,z+.90,h-.12,GLASS,(.037,.066,.069))
            panel(f,mid-.018,mid+.018,back+.016,z+.90,h-.12,WOOD,leaf)
        return
    if kind=='vent':
        panel(f,left,right,back,z,h,WOOD,DARK)
        for j in range(4):
            low=z+(j+.3)*(h-z)/4
            panel(f,left,right,back+.021,low,low+(h-z)*.11,WOOD,leaf)
        return
    tone=(.058,.100,.109) if (index+key)%3 else (.128,.140,.131)
    panel(f,left,right,back,z,h,GLASS,tone)
    if not tier:
        panel(f,left,right,back+.011,z+(h-z)*.48,z+(h-z)*.48+.055,WOOD,TRIM)
        return
    if (key+index)%4==0:
        panel(f,left,right,back+.008,h-(h-z)*.33,h,WOOD,(.40,.37,.285))
    count=4 if modern else 1
    for j in range(1,count+1):
        y=z+(h-z)*j/(count+1)
        panel(f,left,right,back+.022,y-.022,y+.022,WOOD,TRIM)
    if not modern:
        panel(f,mid-.019,mid+.019,back+.025,z,h,WOOD,TRIM)
    shutter_width=min((right-left)*.34,.39)
    if modern or kind=='clerestory':
        return
    for a,b in ((left-rim-shutter_width,left-rim),(right+rim,right+rim+shutter_width)):
        panel(f,a,b,skin+.039,z-.03,h+.03,WOOD,leaf)
        if tier>=2:
            # Tilted slats catch highlights from above instead of painted stripes.
            slots=6
            for j in range(slots):
                y=z+.08+(h-z-.16)*j/slots
                f.face([(a+.024,skin+.065,y),(b-.024,skin+.065,y),
                        (b-.024,skin+.043,y+.072),(a+.024,skin+.043,y+.072)],WOOD,
                       tuple(c*1.13 for c in leaf))
            panel(f,a,b,skin+.046,(z+h)*.5-.035,(z+h)*.5+.035,WOOD,leaf)


def _post(f,t,d,z0,z1,width,col):
    """Open-ended square section; ends seat in the platform and header."""
    w=width*.5
    panel(f,t-w,t+w,d+w,z0,z1,WOOD,col)
    f.face([(t+w,d-w,z0),(t-w,d-w,z0),(t-w,d-w,z1),(t+w,d-w,z1)],WOOD,col)
    for side in (-1,1):
        x=t+side*w
        points=[(x,d+w,z0),(x,d-w,z0),(x,d-w,z1),(x,d+w,z1)]
        f.face(points if side==1 else points[::-1],WOOD,col)


def _railing(f,left,right,d,low,entry,tier):
    if left<entry<right:
        return
    width=right-left
    f.box((left+right)/2,d,low+.88,width,.102,.095,WOOD,TRIM)
    if tier==0:
        panel(f,left,right,d+.015,low+.31,low+.39,WOOD,TRIM)
        return
    f.box((left+right)/2,d,low+.18,width,.078,.073,WOOD,TRIM)
    spindles=max(2,min(16,round(width/.20)))
    for j in range(spindles):
        t=left+(j+.5)*width/spindles
        # The broad faces of the small rectangular balusters remain readable
        # from either side of the gallery; conceal their ends in the rails.
        panel(f,t-.026,t+.026,d+.022,low+.19,low+.85,WOOD,TRIM)
        f.face([(t+.026,d-.022,low+.19),(t-.026,d-.022,low+.19),
                (t-.026,d-.022,low+.85),(t+.026,d-.022,low+.85)],WOOD,TRIM)


def _bays(start,end,modern,family,key,tier):
    rhythm=(key>>8)%4
    nominal=(2.65 if modern else 2.47)*(1.,.88,1.18,.95)[rhythm]
    count=max(2,min(4 if tier==0 else 6,round((end-start)/nominal)))
    entries=((count-1)//2,0,count-1,count//2)
    entry=entries[(key>>5)%4]
    if family=='cigar_cottage':
        entry=key%2*(count-1)
    # A door bay and a window bay do not necessarily occupy equal portions
    # of the elevation. Some lots group their two sash toward the same room.
    sequences=((1.,),(.83,.92,1.22),(1.24,.80,.86),(1.08,1.21,.81))
    sequence=sequences[rhythm]
    weights=[sequence[(i+((key>>12)%3))%len(sequence)] for i in range(count)]
    unit=(end-start)/sum(weights)
    x=start
    bays=[]
    for i,weight in enumerate(weights):
        span=weight*unit
        shift=(.07 if i%2==0 else -.07) if rhythm==2 else 0
        center=x+span*(.50+shift)
        # Available width about an off-center opening, including its shutters.
        bays.append((center,2*min(center-x,x+span-center)))
        x+=span
    return bays,entry


def _porch(f,model,reach,kind,door,key):
    start,end=.26,f.length-.26
    width=end-start
    ground=model['ground']
    eave=min(model['top'](f.point(t,0,ground)[:2]) for t in (start,end))
    variation=(key>>13)%6
    # Eyebrow upper windows sit under an extended roof. Keep that overhang
    # continuous. A stacked gallery may instead cover one side of the house.
    if kind=='eyebrow':
        variation=0
    form=('full','offset','stoop','return','deep','offset')[variation]
    if form=='return' and width<6.2:
        form='offset'
    wing=None
    if form in ('offset','stoop','return'):
        if form=='stoop':
            span=min(width,2.5+((key>>20)%3)*.29)
        else:
            span=min(width,max(3.55,width*(.47+.065*((key>>17)%3))))
        # Keep the entire stair opening and its two side columns on the deck.
        bias=(.32,.50,.68)[(key>>18)%3]
        left=max(start,min(end-span,door-max(.86,min(span-.86,span*bias))))
        right=left+span
        if form=='return':
            west,east=left-start,end-right
            length=min(2.4,max(west,east))
            if length>=1.22:
                wing=(left-length,left) if west>east else (right,right+length)
            else:
                form='offset'
        start,end=left,right
    front=reach-.38
    if form=='stoop':
        front=min(front,1.16)
    elif form=='deep':
        front=reach-.26
    stacked=kind in ('double_gallery','walkup') and form!='stoop'
    eyebrow=kind=='eyebrow'
    roof_back=min(eave-(.07 if stacked or eyebrow else .16),
                  ground+(6.18 if stacked or eyebrow else 3.32))
    return dict(form=form,start=start,end=end,wing=wing,front=front,
                stacked=stacked,roof_back=roof_back,
                roof_front=roof_back-(.47 if eyebrow else .32))


def _gable_hood(f,l,r,back,front,eaves,peak,col):
    mid=(l+r)*.5
    for a,b,za,zb in ((l,mid,eaves,peak),(mid,r,peak,eaves)):
        f.face([(a,front,za),(b,front,zb),(b,back,zb),(a,back,za)],METAL,col)
        f.face([(a,front,za-.09),(b,front,zb-.09),(b,front,zb),(a,front,za)],WOOD,TRIM)
    f.face([(l,front-.055,eaves-.08),(r,front-.055,eaves-.08),
            (mid,front-.055,peak-.08)],WOOD,(.46,.455,.40))
    f.face([(l,back,eaves-.09),(r,back,eaves-.09),(r,front,eaves-.09),(l,front,eaves-.09)],
           WOOD,(.225,.235,.20))
    for x in (l,r):
        f.box(x+(.035 if x==l else -.035),(front+back)*.5,eaves-.045,
              .07,front-back,.09,WOOD,TRIM)


def _gallery(f,model,reach,kind,door,skin,col,key,tier,layout):
    ground=model['ground']
    start,end=layout['start'],layout['end']
    form=layout['form']
    platform_z=ground+(.28 if kind=='bungalow' else .40)
    stacked=layout['stacked']
    roof_back,roof_front=layout['roof_back'],layout['roof_front']
    front=layout['front']
    porch=front-.08
    post=porch-.14
    tiers=[platform_z,ground+3.05] if stacked else [platform_z]
    # The lowest portion remains open between individual masonry piers.
    deck_color=(.39,.405,.36) if kind=='walkup' else (.33,.28,.22)
    cols=max(1 if form in ('stoop','offset','return') else 2,min(6,round((end-start)/2.8)))
    xs=[start+.13+(end-start-.26)*j/cols for j in range(cols+1)]
    # A bay remains open for the door and exterior stairs even on asymmetric
    # two-bay cottages and broad gallery fronts with an odd number of openings.
    for j in range(1,len(xs)-1):
        if abs(xs[j]-door)<.67:
            xs[j]=door+(.67 if door<xs[j] else -.67)
    if tier==2 and form!='stoop':
        for item in porch_furniture.plan(start,end,skin,post,door,key):
            porch_furniture.model(f,item,platform_z,key)
    for floor,z in enumerate(tiers):
        f.box((start+end)/2,(porch+skin)/2,z-.072,end-start,porch-skin,.144,WOOD,deck_color)
        under=ground+3.05-.145 if stacked and floor==0 else roof_front-.10
        for j,t in enumerate(xs):
            if floor==0:
                _post(f,t,post,ground+.015,z-.14,.28,(.38,.38,.33))
            _post(f,t,post,z,under,.145 if kind!='walkup' else .23,TRIM)
            if tier>=1:
                f.box(t,post,under-.11,.21,.20,.15,WOOD,TRIM)
            if j and (floor or kind not in ('eyebrow','bungalow') or key%3==0):
                _railing(f,xs[j-1]+.075,t-.075,post,z,door if not floor else -1,tier)
    back=skin-.03
    hip=min((end-start)*.18,front-back) if key%3==1 and kind not in ('eyebrow','walkup') else 0.
    if form=='stoop':
        _gable_hood(f,start,end,back,front,roof_front,min(roof_back+.28,roof_front+.53),col)
    elif hip:
        f.face([(start,front,roof_front),(end,front,roof_front),(end-hip,back,roof_back),
                (start+hip,back,roof_back)],METAL,col)
        f.face([(start,front,roof_front),(start+hip,back,roof_back),(start,back,roof_front)],METAL,col)
        f.face([(end,front,roof_front),(end,back,roof_front),(end-hip,back,roof_back)],METAL,col)
        for a,b in ((start,start+.09),(end-.09,end)):
            f.box((a+b)*.5,(back+front)*.5,roof_front-.055,b-a,front-back,.11,WOOD,TRIM)
        panel(f,start,end,front,roof_front-.095,roof_front,WOOD,TRIM)
        f.face([(start,back,roof_front-.094),(end,back,roof_front-.094),
                (end,front,roof_front-.094),(start,front,roof_front-.094)],WOOD,(.265,.265,.22))
    else:
        roof_band(f,start,end,back,front,roof_back,roof_front,.095,METAL,col)
    if tier>=1 and form!='stoop':
        # Raised seams run down the pitch from wall flashing to the folded drip edge.
        n=max(1,round((end-start)/.56))
        for j in range(1,n):
            x=start+j*(end-start)/n
            if x<start+hip+.026 or x>end-hip-.026:
                continue
            f.face([(x-.024,front,roof_front+.004),(x,front,roof_front+.025),
                    (x,skin-.03,roof_back+.025),(x-.024,skin-.03,roof_back+.004)],METAL,col)
            f.face([(x,front,roof_front+.025),(x+.024,front,roof_front+.004),
                    (x+.024,skin-.03,roof_back+.004),(x,skin-.03,roof_back+.025)],METAL,col)
    if layout['wing']:
        l,r=layout['wing']
        wing_front=front*.63
        outer=l+.12 if r==start else r-.12
        # A stepped L in plan turns back toward the cladding on the same
        # surveyed face, so neither roof nor railing enters the adjacent lot.
        for floor,z in enumerate(tiers):
            f.box((l+r)*.5,(skin+wing_front-.07)*.5,z-.072,r-l,wing_front-.07-skin,
                  .144,WOOD,deck_color)
            _post(f,outer,wing_front-.15,z,ground+3.05-.145 if stacked and not floor else roof_front-.18,
                  .145,TRIM)
            _railing(f,l+.09,r-.09,wing_front-.15,z,-1,tier)
            for rail_height in (.22,.87):
                f.box(outer,(skin+wing_front-.15)*.5,z+rail_height,.09,wing_front-.15-skin,.08,WOOD,TRIM)
        roof_band(f,l,r,back,wing_front,roof_back-.19,roof_front-.09,.085,METAL,col)
    # Two treads ahead of the open bay stay inside the supplied clearance.
    stair_end=min(reach,porch+.52)
    for i in range(2):
        front_step=porch+(i+1)*(stair_end-porch)/2
        back_step=porch+i*(stair_end-porch)/2
        height=(platform_z-ground)*(2-i)/3
        f.box(door,(front_step+back_step)*.5,ground+height/2,1.15,front_step-back_step,height,WOOD,deck_color)


def decorate(g,b,model,facade,key,detail_level):
    """Return the inferred family, or None on tiny, low or uncleared fronts.

    street_reach_m is the verified outward clearance, including path exclusions.
    Facade spans the original CCW footprint edge. Existing decorative fronts on
    it are removed by the city layer; the opaque shell panes stay behind the skin.
    """
    tier=max(0,min(2,int(detail_level)))
    reach=min(2.05,float(model.get('street_reach_m',.30)))
    f=facade
    ground=model['ground']
    start,end=.20,f.length-.20
    eave=min(model['top'](f.point(t,0,ground)[:2]) for t in (start,end))
    h=eave-ground
    if end-start<3.20 or reach<.30 or h<2.43:
        return None
    historic=b.get('zone')=='old_town'
    family='single_gallery' if historic else 'bungalow'
    if h>=5.8 and (b.get('kind')=='apartments' or not historic):
        family='walkup'
    elif historic and model['pitched'] and 4.20<h<6.15 and key%6==0:
        family='eyebrow'
    elif historic and h>=5.85:
        family='double_gallery'
    elif historic and f.length<=8.4:
        family='cigar_cottage'
    modern=family in ('bungalow','walkup')
    skin=.145
    paint=SHELL_PAINT[model['wall_color']]
    leaf=SHUTTERS[(key//17)%len(SHUTTERS)]
    bays,entry=_bays(start,end,modern,family,key,tier)
    door=bays[entry][0]
    levels=min(3,max(1,int((h+.25)/2.85)))
    if family=='eyebrow':
        levels=2
    elif family=='double_gallery':
        levels=max(2,levels)
    openings=[]
    deck=ground+(.28 if family=='bungalow' else .40)
    for floor in range(levels):
        for j,(center,pitch) in enumerate(bays):
            kind='window'
            low=ground+1.08+floor*2.85
            high=min(low+1.44,eave-.22)
            width=min(pitch*(.60 if modern else .48),1.62 if modern else 1.10)
            if j==entry and floor==0:
                kind='door'
                low,high,width=deck,min(deck+2.04,eave-.16),min(1.00,pitch*.59)
            elif family=='eyebrow' and floor:
                kind='clerestory'
                high=eave-.33
                low=high-.63
                width=min(width,.90)
            if high-low>.36:
                openings.append((center-width/2,center+width/2,low,high,kind,floor*len(bays)+j))
    # A street-facing roof peak often has a louvered attic vent. In an eaveside
    # view there is no gable surface above the plate on which to mount one.
    center=(start+end)/2
    walltop=model['top'](f.point(center,0,ground)[:2])
    if historic and tier and walltop-eave>.84 and key%3!=0:
        openings.append((center-.31,center+.31,eave+.075,eave+.49,'vent',levels*len(bays)))
    layout=None
    shades=[]
    if reach>=1.45 and not model.get('street_legacy_porch',False) and h>3.05:
        layout=_porch(f,model,reach,family,door,key)
        shade_z=layout['roof_front']-.10
        shades.append((layout['start'],layout['end'],shade_z))
        if layout['wing']:
            shades.append((*layout['wing'],shade_z-.11))
    _cut_wall(f,model,openings,start,end,skin,PLASTER if modern else WOOD,paint,shades)
    for op in openings:
        _opening(f,op,skin,leaf,key,tier,modern)
    if layout:
        _gallery(f,model,reach,family,door,skin,ROOFS[(key//23)%len(ROOFS)],key,tier,layout)
    else:
        # Keep a small wall hood on the tight lots where a gallery cannot fit.
        a,b=door-.66,door+.66
        canopy=min(reach,.75)
        z=min(deck+2.23,eave-.11)
        if (key>>13)%3==2 and canopy>.42:
            _gable_hood(f,a,b,skin-.018,canopy,z-.14,min(z+.11,eave-.04),ROOFS[key%len(ROOFS)])
        else:
            roof_band(f,a,b,skin-.018,canopy,z,z-.13,.065,METAL,ROOFS[key%len(ROOFS)])
        f.box(door,(skin+canopy)/2,ground+.11,1.10,canopy-skin,.22,WOOD,(.36,.34,.29))
    return family
