"""Correct the concrete wharf areas and the five visible Opal marina finger docks."""
from collections import Counter
import math
from pathlib import Path

from GenerateKeyWest import area, clip_rect, point_in_ring, triangulate_simple
from GenerateKeyWestDetail import dock_details
from KeyWestWaterfrontDocks import old_strip_key

ROOT=Path(__file__).resolve().parents[1]
ORIGIN=(-840.,-3900.,0.)
# The first three linked polygons form Pier B, the approach and the Truman
# Annex Barrier Pier. Two detached area features also fall in the high view.
AREAS=(840009833,840009832,840009831,1158807131,494965434)
# Cached 2023 0.3m aerial transects show fingers ~1.3–2.3m across. The 5m
# source width is the generator's fallback, not an OSM width tag. The fourth
# finger is partly hidden by boats; its width follows its visible neighbors.
FINGERS={281162895:1.75,281162893:2.05,281162891:1.80,281162889:1.70,281162888:1.75}
CONCRETE='KWF_StreetStone'
WOOD='KWQ_Timber'
HARDWARE='KWQ_Hardware'
RUBBER='KWD_DockRubber'


def source_piers(scene):
    all_piers={p['id']:p for p in scene['piers']}
    return {i:all_piers[f'way/{i}/0'] for i in (*AREAS,*FINGERS)}


def frame(a,b):
    n,e=b[0]-a[0],b[1]-a[1]
    length=math.hypot(n,e)
    u,v=n/length,e/length
    def world(x,y,z):
        return a[0]+u*x-v*y,a[1]+v*x+u*y,z
    def local(p):
        dn,de=p[0]-a[0],p[1]-a[1]
        return dn*u+de*v,de*u-dn*v
    return length,world,local


def original_keys(piers):
    keys=Counter()
    for p in piers.values():
        for a,b in zip(p['points'],p['points'][1:]):
            length=math.dist(a,b)
            nx=-(b[1]-a[1])/length*p['width_m']/2
            ny=(b[0]-a[0])/length*p['width_m']/2
            keys[old_strip_key([(q[0]+s*nx,q[1]+s*ny,1.15) for q,s in ((a,1),(a,-1),(b,-1),(b,1))])]+=1
    return keys


def filter_saved(folder,name,position,remove,Batch,export,collision,hidden):
    import bpy
    with bpy.data.libraries.load(str(ROOT/'Art'/folder/(folder+'.blend')),link=False) as (_,loaded):
        loaded.meshes=[name]
    mesh,=loaded.meshes
    filtered=Batch()
    filtered.slots.extend(m.name.split('.')[0] for m in mesh.materials)
    colors=mesh.color_attributes['Color'].data
    deleted=0
    try:
        for f in mesh.polygons:
            vs=[tuple(mesh.vertices[i].co) for i in f.vertices]
            slot=filtered.slots[f.material_index]
            if remove(vs,slot):
                deleted+=1
            else:
                filtered.face(vs,slot,tuple(colors[f.loop_start].color)[:3])
    finally:
        bpy.data.meshes.remove(mesh)
    if deleted and not filtered.faces:
        hidden.append(name)
    elif deleted:
        export('KWO_Filtered_'+name,filtered,position=position,role='block_replacement',collision=collision,
               metadata=dict(replaces_mesh=name,original_slots=list(filtered.slots),removed_faces=deleted))
    return deleted


