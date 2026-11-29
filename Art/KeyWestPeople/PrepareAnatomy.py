"""Reduce the CC0 MakeHuman mesh, then build the masked crowd atlas. See README."""
import hashlib
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
SKINS=('young_lightskinned_female_diffuse2.png','young_darkskinned_male_diffuse.png',
       'middleage_lightskinned_female_diffuse.png','middleage_darkskinned_male_diffuse.png')


def read_body(path):
    points,uv,faces=[],[],[]
    group=''
    for line in path.read_text().splitlines():
        row=line.split()
        if not row: continue
        if row[0]=='v':
            points.append(tuple(map(float,row[1:4])))
        elif row[0]=='vt':
            uv.append(tuple(map(float,row[1:3])))
        elif row[0]=='g':
            group=row[1]
        elif row[0]=='f' and group=='body':
            faces.append([tuple(int(i)-1 for i in ref.split('/')[:2]) for ref in row[1:]])
    return points,uv,faces


def reduce_anatomy(source):
    import bpy
    from mathutils import Vector
    points,uv,faces=read_body(source/'base.obj')
    wrist=Vector((4.3118,2.4518,1.7566))
    down=(Vector((4.7841,1.3028,3.0147))-wrist).normalized()
    thumb=Vector((4.1951,2.3059,2.1344))-wrist
    front=(thumb-down*thumb.dot(down)).normalized()
    lateral=(-down).cross(front)
    def hand_point(p):
        v=Vector(p)-wrist
        return front.dot(v)*.092,lateral.dot(v)*.092,-.205-down.dot(v)*.092
    def head_point(p):
        return (p[2]-.55)*.105,p[0]*.113,.52+(p[1]-5.86)*.1065
    output={}
    for name,transform,budget in [('head',head_point,2100),('hand',hand_point,490)]:
        def keep(p):
            if name=='head':
                return p[1]>=5.85 and abs(p[0])<1.15
            return p[0]>3.65 and p[1]<3.1 and (Vector(p)-wrist).dot(down)>-.12
        selected=[f for f in faces if all(keep(points[v]) for v,_ in f)]
        vertices=sorted({v for f in selected for v,_ in f})
        index={v:i for i,v in enumerate(vertices)}
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata([transform(points[i]) for i in vertices],[],
                         [[index[v] for v,_ in f] for f in selected])
        mesh.update()
        layer=mesh.uv_layers.new(name='UVMap')
        for poly,face in zip(mesh.polygons,selected):
            for loop,(_,j) in zip(poly.loop_indices,face):
                layer.data[loop].uv=uv[j]
        obj=bpy.data.objects.new(name,mesh)
        bpy.context.collection.objects.link(obj)
        bpy.context.view_layer.objects.active=obj
        mesh.calc_loop_triangles()
        modifier=obj.modifiers.new('Street resolution','DECIMATE')
        modifier.ratio=min(1,budget/len(mesh.loop_triangles))
        modifier.use_collapse_triangulate=True
        bpy.ops.object.modifier_apply(modifier=modifier.name)
        mesh=obj.data
        mesh.calc_loop_triangles()
        packed=[tuple(round(c*100000) for c in v.co) for v in mesh.vertices]
        coords={}
        triangles=[]
        for tri in mesh.loop_triangles:
            pairs=[]
            for loop in tri.loops:
                coord=tuple(max(0,min(65535,round(v*65535))) for v in mesh.uv_layers.active.data[loop].uv)
                pairs.extend([mesh.loops[loop].vertex_index,coords.setdefault(coord,len(coords))])
            triangles.append(pairs)
        output[name]=dict(points=packed,uv=list(coords),faces=triangles)
    (HERE/'anatomy.json').write_text(json.dumps(output,separators=(',',':'))+'\n')


def make_atlas(source):
    from PIL import Image,ImageDraw,ImageFilter
    data=json.loads((HERE/'anatomy.json').read_bytes())
    size=512
    mask=Image.new('L',(size,size))
    brush=ImageDraw.Draw(mask)
    for part in data.values():
        coords=[(u*(size-1)/65535,(1-v/65535)*(size-1)) for u,v in part['uv']]
        for tri in part['faces']:
            brush.polygon([coords[j] for j in tri[1::2]],fill=255)
    mask=mask.filter(ImageFilter.MaxFilter(9))
    atlas=Image.new('RGB',(size*2,size*2))
    for i,name in enumerate(SKINS):
        with Image.open(source/name) as image:
            tile=image.convert('RGB').resize((size,size),Image.Resampling.LANCZOS)
        background=Image.new('RGB',(size,size),(125,88,69))
        background.paste(tile,mask=mask)
        atlas.paste(background,((i%2)*size,(i//2)*size))
    atlas.save(HERE/'T_KeyWestFaces.png',optimize=True)
    for name in ['base.obj',*SKINS]:
        print(hashlib.sha256((source/name).read_bytes()).hexdigest(),name)


if __name__=='__main__':
    mode,folder=sys.argv[-2:]
    if mode=='--mesh':
        reduce_anatomy(Path(folder))
    elif mode=='--atlas':
        make_atlas(Path(folder))
    else:
        raise ValueError('Specify --mesh or --atlas followed by the original source directory')
