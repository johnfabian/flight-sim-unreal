"""Original EYW airside environment in local north/east metres."""
import math

from KeyWestAirportSurfaces import GROUND, STAND, layout


def finish(rgb, rough=.65, metal=0., double=False):
    return dict(color=rgb,roughness=rough,metallic=metal,two_sided=double)


MATERIALS = {'KWA_'+name:finish(*args) for name,args in {
    'Asphalt':((.073,.080,.082),.89), 'Taxi':((.128,.124,.117),.85),
    'Concrete':((.42,.41,.36),.81), 'White':((.81,.80,.69),.73), 'Yellow':((.88,.55,.041),.73),
    'Shell':((.68,.70,.66),.60), 'Roof':((.59,.66,.65),.47,.42,True),
    'Steel':((.25,.30,.30),.38,.72), 'Trim':((.054,.21,.215),.43,.42),
    'Glass':((.085,.36,.43),.15,.20,True), 'Signs':((1.,1.,1.),.64),
    'Rubber':((.023,.029,.029),.91), 'Cloth':((.072,.135,.147),.87,0.,True),
    'Orange':((.82,.16,.035),.60,0.,True), 'Lens':((.61,.75,.85),.23,.26),
    'Wood':((.38,.24,.14),.78), 'BlueLens':((.03,.17,.68),.22,.24),
}.items()}


def box(b,n,e,z,d,w,h,mat):
    b.box((n,e,z),(d,w,h),'KWA_'+mat)


def rod(b,a,c,r,mat,sides=8,tip=None):
    b.rod(a,c,r,'KWA_'+mat,sides,tip)


def face(b,points,mat):
    b.face(points,'KWA_'+mat)


def stripe(b,a,c,width,mat='Yellow',z=GROUND+.012):
    dn,de=c[0]-a[0],c[1]-a[1]
    length=math.hypot(dn,de)
    if length<=.009: return
    x,y=-de*width/(2*length),dn*width/(2*length)
    face(b,[(a[0]+x,a[1]+y,z),(a[0]-x,a[1]-y,z),(c[0]-x,c[1]-y,z),(c[0]+x,c[1]+y,z)],mat)