def filter_docks(scene,piers,Batch,export):
    keys=original_keys(piers)
    hidden=[]
    def remove_old(vs,_):
        key=old_strip_key(vs)
        if keys[key]:
            keys[key]-=1
            return True
        return False
    name='KWQ_Filtered_GeoPiers'
    removed={name:filter_saved('KeyWestWaterfront',name,(0,0,0),remove_old,Batch,export,True,hidden)}
    if any(keys.values()):
        raise ValueError('Mapped ribbons no longer match the saved waterfront')
    # Regenerate exact candidate face keys only for the five old finger skins.
    # Neighboring walkway geometry can overlap at a T junction and must survive.
    candidates={}
    def collect(name,batch,position,**kwargs):
        candidates[name]=(position,Counter((old_strip_key([batch.vertices[i] for i in f]),batch.slots[s])
                                         for f,s in zip(batch.faces,batch.face_slots)))
    dock_details({**scene,'piers':[piers[i] for i in FINGERS]},Batch,collect)
    for name,(pos,counter) in candidates.items():
        def remove_exact(vs,slot):
            key=(old_strip_key(vs),slot)
            if counter[key]:
                counter[key]-=1
                return True
            return False
        removed[name]=filter_saved('KeyWestDetail',name,pos,remove_exact,Batch,export,False,hidden)

    # Existing detailed moorings inset every plank, pile and fitting 2.85m+
    # from both ends. These sections are disjoint from the cross walkway, which
    # extends at most 2.5m from its center line. No boat actors are involved.
    frames=[frame(*piers[i]['points']) for i in FINGERS]
    for east in (-16,-15):
        name=f'KWH_Berths_Nm004_Em{abs(east):03d}'
        pos=(-4*256,east*256,0)
        if not (ROOT/'Art/KeyWestHarbour/Exports'/(name+'.fbx')).exists():
            continue
        def remove_berth(vs,_):
            points=[(p[0]+pos[0],p[1]+pos[1]) for p in vs]
            for length,_,local in frames:
                if all(2.80<=x<=length-2.80 and abs(y)<=2.50 for x,y in map(local,points)):
                    return True
            return False
        removed[name]=filter_saved('KeyWestHarbour',name,pos,remove_berth,Batch,export,False,hidden)
    return {k:v for k,v in removed.items() if v},hidden


def offset(p):
    return p[0]-ORIGIN[0],p[1]-ORIGIN[1],p[2]


def post(batch,start,end,radius,slot,tint,sides=8,tip=None):
    first=len(batch.colors)
    batch.rod(start,end,radius,slot,sides=sides,tip=tip)
    batch.colors[first:]=[tint]*(len(batch.colors)-first)


def make_concrete(batch,piers):
    surfaces={}
    for i in AREAS:
        points=piers[i]['points'][:-1]
        surfaces[i]=points if area(points)>0 else points[::-1]
    for feature,points in surfaces.items():
        long=feature in AREAS[:3]
        top=1.55 if long else 1.15
        start,end=max(zip(points,points[1:]+points[:1]),key=lambda edge:math.dist(*edge))
        _,world,local=frame(start,end)
        ring=[local(p) for p in points]
        # Expansion panels follow the wharf axis; adjacent panels meet at the
        # exact clipped outline. Subtle variation keeps the aerial deck quiet.
        for tri in triangulate_simple(ring):
            for x in range(math.floor(min(p[0] for p in tri)/7),math.floor(max(p[0] for p in tri)/7)+1):
                for y in range(math.floor(min(p[1] for p in tri)/4.5),math.floor(max(p[1] for p in tri)/4.5)+1):
                    cell=clip_rect(tri,(x*7,y*4.5,(x+1)*7,(y+1)*4.5))
                    clean=[p for j,p in enumerate(cell) if math.dist(p,cell[j-1])>.002]
                    if len(clean)<3 or abs(area(clean))<.002:
                        continue
                    # Grey weathering spans several joints, with modest
                    # batch-to-batch concrete differences at individual slabs.
                    mottling=math.sin(x*.82+y*.64+feature%17)*math.cos(y*.91-x*.31)
                    tone=.335+.046*mottling+.033*((x*37+y*19+feature)%7)/6
                    batch.face([offset(world(a,b,top)) for a,b in clean],CONCRETE,(tone*1.02,tone,tone*.93))
        for a,b in zip(points,points[1:]+points[:1]):
            length,edge,_=frame(a,b)
            probe=edge(length/2,-.1,0)
            if any(j!=feature and point_in_ring(probe[:2],other) for j,other in surfaces.items()):
                continue
            for z1,z2,tint in [(-.65,.14,(.12,.16,.135)),(.14,.81,(.32,.335,.294)),(.81,top,(.48,.47,.415))]:
                batch.face([offset(edge(x,0,z)) for x,z in [(0,z1),(length,z1),(length,z2),(0,z2)]],CONCRETE,tint)
            if length<12 or not long:
                continue
            for k in range(1,math.ceil(length/12)):
                x=k*length/math.ceil(length/12)
                # Cast bollard, set back from edge so the original water clearance remains.
                if not point_in_ring(edge(x,.65,0)[:2],points):
                    continue
                post(batch,offset(edge(x,.65,top)),offset(edge(x,.65,top+.35)),.19,HARDWARE,
                          (.14,.13,.11),sides=10,tip=.14)
                post(batch,offset(edge(x,.65,top+.34)),offset(edge(x,.65,top+.40)),.22,HARDWARE,
                          (.18,.165,.13),sides=10)


