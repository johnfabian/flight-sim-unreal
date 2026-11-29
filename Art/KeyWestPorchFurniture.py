"""Slatted rockers, garden chairs and porch tables, in metres.

The Key West home-tour photograph shows two wooden rockers beside a small
table and potted foliage. Only the placement and proportions inform this art.
https://www.opalcollection.com/blog/key-west-historic-homes-tours/
"""
import math
from typing import NamedTuple


WOOD='KWQ_PaintedWood'
CLAY='KWQ_Plaster'
LEAF='KWF_StreetLeaf'
FINISH=((.72,.68,.57),(.37,.224,.118),(.245,.151,.090),(.57,.60,.53))


class Piece(NamedTuple):
    kind: str
    t: float
    d: float
    yaw: float


def plan(start,end,skin,post_line,door,key):
    # Work behind the rail and every structural post, including the thicker
    # walk-up columns. The stair and its direct route to the door stay open.
    near,far=skin+.099,post_line-.137
    if far-near<.98 or key%7 in (0,2,5):
        return []
    niches=[(start+.20,door-.75),(door+.75,end-.20)]
    left,right=max(niches,key=lambda interval:interval[1]-interval[0])
    span=right-left
    if span<1.16:
        return []
    style='rocker' if (key>>17)%4!=0 else 'garden_chair'
    # Keep a further 22 cm in front of the seat for foot room. A little
    # rotation brings chairs around the refreshment table or toward the entry.
    paired=span>=2.86 and key%5 in (1,4)
    sign=1 if left<door and right<door else -1
    angle=math.radians(59 if paired else (63 if key%2 else 7))
    co,si=math.cos(angle),math.sin(angle)
    half=.305*si
    back=.39*co+half
    feet=(.39+.22)*co+.19*si
    if back+feet>far-near:
        return []
    d=near+back+(far-near-back-feet)*.33
    mid=(left+right)*.5
    if paired:
        gap=.91
        items=[Piece(style,mid-gap,d,angle),Piece(style,mid+gap,d,-angle)]
    else:
        items=[Piece(style,mid-sign*min(.33,(span-1.16)/2),d,angle*sign)]
    if paired:
        items.append(Piece('planted_table' if (key>>14)%3 else 'table',mid,d+.025,0.))
    elif span>1.88 and key%3!=0:
        items.append(Piece('planted_table' if key%4 else 'pot',mid+sign*.53,d+.03,0.))
    return items


def model(f,item,floor,key):
    """Author a furnishing directly in its street tile, without new sections."""
    co,si=math.cos(item.yaw),math.sin(item.yaw)
    paint=FINISH[(key//13)%len(FINISH)]
    def face(points,mat=WOOD,tint=paint):
        # Map a right-handed object into the facade's left-handed local frame.
        f.face([(item.t+x*co+y*si,item.d-x*si+y*co,floor+z)
                for x,y,z in reversed(points)],mat,tint)

    def plank(left,right,profile,caps=True):
        # A board extruded across the chair. Its depth/height profile runs CCW.
        if caps:
            face([(left,y,z) for y,z in reversed(profile)])
            face([(right,y,z) for y,z in profile])
        for i,(y,z) in enumerate(profile):
            yy,zz=profile[(i+1)%len(profile)]
            face([(left,y,z),(left,yy,zz),(right,yy,zz),(right,y,z)])

    def upright(x,width,y0,z0,y1,z1,thick):
        d=thick*.5
        a,b=x-width/2,x+width/2
        foot=[(a,y0-d,z0),(b,y0-d,z0),(b,y0+d,z0),(a,y0+d,z0)]
        head=[(a,y1-d,z1),(b,y1-d,z1),(b,y1+d,z1),(a,y1+d,z1)]
        for i,v in enumerate(foot):
            j=(i+1)%4
            face([v,foot[j],head[j],head[i]])
        face(head)

    def pot(z,scale):
        # Terracotta belly, raised rim, dark earth, and two-tone folded leaves.
        def ring(radius,height):
            return [(math.cos(a*math.pi/4)*radius*scale,math.sin(a*math.pi/4)*radius*scale,
                     z+height*scale) for a in range(8)]
        foot,neck,lip,mouth=[ring(r,h) for r,h in ((.082,0),(.112,.151),(.122,.155),(.122,.182))]
        for low,high,col in ((foot,neck,(.405,.181,.100)),(neck,lip,(.54,.283,.153)),
                             (lip,mouth,(.505,.226,.125))):
            for i,p in enumerate(low):
                j=(i+1)%8
                face([p,low[j],high[j],high[i]],CLAY,col)
        face(mouth,CLAY,(.102,.077,.041))
        for i in range(7):
            a=i*2.39996; c,s=math.cos(a),math.sin(a)
            reach=(.113+.016*(i%3))*scale
            base=(0,0,z+.181*scale)
            mid=(reach*.53*c,reach*.53*s,z+(.27+.015*(i%3))*scale)
            tip=(c*reach,s*reach,z+(.26+.034*(i%2))*scale)
            width=.026*scale
            l=(mid[0]-s*width,mid[1]+c*width,mid[2]-.012*scale)
            r=(mid[0]+s*width,mid[1]-c*width,mid[2]-.012*scale)
            face([base,mid,tip,l],LEAF,(.094,.245,.107))
            face([base,r,tip,mid],LEAF,(.064,.169,.081))

    if item.kind=='pot':
        pot(0,1.38)
        return
    if item.kind in ('table','planted_table'):
        for x in (-.143,.143):
            for y in (-.132,.132):
                upright(x,.035,y,0,y,.431,.035)
        for j in range(3):
            y=-.183+j*.125
            plank(-.205,.205,[(y,.428),(y+.115,.428),(y+.115,.453),(y,.453)])
        if item.kind=='planted_table':
            pot(.453,1.)
        return

    rocker=item.kind=='rocker'
    seat=.430 if rocker else .367
    for x in (-.234,.234):
        if rocker:
            line=[(-.388,.041),(-.265,.016),(-.09,0),(.08,0),(.265,.019),(.38,.053)]
            # Sawn curved runners touch the deck in the middle and lift at both ends.
            plank(x-.024,x+.024,line+[(y,z+.042) for y,z in reversed(line)])
        upright(x,.046,-.205,.055 if rocker else 0.,-.282,.96 if rocker else .86,.042)
        upright(x,.048,.203,.053 if rocker else 0.,.167,.641 if rocker else .572,.047)
        arm=.639 if rocker else .570
        plank(x-.048,x+.048,[(-.254,arm),(.248,arm),(.261,arm+.026),
                              (.246,arm+.041),(-.254,arm+.041)])
        plank(x-.020,x+.020,[(-.231,seat-.051),(.198,seat-.005),
                              (.198,seat+.047),(-.231,seat+.002)])
    for j in range(5):
        y=-.224+.086*j
        low=seat+.048*(j/4)**2
        plank(-.244,.244,[(y,low),(y+.075,low+.005),(y+.075,low+.028),(y,low+.023)],False)
    for j in range(5):
        x=(j-2)*.084
        top=(.954-.013*abs(j-2)) if rocker else (.940-.036*abs(j-2))
        # Slats have a street-facing side, shaded rear and real gaps between them.
        upright(x,.063 if rocker else .078,-.215,seat+.016,-.305,top,.023)
    for h in ((.548,.920) if rocker else (.482,.826)):
        y=-.216-(h-seat)*.176
        plank(-.254,.254,[(y-.049,h),(y-.013,h),(y-.013,h+.044),(y-.049,h+.044)],False)