def panel(b,n,e,z,width,height,index):
    """North-facing printed sign. Right points west when looking south."""
    w,h=width/2,height/2
    face(b,[(n,e+w,z-h),(n,e+w,z+h),(n,e-w,z+h),(n,e-w,z-h)],'Signs')
    left,right=((index%2)*512+4)/1024,((index%2+1)*512-4)/1024
    top,bottom=1-((index//2)*160+4)/2048,1-((index//2+1)*160-4)/2048
    if not hasattr(b,'face_uvs'): b.face_uvs={}
    b.face_uvs[len(b.faces)-1]=[(left,bottom),(left,top),(right,top),(right,bottom)]


def chair(b,n,e,z):
    box(b,n,e,z+.44,.48,.53,.11,'Cloth')
    box(b,n-.205,e,z+.71,.095,.52,.49,'Cloth')
    for y in [-.19,.19]:
        box(b,n,e+y,z+.22,.39,.037,.40,'Steel')


def airfield(data,triangles,B,publish):
    pav,paint,lamps=B(),B(),B()
    for mat,tris in triangles.items():
        for tri in tris:
            face(pav,[(n,e,GROUND) for n,e in tri],mat)
    publish('Pavement',pav,True,4800)
    a,c=data['runway']['points'][0],data['runway']['points'][-1]
    length=math.dist(a,c)
    dn,de=(c[0]-a[0])/length,(c[1]-a[1])/length
    def runway(along,right): return (a[0]+dn*along-de*right,a[1]+de*along+dn*right)
    for start in range(112,int(length)-126,48):
        stripe(paint,runway(start,0),runway(start+24,0),.68,'White')
    for side in (-1,1):
        stripe(paint,runway(2,side*14.9),runway(length-2,side*14.9),.28,'White')
        for distance in range(0,int(length)+1,55):
            n,e=runway(distance,side*16.6)
            rod(lamps,(n,e,GROUND),(n,e,GROUND+.18),.078,'Steel',6)
            rod(lamps,(n,e,GROUND+.18),(n,e,GROUND+.29),.11,'Lens',8,.083)
    digits={'0':'abcedf','9':'abfgcd','2':'abged','7':'abc'}
    seg={'a':((0,1),(1,1)),'b':((1,.52),(1,1)),'c':((1,0),(1,.48)),'d':((0,0),(1,0)),
         'e':((0,0),(0,.48)),'f':((0,.52),(0,1)),'g':((0,.5),(1,.5))}
    for inverse,label in ((False,'09'),(True,'27')):
        def end(s,t): return runway(length-s,-t) if inverse else runway(s,t)
        for j in (-11.0,-8.0,-5.0,-2.0,2.0,5.0,8.0,11.0):
            stripe(paint,end(5,j),end(32,j),1.28,'White')
        for j,digit in enumerate(label):
            for k in digits[digit]:
                p,q=seg[k]
                stripe(paint,end(41+p[1]*18,-5.8+j*7+p[0]*4.6),end(41+q[1]*18,-5.8+j*7+q[0]*4.6),1.05,'White')
        for j in (-8.6,8.6):
            stripe(paint,end(249,j),end(277,j),3.25,'White')
    for line in data['taxiways']:
        for p,q in zip(line['points'],line['points'][1:]):
            if max(p[0],q[0])<-1000:
                stripe(paint,p,q,.18)
    lead=[(-1075,1430),(-1121,1430),(-1125,1428),(-1127,1424),(-1127,1397),
          (-1129,1392),(-1134,1390),STAND]
    for p,q in zip(lead,lead[1:]): stripe(paint,p,q,.22,z=GROUND+.021)
    stripe(paint,(-1173,1387.5),(-1173,1392.5),.22)
    # Dashed pedestrian aisle between the parking stand and lounge.
    for n in range(-1193,-1177,3):
        for e in (1368.8,1371.2): stripe(paint,(n,e),(n+1.55,e),.12,'White')
    for e in range(1460,1620,22):
        stripe(paint,(-1146,e),(-1173,e),.17)
        stripe(paint,(-1173,e-1.8),(-1173,e+1.8),.17)
    # Mandatory hold lines and identifiers, south of the runway safety area.
    for i,(n,e) in enumerate([(-1033,350),(-1032,800),(-1028,1430),(-1021,1784)]):
        for k in (0,.55,1.1,1.65):
            if k<1:
                stripe(paint,(n+k,e-8),(n+k,e+8),.22)
            else:
                for dx in range(-8,8,2): stripe(paint,(n+k,e+dx),(n+k,e+dx+1),.22)
        box(lamps,n,e+12,GROUND+.48,.39,2.1,.84,'Rubber')
        panel(lamps,n+.203,e+12,GROUND+.49,1.96,.72,16+i)
    for e in range(410,1740,52):
        n=-1085+(e-400)*.011-11
        rod(lamps,(n,e,GROUND),(n,e,GROUND+.24),.075,'Steel',6)
        rod(lamps,(n,e,GROUND+.24),(n,e,GROUND+.37),.10,'BlueLens',8,.06)
    publish('AirfieldPaint',paint,False,3500)
    publish('AirfieldFixtures',lamps,True,2300)


def lounge(B,publish):
    b=B()
    n0,n1,e0,e1=-1208.,-1194.,1360.,1380.
    z=GROUND
    # North vestibule has a 2.7 m permanent open doorway onto the apron.
    box(b,-1201,1370,z+.022,14.2,20.2,.044,'Concrete')
    box(b,n0,1370,z+1.87,.20,20.0,3.74,'Shell')
    for edge in (e0,e1): box(b,-1201,edge,z+1.87,14.1,.20,3.74,'Shell')
    for ea,eb in [(e0,1368.65),(1371.35,e1)]:
        span=eb-ea
        box(b,n1,(ea+eb)/2,z+.47,.18,span,.94,'Shell')
        box(b,n1,(ea+eb)/2,z+1.88,.095,span,1.90,'Glass')
        box(b,n1,(ea+eb)/2,z+3.17,.18,span,.72,'Shell')
        for i in range(6): box(b,n1+.018,ea+span*i/5,z+1.9,.19,.070,1.94,'Trim')
    for e in (1368.58,1371.42):
        box(b,n1,e,z+1.37,.23,.14,2.74,'Trim')
    box(b,n1,1370,z+3.05,.22,2.8,.75,'Trim')
    for side in (-1,1):
        # Roof planes extend beyond the walls, with a standing seam every 65 cm.
        points=[(-1208.8,1370,z+5.22),(-1193.2,1370,z+5.22),
                (-1193.2,1370+side*10.85,z+3.68),(-1208.8,1370+side*10.85,z+3.68)]
        face(b,points if side>0 else points[::-1],'Roof')
        for j in range(24):
            n=-1208.55+j*.65
            rod(b,(n,1370,z+5.24),(n,1370+side*10.85,z+3.70),.022,'Steel',4)
    for n in (n0,n1):
        face(b,[(n,e0,z+3.5),(n,e1,z+3.5),(n,1370,z+5.18)],'Shell')
    box(b,-1192.35,1370,z+3.08,3.3,7.0,.17,'Trim')
    for e in (1366.8,1373.2):
        box(b,-1190.9,e,z+1.48,.14,.14,2.96,'Steel')
    panel(b,-1190.67,1370,z+3.16,6.55,.79,1)
    for row in (1362.4,1363.1,1363.8,1375.2,1375.9,1376.6):
        chair(b,-1204.9,row,z+.044)
    box(b,-1204,1376.9,z+.91,1.2,3.3,.085,'Wood')
    for e in (1375.5,1378.3): box(b,-1204,e,z+.45,.84,.07,.87,'Steel')
    box(b,-1206.0,1364.5,z+.58,1.18,6.0,1.1,'Trim')
    box(b,-1206.0,1364.5,z+1.17,1.34,6.13,.12,'Wood')
    panel(b,-1207.85,1364.5,z+2.30,4.6,1.17,2)
    panel(b,-1207.85,1375.9,z+2.23,3.96,1.22,5)
    # Lounge wall art uses original local lettering; lightweight linear ceiling lights.
    for e in (1364,1376): box(b,-1202,e,z+3.44,4.1,.17,.09,'Lens')
    for e in (1363.3,1376.7):
        box(b,-1193.42,e,z+.48,.48,1.90,.10,'Wood')
        for off in (-.64,.64): box(b,-1193.42,e+off,z+.23,.38,.08,.45,'Steel')
    publish('PilotLounge',b,True,2000)


def concourse(scene,B,publish):
    b=B()
    shape=next(s['outer'] for s in scene['buildings'] if s['id']=='way/1483062493/0')
    ns,es=zip(*shape)
    north,west,east=max(ns)+.63,min(es)-.35,max(es)+.35
    south=north-30.
    center=(north+south)/2
    mid=(west+east)/2
    z=GROUND
    box(b,center,mid,z+3.00,30,east-west,6,'Shell')
    box(b,center,mid,z+6.05,30.6,east-west+.64,.34,'Trim')
    for x in (north,south):
        box(b,x,mid,z+8.95,.11,east-west,5.55,'Glass')
        for h in (6.3,8.6,10.55,11.7): box(b,x,mid,z+h,.25,east-west,.105,'Steel')
        for i in range(81):
            e=west+(east-west)*i/80
            box(b,x,e,z+9,.26,.095,5.6,'Steel')
    for e in (west,east):
        box(b,center,e,z+8.96,30,.12,5.6,'Glass')
        for n in range(0,31,3): box(b,south+n,e,z+9,.11,.29,5.57,'Steel')
    def roof_height(n): return z+11.72+2.51*(1-((n-center)/16.)**2)
    xlo,xhi=south-1.5,north+1.5
    segments=[xlo+i*(xhi-xlo)/12 for i in range(13)]
    for n,m in zip(segments,segments[1:]):
        verts=[(n,west-.85,roof_height(n)),(m,west-.85,roof_height(m)),
               (m,east+.85,roof_height(m)),(n,east+.85,roof_height(n))]
        face(b,verts,'Roof')
        for e in (west-.85,east+.85):
            rod(b,(n,e,roof_height(n)),(m,e,roof_height(m)),.15,'Shell')
    for i in range(25):
        e=west+(east-west)*i/24
        for n,m in zip(segments,segments[1:]):
            rod(b,(n,e,roof_height(n)-.19),(m,e,roof_height(m)-.19),.13,'Shell',6)
        rod(b,(south,e,z+11.62),(north,e,z+11.62),.11,'Steel',6)
        for n in (south+5,center,north-5):
            rod(b,(n,e,z+11.66),(n,e,roof_height(n)-.15),.07,'Steel',6)
    panel(b,north+.17,mid,z+3.37,27,3.64,0)
    for gate in range(8):
        e=west+10.4+(east-west-20.8)*gate/7
        # Enclosed bridges with a glazed section, articulated bellows and lifting bogie.
        box(b,north+2.3,e,z+5.95,4.6,4.25,3.0,'Shell')
        box(b,north+10.25,e,z+5.84,11.6,3.15,2.22,'Glass')
        for height in (4.69,7.05):
            box(b,north+10.25,e,z+height,11.9,3.42,.23,'Roof')
        for i in range(8):
            for y in (e-1.59,e+1.59): box(b,north+4.75+i*1.53,y,z+5.87,.095,.12,2.3,'Steel')
        box(b,north+17,e,z+5.85,2.15,3.37,2.55,'Rubber')
        for i in range(5): box(b,north+16.04+i*.41,e,z+5.85,.11,3.49,2.67,'Steel')
        box(b,north+14.6,e,z+2.62,.53,.59,4.25,'Steel')
        for y in (-.72,.72):
            rod(b,(north+14.6,e+y-.12,z+.42),(north+14.6,e+y+.12,z+.42),.42,'Rubber',12)
        box(b,north+4.5,e,z+7.46,.23,2.87,.97,'Trim')
        panel(b,north+4.63,e,z+7.46,2.77,.92,8+gate)
        for j in range(5): chair(b,north-2.3,e-1.52+j*.72,z+6.22)
        # Service doors and wall lamps visible on foot below the boarding bridges.
        box(b,north+.08,e+4,z+1.23,.16,1.31,2.46,'Trim')
        box(b,north+.167,e+4,z+1.74,.04,.72,.50,'Glass')
        box(b,north+.17,e+4,z+1.03,.042,1.0,.052,'Steel')
        box(b,north+.23,e+4,z+2.76,.26,.54,.16,'Lens')
    publish('ConcourseA',b,True,4800)


def hangars(scene,B,publish):
    b=B()
    buildings={s['id']:s for s in scene['buildings']}
    for i,key in enumerate(('way/43568387/0','way/305700487/0','way/305700490/0')):
        footprint=buildings[key]
        ns,es=zip(*footprint['outer'])
        n0,n1=min(ns)-.25,max(ns)+.27
        e0,e1=min(es),max(es)
        mid=(e0+e1)/2
        z=GROUND
        height=max(6.2,footprint['height_m']+.3)
        box(b,(n0+n1)/2,mid,z+height/2,n1-n0,e1-e0,height,'Shell')
        span=(e1-e0)-2.5
        for j in range(6):
            e=mid-span/2+(j+.5)*span/6
            box(b,n1+.075,e,z+2.4,.15,span/6-.08,4.76,'Roof')
            box(b,n1+.159,e,z+3.42,.075,span/6-.28,.56,'Glass')
            for k in range(4):
                box(b,n1+.158,e-span/12+k*span/24,z+1.54,.047,.058,2.8,'Steel')
        for e in (e0+.25,e1-.25): box(b,n1+.07,e,z+height/2,.23,.23,height,'Trim')
        box(b,n1+.14,mid,z+4.91,.31,span+.41,.23,'Steel')
        panel(b,n1+.15,mid,z+5.61,5.20,1.,20+i)
        nmid=(n0+n1)/2
        for x in (n0-.65,n1+.65):
            pts=[(x,e0-.25,z+height),(x,e1+.25,z+height),(nmid,e1+.25,z+height+1.95),(nmid,e0-.25,z+height+1.95)]
            face(b,pts if x>nmid else pts[::-1],'Roof')
        for e in (e0,e1):
            face(b,[(n0,e,z+height),(n1,e,z+height),(nmid,e,z+height+1.95)],'Shell')
    publish('HangarRow',b,True,3100)


def wheel(b,n,e,z,r):
    rod(b,(n,e-.11,z),(n,e+.11,z),r,'Rubber',14)
    rod(b,(n,e-.12,z),(n,e+.12,z),r*.48,'Steel',10)


def service_cart(b,n,e):
    z=GROUND
    for x in (-.84,.84):
        for y in (-.55,.55): wheel(b,n+x,e+y,z+.24,.24)
    box(b,n,e,z+.53,2.22,1.36,.15,'Steel')
    for x in (-.96,.96):
        for y in (-.58,.58): rod(b,(n+x,e+y,z+.61),(n+x,e+y,z+1.77),.045,'Steel')
    for y in (-.58,.58):
        rod(b,(n-.96,e+y,z+.82),(n+.96,e+y,z+.82),.043,'Steel')
    box(b,n,e,z+1.80,2.19,1.43,.11,'Shell')
    rod(b,(n-1.18,e,z+.4),(n-1.64,e,z+.3),.038,'Steel')
    for x,y,h,material in [(-.55,.14,.46,'Trim'),(.12,-.12,.41,'Orange'),(.70,.04,.49,'Cloth')]:
        box(b,n+x,e+y,z+.64+h/2,.56,.67,h,material)
        rod(b,(n+x-.12,e+y,z+.65+h),(n+x+.12,e+y,z+.65+h),.027,'Rubber')


def tractor(b,n,e):
    z=GROUND
    for x in (-.92,.91):
        for y in (-.68,.68): wheel(b,n+x,e+y,z+.34,.34)
    box(b,n,e,z+.54,2.78,1.46,.35,'Yellow')
    box(b,n+.73,e,z+.91,1.24,1.38,.40,'Shell')
    chair(b,n-.59,e,z+.45)
    rod(b,(n-.02,e,z+.79),(n+.13,e,z+1.21),.043,'Steel')
    rod(b,(n+.13,e,z+1.21),(n+.14,e,z+1.25),.19,'Rubber',10)
    for y in (-.50,.50): box(b,n+1.37,e+y,z+.92,.035,.245,.18,'Lens')
    panel(b,n+1.37,e,z+.64,.93,.30,23)
    for x in (-1.08,.31):
        for y in (-.61,.61): rod(b,(n+x,e+y,z+.77),(n+x,e+y,z+2.05),.038,'Steel')
    box(b,n-.38,e,z+2.08,1.62,1.54,.09,'Shell')


def apron_props(B,publish):
    b=B()
    z=GROUND
    for n,e in [(-1182,1475),(-1183,1547),(-1194,1610)]:
        tractor(b,n,e)
        for x in (3.25,5.99): service_cart(b,n-x,e)
    for n,e in [(-1184,1483),(-1187,1552)]:
        for i in range(8):
            box(b,n+i*.275,e,z+.19+i*.19,.30,1.02,.10,'Roof')
        for side in (-.51,.51):
            rod(b,(n,e+side,z+.96),(n+1.97,e+side,z+2.33),.035,'Yellow')
            rod(b,(n,e+side,z+.09),(n+1.97,e+side,z+1.48),.075,'Steel')
            for i in (0,3,7): rod(b,(n+i*.275,e+side,z+.18+i*.19),(n+i*.275,e+side,z+.97+i*.19),.031,'Steel')
            wheel(b,n+.1,e+side,z+.18,.18)
            wheel(b,n+2.05,e+side,z+.18,.18)
            rod(b,(n+2.05,e+side,z+.2),(n+2.05,e+side,z+1.53),.055,'Steel')
    for n,e in [(-1169,1351),(-1164,1340),(-1184,1437),(-1186,1463),(-1188,1465),(-1190,1467),(-1192,1469)]:
        box(b,n,e,z+.035,.31,.31,.07,'Rubber')
        rod(b,(n,e,z+.069),(n,e,z+.48),.13,'Orange',9,.026)
        rod(b,(n,e,z+.29),(n,e,z+.35),.076,'White',9,.061)
    for n,e in [(-1185,1356),(-1192,1409)]:
        box(b,n,e,z+.45,.17,.17,.90,'Steel')
        box(b,n,e,z+1.35,.17,1.58,.73,'Trim')
        panel(b,n+.091,e,z+1.35,1.51,.67,6 if e>1400 else 1)
    # Tapered windsock with its boom and open inlet just off the GA ramp.
    n,e=-1101,1316
    rod(b,(n,e,z),(n,e,z+.27),.50,'Concrete',12)
    rod(b,(n,e,z+.20),(n,e,z+6.0),.092,'Steel',12,.052)
    for i in range(6):
        def ring(j):
            t=j/6;r=.48-.33*t
            return [(n+math.cos(a*math.tau/12)*r,e+t*3.05,z+5.88-t*t*.88+math.sin(a*math.tau/12)*r) for a in range(12)]
        p,q=ring(i),ring(i+1)
        for k in range(12): face(b,[p[k],p[(k+1)%12],q[(k+1)%12],q[k]],'Orange' if i%2==0 else 'White')
    publish('RampEquipment',b,True,1750)


def parked_aircraft(B,publish):
    """A tied-down light high-wing piston aircraft. Nose points towards the runway."""
    b=B();n,e,z=-1154.,1346.,GROUND
    stations=[(-4.35,.09,.15,1.53),(-2.75,.28,.34,1.53),(-1.25,.54,.67,1.55),
              (-.32,.69,.81,1.57),(.75,.67,.76,1.57),(1.48,.58,.48,1.51),(2.20,.49,.42,1.49),(2.43,.30,.24,1.51)]
    def ring(st):
        x,w,h,cz=st
        return [(n+x,e+w*math.cos(a*math.tau/16),z+cz+h*math.sin(a*math.tau/16)) for a in range(16)]
    for i,(a,c) in enumerate(zip(stations,stations[1:])):
        p,q=ring(a),ring(c)
        for k in range(16):
            mat='Shell'
            if k in (0,7,8,15): mat='Trim'
            if 2<=i<=4 and 1<=k<=6: mat='Glass'
            face(b,[p[k],p[(k+1)%16],q[(k+1)%16],q[k]],mat)
    face(b,ring(stations[-1]),'Shell')
    def fin(root,tip,width,mat):
        for upper in (False,True):
            dz=.045 if upper else -.045
            pts=[(n+x,e+y,z+h+dz) for x,y,h in [root,tip,(tip[0]-width*.56,tip[1],tip[2]),(root[0]-width,root[1],root[2])]]
            face(b,pts if upper else pts[::-1],mat)
        for i in (0,1):
            x1,y1,h1=root;x2,y2,h2=tip
            if i:x1-=width;x2-=width*.56
            face(b,[(n+x1,e+y1,z+h1-.045),(n+x2,e+y2,z+h2-.045),
                    (n+x2,e+y2,z+h2+.045),(n+x1,e+y1,z+h1+.045)],mat)
    for side in (-1,1):
        fin((.94,side*.24,2.33),(.28,side*5.27,2.49),1.73,'Shell')
        fin((-2.90,side*.08,1.57),(-3.42,side*1.83,1.60),1.02,'Trim')
        rod(b,(n+.25,e+side*.45,z+.99),(n+.14,e+side*3.0,z+2.40),.047,'Steel')
        rod(b,(n-.25,e+side*.47,z+.96),(n-.47,e+side*1.18,z+.35),.075,'Shell')
        wheel(b,n-.47,e+side*1.2,z+.30,.30)
        # Authentic tie-down lines underline that this aircraft is parked.
        rod(b,(n-.12,e+side*3.6,z+2.40),(n-.62,e+side*4.40,z+.035),.019,'Cloth',5)
    for y in (-.047,.047):
        face(b,[(n-4.21,e+y,z+1.55),(n-3.96,e+y,z+3.07),(n-3.53,e+y,z+3.15),(n-2.83,e+y,z+1.60)],'Trim')
    rod(b,(n+1.71,e,z+1.15),(n+1.78,e,z+.23),.07,'Steel')
    wheel(b,n+1.78,e,z+.23,.23)
    rod(b,(n+2.43,e,z+1.51),(n+2.61,e,z+1.51),.18,'Steel',12,.045)
    for side in (-1,1):
        rod(b,(n+2.47,e,z+1.51),(n+2.47,e+side*.51,z+1.51+side*.76),.083,'Rubber',6,.046)
    publish('ParkedIslander',b,True,1900)


def build(scene,triangles,B,export):
    data=layout(scene)
    def publish(label,b,collidable,cull):
        # Local origins maintain sub-centimetre paint/trim detail on FBX import.
        origin=tuple(round((min(v[k] for v in b.vertices)+max(v[k] for v in b.vertices))/2) if k<2 else GROUND for k in range(3))
        b.vertices=[tuple(v[k]-origin[k] for k in range(3)) for v in b.vertices]
        export('EYW_'+label,b,origin,collision=collidable,role='airport',metadata={'cull_distance_m':cull})
    airfield(data,triangles,B,publish)
    lounge(B,publish)
    concourse(scene,B,publish)
    hangars(scene,B,publish)
    apron_props(B,publish)
    parked_aircraft(B,publish)
    return {'layout':data}