def make_fingers(batch,piers):
    for feature,width in FINGERS.items():
        a,b=piers[feature]['points']
        length,world,_=frame(a,b)
        half=width/2
        def pos(x,y,z):
            return offset(world(x,y,z))
        steps=round(length/.24)
        for j in range(steps):
            x1,x2=j*length/steps,(j+1)*length/steps
            tint=.166+.043*((feature+j*17)%9)/8
            # A narrow weathered board edge follows the true dock axis even
            # where the projected timber texture crosses the mesh at an angle.
            for l,r,shade in ((x1,x2-.012,1.),(x2-.012,x2,.66)):
                batch.face([pos(x,y,1.225) for x,y in [(l,-half),(r,-half),(r,half),(l,half)]],
                           WOOD,(tint*1.23*shade,tint*shade,tint*.73*shade))
        for side in (-1,1):
            for lower,upper,slot,tint in [(.71,1.005,WOOD,(.21,.19,.145)),(1.005,1.075,RUBBER,(1,1,1)),
                                          (1.075,1.225,WOOD,(.35,.31,.24))]:
                wall=[pos(x,side*half,z) for x,z in [(0,lower),(length,lower),(length,upper),(0,upper)]]
                batch.face(wall if side<0 else wall[::-1],slot,tint)
            for k in range(3):
                x=1.35+(length-2.7)*k/2
                y=side*(half-.17)
                post(batch,pos(x,y,-.8),pos(x,y,1.54),.13,WOOD,(.25,.225,.16),sides=8,tip=.12)
                post(batch,pos(x,y,1.54),pos(x,y,1.60),.13,WOOD,(.43,.415,.345),sides=8,tip=.10)
        for x in (0,length):
            wall=[pos(x,y,z) for y,z in [(-half,.71),(half,.71),(half,1.225),(-half,1.225)]]
            batch.face(wall if x else wall[::-1],WOOD,(.29,.26,.20))


def build(scene,Batch,export):
    piers=source_piers(scene)
    removed,hidden=filter_docks(scene,piers,Batch,export)
    batch=Batch()
    make_concrete(batch,piers)
    make_fingers(batch,piers)
    export('KWO_OpalMarinaDocks',batch,position=ORIGIN,role='dock',collision=True,
           metadata=dict(source_piers=[p['id'] for p in piers.values()],cull_distance_m=2800))
    return dict(source_piers=[p['id'] for p in piers.values()],removed_faces=removed,hidden_source_meshes=hidden,
                finger_widths_m=FINGERS,concrete_area_m2=round(sum(abs(area(piers[i]['points'][:-1])) for i in AREAS),1),
                reference='USGS/USDA NAIP 2023-01-16, oldtown_r1_c0 and c1, 0.3m; OSM cached ways. Material on 494965434 is inferred from imagery; pile and bollard details are modeled.')
