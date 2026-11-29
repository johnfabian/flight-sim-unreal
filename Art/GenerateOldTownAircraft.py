"""Author the Sandpiper 27 in metres, forward +X, starboard +Y, up +Z."""
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys

import bmesh
import bpy
from mathutils import Matrix,Vector


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from OldTownAircraftMarkings import REGIONS

FOLDER = ROOT/'Art/OldTownAircraft'
OUT = FOLDER/'Exports'
TAU = math.tau
CREAM=(.72,.70,.60); WHITE=(.84,.83,.75); NAVY=(.018,.052,.078); TEAL=(.038,.33,.34)
GOLD=(.72,.38,.089); ALLOY=(.46,.51,.51); DARK=(.033,.044,.045); TIRE=(.019,.023,.024)
GASKET=(.013,.018,.019); PANEL=(.123,.142,.13); FABRIC=(.18,.135,.094)
PAINT='SP_Enamel'; METAL='SP_Alloy'; MATTE='SP_Trim'; PRINT='SP_Markings'; CLEAR='Glass'
MATERIALS={PAINT:(.32,.18),METAL:(.29,.78),MATTE:(.69,.08),PRINT:(.53,0),CLEAR:(.11,0)}


class Part:
    def __init__(self,name,pivot=(0,0,0)):
        self.name=name
        self.pivot=Vector(pivot)
        self.verts=[]; self.lookup={}; self.faces=[]; self.surfaces=[]

    def face(self,points,material,tint,normal=None,smooth=False,uv=None):
        points=[Vector(p) for p in points]
        # Some rounded caps terminate at a single vertex.
        ring=[]
        for i,p in enumerate(points):
            if (p-points[i-1]).length>.000001:
                ring.append(i)
        if len(ring)<3:return
        points=[points[i] for i in ring]
        if uv:uv=[uv[i] for i in ring]
        cross=(points[1]-points[0]).cross(points[2]-points[0])
        if cross.length<.000000003:return
        if normal is not None and cross.dot(Vector(normal))<0:
            points.reverse()
            if uv:uv.reverse()
        if not uv:
            axis=max(range(3),key=lambda i:abs(cross[i]))
            a,b=((1,2),(0,2),(0,1))[axis]
            uv=[(p[a],p[b]) for p in points]
        indices=[]
        for p in points:
            k=tuple(round(x,6) for x in p)
            if k not in self.lookup:
                self.lookup[k]=len(self.verts); self.verts.append(tuple(p-self.pivot))
            indices.append(self.lookup[k])
        if len(set(indices))!=len(indices):return
        self.faces.append(indices)
        self.surfaces.append((material,tint,smooth,uv))

    def box(self,center,size,material,tint):
        c=Vector(center)
        corners=[c+Vector((sx*size[0]/2,sy*size[1]/2,sz*size[2]/2)) for sx,sy,sz in
                 [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
        for ids in ((0,1,2,3),(4,5,6,7),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):
            vs=[corners[i] for i in ids]
            self.face(vs,material,tint,sum(vs,Vector())/4-c)

    def shaft(self,a,b,ra,rb,material,tint,n=16):
        a,b=Vector(a),Vector(b); axis=(b-a).normalized()
        seed=Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,1,0))
        u=axis.cross(seed).normalized(); v=axis.cross(u)
        dirs=[u*math.cos(TAU*i/n)+v*math.sin(TAU*i/n) for i in range(n)]
        p=[a+d*ra for d in dirs]; q=[b+d*rb for d in dirs]
        for j in range(n):
            k=(j+1)%n
            self.face([p[j],p[k],q[k],q[j]],material,tint,dirs[j]+dirs[k],True)
        self.face(p,material,tint,-axis); self.face(q,material,tint,axis)

    def photograph(self,name,point,normal,cols=1,rows=1):
        l,t,r,b=REGIONS[name]
        uv=lambda u,v:((l+u*(r-l))/1024,1-(b+v*(t-b))/1024)
        for i in range(cols):
            for j in range(rows):
                plane=[(i/cols,j/rows),((i+1)/cols,j/rows),((i+1)/cols,(j+1)/rows),(i/cols,(j+1)/rows)]
                self.face([point(u,v) for u,v in plane],PRINT,WHITE,normal,False,[uv(u,v) for u,v in plane])

    def export(self,mats):
        name=self.name
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts,[],self.faces); mesh.update()
        slots=list(dict.fromkeys(s[0] for s in self.surfaces))
        for slot in slots:mesh.materials.append(mats[slot])
        colors=mesh.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='CORNER')
        uv=mesh.uv_layers.new(name='UVMap')
        for f,(mat,tint,smooth,coords) in zip(mesh.polygons,self.surfaces):
            f.material_index=slots.index(mat); f.use_smooth=smooth
            for j,(u,v) in zip(f.loop_indices,coords):
                uv.data[j].uv=(u,v); colors.data[j].color=(*tint,1)
        ob=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(ob)
        ob.location=self.pivot
        bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob
        edit=mesh.copy(); ob.data=edit; ob.location=(0,0,0)
        edit.transform(Matrix.Diagonal((1,-1,1,1)))
        bm=bmesh.new(); bm.from_mesh(edit); bmesh.ops.reverse_faces(bm,faces=bm.faces); bm.to_mesh(edit); bm.free()
        edit.calc_loop_triangles()
        triangles=len(edit.loop_triangles)
        path=OUT/(name+'.fbx')
        bpy.ops.export_scene.fbx(filepath=str(path),use_selection=True,object_types={'MESH'},apply_unit_scale=True,
            apply_scale_options='FBX_SCALE_UNITS',axis_forward='X',axis_up='Z',bake_space_transform=True,
            mesh_smooth_type='FACE',bake_anim=False)
        ob.data=mesh; bpy.data.meshes.remove(edit); ob.location=self.pivot
        return dict(name=name,materials=slots,pivot=list(self.pivot),triangles=triangles,
                    bounds=[[func(p[i] for p in self.verts) for i in range(3)] for func in (min,max)],
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def interp(x,rows):
    if x<=rows[0][0]:return rows[0][1:]
    for a,b in zip(rows,rows[1:]):
        if x<=b[0]:
            t=(x-a[0])/(b[0]-a[0])
            return tuple(u+(v-u)*t for u,v in zip(a[1:],b[1:]))
    return rows[-1][1:]


# Cross-sections are width, keel and upper sill/cowling. The cabin is open above its belt.
STATIONS=[(-3.68,.045,.19,.36),(-3.40,.135,.105,.445),(-2.95,.20,.01,.51),
          (-2.38,.30,-.13,.60),(-1.77,.405,-.28,.65),(-1.31,.49,-.42,.63),
          (-1.08,.52,-.505,.60),(-.75,.56,-.55,.58),(-.24,.585,-.58,.575),
          (.48,.585,-.565,.565),(1.02,.546,-.51,.54),(1.38,.521,-.46,.47),
          (1.57,.516,-.45,.455),(1.91,.509,-.426,.435),(2.31,.48,-.36,.389),
          (2.57,.447,-.303,.35),(2.76,.409,-.245,.32),(2.83,.364,-.196,.28)]


def side_y(x,z):
    ry,lo,hi=interp(x,STATIONS)
    t=max(-1,min(1,(2*z-lo-hi)/(hi-lo)))
    return ry*max(0.,1-abs(t)**2.25)**(1/2.25)


def skin(p):
    xs=sorted({round(x,5) for a,b in zip(STATIONS,STATIONS[1:]) for x in
               (a[0],*(a[0]+(b[0]-a[0])*j/4 for j in range(1,4)),b[0])}|{-1.31,1.38})
    rows=[]
    for x in xs:
        ry,lo,hi=interp(x,STATIONS)
        t=(x+3.68)/6.51
        seam=.31+.34*(1-t)**2+.045*math.sin(t*TAU)
        upper=seam+.095
        levels=[seam*i/9 for i in range(10)]+[seam+.023,seam+.071,upper]+[upper+(1-upper)*i/13 for i in range(1,14)]
        rows.append([(lo+(hi-lo)*u,side_y(x,lo+(hi-lo)*u)) for u in levels])
    for i,(x,xx) in enumerate(zip(xs,xs[1:])):
        for s in (-1,1):
            for j in range(len(rows[i])-1):
                if x>=-1.31 and xx<=1.38 and j>=18:continue
                z,y=rows[i][j]; zz,yy=rows[i][j+1]; w,h=rows[i+1][j]; ww,hh=rows[i+1][j+1]
                tint=NAVY if j<9 else GOLD if j==9 else TEAL if j==10 else CREAM
                p.face([(x,s*y,z),(xx,s*h,w),(xx,s*hh,ww),(x,s*yy,zz)],PAINT,tint,(0,s,0),True)
    for i,normal in ((0,(-1,0,0)),(-1,(1,0,0))):
        x=xs[i]; section=[(x,y,z) for z,y in rows[i]]+[(x,-y,z) for z,y in reversed(rows[i])]
        p.face(section,PAINT,CREAM,normal)


def side_strip(p,x0,x1,top,height,s,tint):
    for i in range(15):
        points=[]
        for t,dz in [(i/15,0),((i+1)/15,0),((i+1)/15,height),(i/15,height)]:
            x=x0+(x1-x0)*t; z=top+dz
            points.append((x,s*(side_y(x,z)+.0035),z))
        p.face(points,MATTE,tint,(0,s,0))


def ellipse_x(p,xc,yc,zc,outer,inner,depth):
    rings=[]
    for x,rr,zz in [(xc-.009,*outer),(xc+.014,*outer),(xc+.018,*inner),(xc-.002,inner[0]*.91,inner[1]*.86)]:
        rings.append([(x,yc+rr*math.cos(TAU*j/32),zc+zz*math.sin(TAU*j/32)) for j in range(32)])
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        for j in range(32):
            k=(j+1)%32
            p.face([a[j],a[k],b[k],b[j]],PAINT,CREAM if i<2 else DARK,(1,0,0),True)
    p.face(rings[-1],MATTE,GASKET,(1,0,0))


def wheel(p,c,r,width):
    x,y,z=c
    sections=[(-.73,.41),(-.89,.59),(-1.,.78),(-.84,.94),(-.60,.989),(-.43,1),(-.38,.984),
              (-.31,1),(-.08,1),(-.045,.982),(.02,1),(.31,1),(.37,.984),(.43,1),
              (.60,.989),(.84,.94),(1,.78),(.89,.59),(.73,.41)]
    rings=[[(x+r*rr*math.cos(TAU*j/48),y+w*width/2,z+r*rr*math.sin(TAU*j/48)) for j in range(48)] for w,rr in sections]
    for i,(a,b) in enumerate(zip(rings,rings[1:])):
        for j in range(48):
            k=(j+1)%48
            q=[a[j],a[k],b[k],b[j]]
            norm=Vector(q[0])-Vector(c)
            if i<2:norm=Vector((0,-1,0))
            if i>len(rings)-4:norm=Vector((0,1,0))
            p.face(q,MATTE,TIRE,norm,True)
    p.shaft((x,y-width*.417,z),(x,y+width*.417,z),r*.45,r*.45,METAL,ALLOY,32)
    for s in (-1,1):
        side=y+s*width*.43
        p.shaft((x,side,z),(x,side+s*.012,z),r*.17,r*.135,METAL,(.29,.31,.30))
        for j in range(5):
            dx=r*.28*math.cos(TAU*j/5); dz=r*.28*math.sin(TAU*j/5)
            p.shaft((x+dx,side,z+dz),(x+dx,side+s*.006,z+dz),r*.046,r*.046,METAL,DARK,6)


def wing_x(y):
    return interp(abs(y),[(0,.89,-.81),(1.15,.89,-.81),(2.47,.86,-.78),(4.83,.73,-.63),
                          (5.18,.69,-.55),(5.40,.57,-.36),(5.50,.38,-.13)])


def wing_point(x,y,upper):
    front,back=wing_x(y); chord=front-back; t=max(0,min(1,(front-x)/chord))
    half=5*.125*(.2969*math.sqrt(t)-.126*t-.3516*t*t+.2843*t**3-.1036*t**4)
    return (x,y,1.36+.023*abs(y)+chord*(.023*math.sin(math.pi*t)+(half if upper else -half)))


def foil(surface,ys,x_range,shade,paint=PAINT):
    for y0,y1 in zip(ys,ys[1:]):
        for top in (False,True):
            for i in range(20):
                pts=[]
                for y,j in ((y0,i),(y1,i),(y1,i+1),(y0,i+1)):
                    lead,trail=x_range(y); t=(1-math.cos(j*math.pi/20))/2
                    pts.append(wing_point(lead+(trail-lead)*t,y,top))
                surface.face(pts,paint,shade((y0+y1)/2,i), (0,0,1 if top else -1),True)
        for e in (0,1):
            xs=[x_range(y)[e] for y in (y0,y1)]
            surface.face([wing_point(xs[j],y,up) for j,y,up in [(0,y0,False),(1,y1,False),(1,y1,True),(0,y0,True)]],
                         paint,shade((y0+y1)/2,10),(1 if e==0 else -1,0,0))
    for end in (0,-1):
        y=ys[end]; a,b=x_range(y)
        xs=[a+(b-a)*(1-math.cos(j*math.pi/20))/2 for j in range(21)]
        surface.face([wing_point(x,y,True) for x in xs]+[wing_point(x,y,False) for x in reversed(xs)],paint,CREAM,
                     (0,1 if y>0 and end==-1 or y<=0 and end==0 else -1,0))


def wings():
    result=[]
    for s,side in ((-1,'Left'),(1,'Right')):
        p=Part('Wing'+side)
        shade=lambda y,j: NAVY if abs(y)>5.09 else TEAL if abs(y)>4.93 else GOLD if abs(y)>4.885 else CREAM
        for early,late,aft in [(0,2.45,False),(2.45,4.85,True),(4.85,5.5,False)]:
            spans=sorted({early,late}|{v for v in [1.15,2.47,4.83,4.885,4.93,5.09,5.18,5.40] if early<v<late})
            foil(p,[s*y for y in spans],lambda y:(wing_x(y)[0],-.417 if aft else wing_x(y)[1]),shade)
        y=s*1.12
        z=wing_point(.32,y,True)[2]
        p.shaft((.32,y,z),(.32,y,z+.004),.091,.091,METAL,(.32,.34,.32),28)
        p.box((.32,y,z+.007),(.086,.016,.007),MATTE,DARK)
        y=s*5.49; z=1.49
        p.shaft((.22,y-s*.035,z),(.22,y+s*.016,z),.056,.041,METAL,(.22,.245,.22),20)
        p.shaft((.22,y+s*.014,z),(.22,y+s*.058,z),.041,.025,PAINT,
                (.75,.022,.012) if s<0 else (.015,.55,.16),20)
        if s>0:
            def registration(u,v):
                xx=-.31+.52*v; yy=1.75+2.12*u
                a,b,c=wing_point(xx,yy,True); return a,b,c+.003
            p.photograph('registration',registration,(0,0,1),12,8)
        else:
            p.shaft((.08,s*2.03,1.39),(.09,s*2.03,1.19),.026,.015,METAL,ALLOY)
            p.shaft((.09,s*2.03,1.19),(.44,s*2.03,1.19),.015,.012,METAL,ALLOY)
        result.append(p)
        a=Part('Aileron'+side,(-.42,s*3.65,1.44))
        foil(a,[s*v for v in (2.47,3.18,4.,4.83)],lambda y:(-.435,wing_x(y)[1]),shade)
        result.append(a)
    return result


def tail_plane(p,name,sections,axis,thickness,shade):
    """Rounded fixed or hinge-mounted aerofoil. Section coordinates are leading/trailing X."""
    rings=[]
    for span,front,back in sections:
        coords=[]
        for j in range(32):
            a=TAU*j/32
            x=(front+back)/2+(front-back)*math.cos(a)/2
            h=math.sin(a)*thickness*(.87+.13*math.cos(a))
            coords.append((x,span,.26+h) if axis=='y' else (x,h,span))
        rings.append(coords)
    for i,(r,q) in enumerate(zip(rings,rings[1:])):
        color=shade((sections[i][0]+sections[i+1][0])/2)
        for j in range(32):
            k=(j+1)%32; a=TAU*(j+.5)/32
            n=(math.cos(a),0,math.sin(a)) if axis=='y' else (math.cos(a),math.sin(a),0)
            p.face([r[j],q[j],q[k],r[k]],PAINT,color,n,True)
    sign=1 if sections[-1][0]>sections[0][0] else -1
    for i,s in [(0,-sign),(-1,sign)]:
        p.face(rings[i],PAINT,shade(sections[i][0]),(0,s,0) if axis=='y' else (0,0,s))


def tail(body):
    items=[]
    for s,side in ((-1,'Left'),(1,'Right')):
        color=lambda y: NAVY if abs(y)>1.52 else TEAL if abs(y)>1.44 else CREAM
        tail_plane(body,'stabilizer',[(s*x,a,b) for x,a,b in [(0,-2.23,-3.25),(.16,-2.25,-3.13),
            (1.44,-2.68,-3.13),(1.52,-2.75,-3.13),(1.59,-2.83,-3.13),(1.65,-2.96,-3.105)]],'y',.062,color)
        e=Part('Elevator'+side,(-3.14,s*.83,.27))
        tail_plane(e,'elevator',[(s*.16,-3.148,-3.54),(s*1.44,-3.148,-3.46),
                  (s*1.52,-3.148,-3.43),(s*1.59,-3.148,-3.36)],'y',.029,color)
        items.append(e)
    tail_plane(body,'fin',[(.30,-2.21,-3.46),(.46,-2.36,-3.44),(.64,-2.64,-3.433),
        (1.16,-2.89,-3.427),(1.31,-2.97,-3.423),(1.38,-3.0,-3.423),
        (1.62,-3.115,-3.423),(1.72,-3.22,-3.42)],'z',.064,
        lambda z:NAVY if z>1.38 else TEAL if z>.65 else CREAM)
    rudder=Part('Rudder',(-3.42,0,.98))
    tail_plane(rudder,'rudder',[(.44,-3.446,-3.735),(.64,-3.446,-3.72),(1.33,-3.44,-3.70),
               (1.39,-3.44,-3.70),(1.62,-3.44,-3.68),(1.71,-3.44,-3.59)],'z',.028,
               lambda z:NAVY if z>1.38 else TEAL if z>.65 else CREAM)
    for s in (-1,1):
        def seal(u,v):
            x=-3.20+(u-.5)*s*.37; z=.83+v*.37
            front,back=interp(z,[(.64,-2.64,-3.433),(1.16,-2.89,-3.427),(1.31,-2.97,-3.423)])
            c=(2*x-front-back)/(front-back)
            yy=.064*math.sqrt(max(0,1-c*c))*(.87+.13*c)
            return x,s*(yy+.003),z
        body.photograph('crest',seal,(0,s,0),12,8)
    return items+[rudder]


def cabin_shell(body,glass):
    def pillar(a,b,r=.029):
        body.shaft(a,b,r,r,PAINT,CREAM)
    for s in (-1,1):
        rear=(-1.30,s*.491,.34); rt=(-.76,s*.475,1.195)
        ft=(.79,s*.465,1.21); front=(1.38,s*.49,.343)
        lower=[(-1.31,s*.488,.23),(-.75,s*.561,.18),(-.24,s*.585,.18),
               (.48,s*.584,.18),(1.02,s*.541,.19),(1.38,s*.509,.23)]
        upper=[(-1.30,s*.491,.34),(-.75,s*.565,.345),(-.24,s*.588,.35),
               (.48,s*.587,.35),(1.02,s*.54,.35),front]
        for i in range(len(lower)-1):
            body.face([lower[i],lower[i+1],upper[i+1],upper[i]],PAINT,CREAM,(0,s,0))
            # Dark padded interior sill remains below the tour and manual eyeline.
            body.shaft(upper[i],upper[i+1],.016,.016,MATTE,GASKET,12)
        pillar(rear,rt,.043); pillar(rt,ft,.043); pillar(ft,front,.039)
        for x in (-.46,.56):
            y=.54 if x<0 else .53
            top=(x+.035,s*.47,1.205); base=(x,s*(.577 if x<0 else .58),.352)
            if x<0:pillar(base,top,.029)
        # Thin luminous glass surfaces terminate at their dark weather seals.
        glass.face([rear,front,ft,rt],CLEAR,WHITE,(0,s,0))
        for a,b in ((rear,rt),(ft,front)):
            u=Vector(a); v=Vector(b); u.y-=s*.021; v.y-=s*.021
            body.shaft(u,v,.026,.026,MATTE,DARK,12)
        # Triangular molded shoulder blends the sloped rear window into the tail.
        body.face([(-2.16,s*.12,.575),(-1.31,s*.484,.31),rear,rt,(-.86,s*.22,1.17)],
                  PAINT,CREAM,(0,s,.5))
        # Recessed door seam follows the skinned body, rather than floating on an X/Y box.
        for x,z0,z1 in [(-.47,-.29,.345),(.92,-.285,.345)]:
            for j in range(8):
                z=z0+(z1-z0)*j/8; zz=z0+(z1-z0)*(j+1)/8
                body.shaft((x,s*(side_y(x,z)+.002),z),(x,s*(side_y(x,zz)+.002),zz),.0035,.0035,MATTE,DARK,6)
        side_strip(body,-.47,.92,-.287,.006,s,DARK)
        body.shaft((-.35,s*.584,.275),(-.18,s*.584,.275),.013,.017,METAL,ALLOY)
        # Flush registration follows the curved aft section, with no billboard gap.
        def reg(u,v):
            x=-1.97+(u-.5)*s*.71; z=.32+.178*v
            return x,s*(side_y(x,z)+.004),z
        body.photograph('registration',reg,(0,s,0),14,8)
        def title(u,v):
            x=1.93+(u-.5)*s*.65; z=.14+v*.085
            return x,s*(side_y(x,z)+.0038),z
        body.photograph('fleet',title,(0,s,0),12,4)
        # Shoulder struts have an oval section and cast a thin shadow across the wing.
        for a,b in [((-.04,s*.465,-.27),(.12,s*3.22,1.40))]:
            a,b=Vector(a),Vector(b)
            span=(b-a).normalized(); normal=span.cross(Vector((1,0,0))).normalized()
            rings=[]
            for end,sc in [(a,.8),(a.lerp(b,.12),1.),(a.lerp(b,.88),1.),(b,.76)]:
                rings.append([end+Vector((math.cos(TAU*j/18)*.076*sc,0,0))+
                              normal*(math.sin(TAU*j/18)*.020*sc) for j in range(18)])
            for r,q in zip(rings,rings[1:]):
                c=sum(r,Vector())/len(r)
                for j in range(18):
                    k=(j+1)%18
                    body.face([r[j],r[k],q[k],q[j]],PAINT,CREAM,(r[j]+r[k])/2-c,True)
        # Tapered steel spring leg and independent disk/wheel hardware.
        body.shaft((.12,s*.43,-.31),(-.11,s*1.035,-1.08),.069,.029,METAL,ALLOY,14)
        body.shaft((-.11,s*1.00,-1.10),(-.11,s*1.15,-1.10),.05,.038,METAL,DARK)
        wheel(body,(-.11,s*1.14,-1.10),.261,.195)
        body.box((-.205,s*1.05,-1.135),(.092,.049,.103),METAL,DARK)
        body.shaft((1.90,s*.25,-.29),(1.84,s*.369,-.455),.052,.044,METAL,(.18,.13,.094))
        # Rear scoops and piano-hinge covers are clearly separated at cowling scale.
        for i in range(4):
            x=1.41+.078*i
            z=-.102
            body.shaft((x,s*(side_y(x,z)+.005),z),(x+.033,s*(side_y(x+.033,z+.11)+.005),z+.11),
                       .012,.010,MATTE,GASKET,10)
    for x,y,z,w in [(-.76,.475,1.195,.043),(.79,.465,1.21,.041)]:
        pillar((x,-y,z),(x,y,z),w)
    # Gently crowned molded headliner and roof.
    for j in range(8):
        y=-.49+j*.1225; yy=y+.1225
        top=lambda v:1.255+.05*(1-(v/.49)**2)
        body.face([(-.78,y,top(y)),(.80,y,top(y)),(.80,yy,top(yy)),(-.78,yy,top(yy))],PAINT,CREAM,(0,0,1),True)
    glass.face([(1.38,-.49,.344),(1.455,0,.382),(.824,0,1.232),(.79,-.465,1.21)],CLEAR,WHITE,(1,-.1,.5))
    glass.face([(1.455,0,.382),(1.38,.49,.344),(.79,.465,1.21),(.824,0,1.232)],CLEAR,WHITE,(1,.1,.5))
    body.face([(-2.16,-.12,.575),(-2.16,.12,.575),(-.76,.474,1.18),(-.76,-.474,1.18)],PAINT,CREAM,(-.6,0,.75))
    # A fork straddles the nose wheel. Chromed sliding piston, charcoal scissors and nuts.
    body.shaft((1.98,0,-.31),(2.075,0,-.76),.064,.060,PAINT,CREAM)
    body.shaft((2.075,0,-.73),(2.10,0,-.96),.041,.041,METAL,ALLOY)
    for s in (-1,1):
        body.shaft((2.085,s*.015,-.88),(2.085,s*.10,-.976),.032,.026,METAL,DARK)
        body.shaft((2.085,s*.10,-.976),(2.035,s*.10,-1.155),.026,.020,METAL,ALLOY)
    wheel(body,(2.035,0,-1.155),.204,.145)
    for s in (-1,1):
        ellipse_x(body,2.845,s*.245,.093,(.114,.079),(.090,.054),.026)
    body.shaft((2.83,0,.06),(2.99,0,.06),.106,.13,METAL,DARK,40)
    body.shaft((-.58,.16,1.278),(-.73,.16,1.56),.028,.007,MATTE,DARK,12)


def propeller():
    pivot=(2.97,0,.06); p=Part('Propeller',pivot)
    for a,b,r,rr in [(2.89,2.94,.18,.188),(2.94,3.06,.188,.167),(3.06,3.15,.167,.123),
                      (3.15,3.21,.123,.068),(3.21,3.23,.068,.014)]:
        p.shaft((a,0,.06),(b,0,.06),r,rr,METAL,ALLOY,40)
    for s in (-1,1):
        rings=[]
        for rad,chord,sweep,twist in [(.12,.082,0,.59),(.22,.128,.004,.51),(.44,.144,.018,.31),
              (.71,.12,.046,.21),(.88,.087,.079,.15),(.925,.077,.088,.143),
              (.951,.069,.094,.13),(1.015,.043,.108,.115),(1.04,.008,.108,.11)]:
            row=[]
            for i in range(12):
                a=TAU*i/12; along=chord*math.cos(a)/2; half=.008*math.sin(a)
                row.append((2.96+along*math.sin(twist)+half,s*rad,.06+s*(sweep+along*math.cos(twist))))
            rings.append(row)
        for j,(a,b) in enumerate(zip(rings,rings[1:])):
            col=WHITE if j in (4,6) else GOLD if j>=7 else DARK
            for k in range(12):
                n=(k+1)%12
                p.face([a[k],b[k],b[n],a[n]],PAINT,col,
                       Vector(a[k])-sum((Vector(v) for v in a),Vector())/12,True)
        p.face(rings[-1],PAINT,GOLD,(0,s,0))
    return p


def cushion(p,c,size,chamfer,tint):
    """Upholstered rounded rectangle in the seat's horizontal plane."""
    cx,cy,cz=c; dx,dy,dz=[a/2 for a in size]; rings=[]
    for amt,z in [(.81,-1.),(.97,-.78),(1.,-.45),(1.,.43),(.97,.77),(.83,1.)]:
        seg=[]
        for sx,sy,angle in [(1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)]:
            for j in range(5):
                a=math.radians(angle+j*22.5)
                seg.append((cx+amt*(sx*(dx-chamfer)+chamfer*math.cos(a)),
                            cy+amt*(sy*(dy-chamfer)+chamfer*math.sin(a)),cz+z*dz))
        rings.append(seg)
    for r,q in zip(rings,rings[1:]):
        for j in range(20):
            k=(j+1)%20
            p.face([r[j],r[k],q[k],q[j]],MATTE,tint,Vector(r[j])-Vector(c),True)
    p.face(rings[0],MATTE,tint,(0,0,-1)); p.face(rings[-1],MATTE,tint,(0,0,1))


def panel_patch(p,name,x,y,z,width,height):
    p.photograph(name,lambda u,v:(x,y+(u-.5)*width,z+(v-.5)*height),(-1,0,0))


def cockpit():
    p=Part('Cockpit')
    p.box((.04,0,-.318),(2.09,.915,.069),MATTE,(.079,.079,.073))
    # Recess the surround behind the six proven live faces and moving needles.
    outline=[(-.52,.18),(-.49,.11),(.46,.11),(.51,.19),(.51,.55),(.47,.638),
             (.37,.682),(-.31,.69),(-.46,.666),(-.515,.607)]
    xs=[1.012,1.227]
    panelrows=[[(x,y,z) for y,z in outline] for x in xs]
    for i in range(len(outline)):
        k=(i+1)%len(outline)
        quad=[panelrows[0][i],panelrows[1][i],panelrows[1][k],panelrows[0][k]]
        p.face(quad,MATTE,DARK,(0,outline[i][0],outline[i][1]-.4))
    p.face(panelrows[0],MATTE,PANEL,(-1,0,0))
    p.face(panelrows[1],MATTE,DARK,(1,0,0))
    # Molded charcoal glare shield, rounded front lip, side vents.
    outline=[(-.527,.575),(-.491,.655),(-.365,.700),(-.215,.711),(.19,.708),(.37,.687),(.47,.657),(.525,.582)]
    for (a,z),(b,w) in zip(outline,outline[1:]):
        p.face([(.953,a,z),(.953,b,w),(1.348,b,w-.095),(1.348,a,z-.095)],MATTE,(.040,.047,.044),(0,0,1),True)
        p.shaft((.953,a,z),(.953,b,w),.011,.011,MATTE,(.065,.072,.066),12)
    # Chart screen, radio stack, pushbuttons, switch strip, cabin data plate.
    for name,y,z,w,h in [('chart',.355,.54,.249,.163),('radio',.355,.366,.25,.118),
                          ('switches',-.14,.155,.63,.041),('placard',.355,.236,.222,.073)]:
        p.box((.998,y,z),(.023,w+.012,h+.012),MATTE,GASKET)
        panel_patch(p,name,.984,y,z,w,h)
    for j in range(6):
        y=-.14+(j-2.5)*.103
        p.shaft((.999,y,.119),(.98,y,.119),.011,.011,METAL,ALLOY)
        p.shaft((.982,y,.119),(.956,y,.112),.0034,.0054,METAL,ALLOY)
    for y in (.244,.468):
        p.shaft((.989,y,.311),(.962,y,.311),.013,.012,MATTE,DARK,16)
        p.shaft((.963,y,.311),(.960,y,.311),.007,.007,METAL,ALLOY,16)
    for y in (-.32,-.105,.11):
        for z in (.315,.55):
            for sy,sz in ((-1,-1),(1,1)):
                yy,zz=y+sy*.077,z+sz*.077
                p.shaft((1.012,yy,zz),(1.003,yy,zz),.0068,.0068,METAL,(.29,.31,.29),12)
                p.box((1.0024,yy,zz),(.0013,.009,.0019),MATTE,GASKET)
    for s in (-1,1):
        p.box((-.13,s*.504,.045),(1.11,.048,.256),MATTE,(.15,.17,.15))
        p.shaft((-.23,s*.46,.131),(.11,s*.46,.131),.022,.022,MATTE,DARK)
        c=s*.265
        cushion(p,(-.15,c,-.095),(.59,.434,.143),.073,FABRIC)
        cushion(p,(-.434,c,.20),(.144,.443,.554),.052,FABRIC)
        cushion(p,(-.446,c,.539),(.127,.298,.112),.046,(.142,.113,.081))
        for t in (-1,1):
            yy=c+t*.149
            p.shaft((-.40,yy,-.024),(.053,yy,-.024),.005,.005,MATTE,(.27,.21,.134),8)
            p.shaft((-.360,yy,-.026),(-.360,yy,.422),.004,.004,MATTE,(.27,.21,.134),8)
        # Flat belt webbing crosses the seat back, with a brushed metal buckle.
        ya,yb=c+s*.142,c-s*.133
        p.face([(-.358,ya-.022,.418),(-.358,ya+.022,.418),(-.350,yb+.022,.005),(-.350,yb-.022,.005)],
               MATTE,(.070,.073,.061),(1,0,0))
        p.box((-.345,yb,.006),(.014,.053,.042),METAL,ALLOY)
    p.box((.39,0,-.21),(.78,.102,.104),MATTE,GASKET)
    return p


def flight_controls():
    p=Part('Yoke',(.64,-.27,.22))
    p.shaft((.99,-.27,.221),(.647,-.27,.221),.018,.018,METAL,ALLOY,24)
    line=[(.64,-.405,.298),(.63,-.412,.264),(.62,-.397,.212),(.625,-.356,.194),
          (.63,-.308,.203),(.64,-.27,.223),(.63,-.229,.203),(.625,-.181,.195),
          (.62,-.142,.213),(.63,-.131,.266),(.64,-.138,.30)]
    for j,(a,b) in enumerate(zip(line,line[1:])):
        r=.016 if j<3 or j>=7 else .012
        p.shaft(a,b,r,r,MATTE,(.027,.034,.033),16)
    p.box((.624,-.27,.222),(.037,.093,.055),MATTE,DARK)
    p.box((.602,-.27,.224),(.008,.056,.024),METAL,(.27,.34,.32))
    t=Part('Throttle',(.92,.22,.22))
    t.shaft((.92,.22,.22),(.752,.22,.22),.013,.014,METAL,ALLOY)
    t.shaft((.777,.22,.22),(.744,.22,.22),.018,.03,MATTE,DARK)
    t.shaft((.744,.22,.22),(.719,.22,.22),.03,.028,MATTE,DARK)
    t.shaft((.718,.22,.22),(.714,.22,.22),.018,.018,PAINT,TEAL)
    return [p,t]


def material_library():
    mats={}
    img=bpy.data.images.load(str(FOLDER/'Markings.png')); img.pack()
    for name,(rough,metal) in MATERIALS.items():
        m=bpy.data.materials.new(name); m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF')
        bs.inputs['Roughness'].default_value=rough
        bs.inputs['Metallic'].default_value=metal
        if name==CLEAR:
            bs.inputs['Base Color'].default_value=(.32,.50,.5,1)
            bs.inputs['Alpha'].default_value=.085
        elif name==PRINT:
            tex=m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=img
            m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
            m.node_tree.links.new(tex.outputs['Alpha'],bs.inputs['Alpha'])
        else:
            v=m.node_tree.nodes.new('ShaderNodeVertexColor'); v.layer_name='Color'
            m.node_tree.links.new(v.outputs['Color'],bs.inputs['Base Color'])
        mats[name]=m
    return mats


def generate():
    OUT.mkdir(parents=True,exist_ok=True)
    subprocess.run([str(ROOT/'Tools/KeyWestPython/Scripts/python.exe'),'-B',str(ROOT/'Art/OldTownAircraftMarkings.py')],
                   check=True)
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.scene.unit_settings.system='METRIC'
    mats=material_library()
    body=Part('Airframe'); glass=Part('CabinGlass')
    skin(body); cabin_shell(body,glass); tails=tail(body)
    parts=[body,glass,cockpit(),propeller(),*wings(),*tails,*flight_controls()]
    records=[p.export(mats) for p in parts]
    base=json.loads((ROOT/'Art/Exports/assets.json').read_bytes())['assets'][:26]
    original={p['name']:p['pivot'] for p in base}
    for rec in records:
        if max(abs(a-b) for a,b in zip(rec['pivot'],original[rec['name']]))>.00001:
            raise ValueError('Changed animation pivot for '+rec['name'])
        rec.update(role='aircraft',collision=False)
    bpy.ops.wm.save_as_mainfile(filepath=str(FOLDER/'OldTownAircraft.blend'),compress=True)
    (OUT/'assets.json').write_text(json.dumps(dict(assets=records,materials=MATERIALS,
        markings_sha256=hashlib.sha256((FOLDER/'Markings.png').read_bytes()).hexdigest()),indent=2)+'\n')
    print('AERONAUT_OLDTOWN_AIRCRAFT_ART_READY',len(records),'parts',sum(a['triangles'] for a in records),'triangles')


if __name__=='__main__':
    generate()
