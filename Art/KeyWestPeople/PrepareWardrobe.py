"""Adapt two CC0 MakeHuman outfits to the six-part sidewalk rig, offline."""
from pathlib import Path
import json
import math
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

HERE=Path(__file__).resolve().parent
OUTFITS={'Coral':('female_casualsuit02','Boardwalk','young_lightskinned_female_diffuse2.png'),
        'Harbor':('male_worksuit01','Dockhand','young_darkskinned_male_diffuse.png')}
SHOULDER=(1.677,5.246,.146)
ELBOW=(3.129,3.493,.132)
WRIST=(4.312,2.452,1.757)
HIP=(1.104,.486,.123)
KNEE=(1.581,-3.695,.32)
ANKLE=(2.196,-7.448,-.009)
ROOTS={'Body':(0,0,0),'Arm':(0,.202,.46),'Forearm':(0,.202,.17),
       'Thigh':(0,.093,0),'Shin':(0,.093,-.42)}
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a): return tuple(x/math.sqrt(dot(a,a)) for x in a)
def blend(a,b,t): return tuple(x+(y-x)*t for x,y in zip(a,b))
def limit(x): return max(0.,min(1.,x))
def smooth(x):
    t=limit(x)
    return t*t*(3-2*t)

def segment(p,start,end,root,length):
    axis=unit(sub(end,start))
    front=unit(sub((0,0,1),tuple(k*axis[2] for k in axis)))
    outside=unit(cross(axis,front))
    # The original left side is positive lateral. Its outward direction
    # continues towards +X in the native OBJ.
    if outside[0]<0: outside=tuple(-v for v in outside)
    delta=sub(p,start)
    t=dot(delta,axis)/math.dist(end,start)
    return (root[0]+dot(delta,front)*.103,root[1]+dot(delta,outside)*.104,root[2]-length*t),t

def retarget(p):
    x,y,d=p
    side=1 if x>=0 else -1
    p=(abs(x),y,d)
    torso=((d-.55)*.105,abs(x)*.110,.52+(y-5.86)*.098)
    if y>1.8:
        upper,t=segment(p,SHOULDER,ELBOW,ROOTS['Arm'],.29)
        lower,s=segment(p,ELBOW,WRIST,ROOTS['Forearm'],.205)
        arm=blend(upper,lower,smooth((t-.85)/.28))
        # Keep rib cage vertices on the torso and bring both sleeves down
        # smoothly, including the top of the deltoid.
        weight=smooth((abs(x)-1.38)/.91)
        result=blend(torso,arm,weight)
        return (result[0],side*result[1],result[2]),(weight,t,s)
    upper,t=segment(p,HIP,KNEE,ROOTS['Thigh'],.42)
    lower,s=segment(p,KNEE,ANKLE,ROOTS['Shin'],.40)
    leg=blend(upper,lower,smooth((t-.83)/.31))
    result=blend(torso,leg,smooth((1.15-y)/1.35))
    return (result[0],side*result[1],result[2]),(0,0,0)

def read_obj(path,body=False):
    points,uv,faces=[],[],[]
    group=''
    for line in path.read_text().splitlines():
        w=line.split()
        if not w: continue
        if w[0]=='v':points.append(tuple(map(float,w[1:4])))
        elif w[0]=='vt':uv.append(tuple(map(float,w[1:3])))
        elif w[0]=='g':group=w[1]
        elif w[0]=='f' and (not body or group=='body'):
            faces.append([tuple(int(k)-1 for k in v.split('/')[:2]) for v in w[1:]])
    return points,uv,faces

def fitted(path,body):
    text=path.read_text()
    rows=[]
    block=text.split('verts 0\n',1)[1].split('delete_verts',1)
    scales=[1.]*3
    for match in re.finditer(r'([xyz])_scale\s+(\d+)\s+(\d+)\s+(\S+)',text):
        axis='xyz'.index(match[1])
        scales[axis]=abs(body[int(match[2])][axis]-body[int(match[3])][axis])/float(match[4])
    for line in block[0].splitlines():
        row=line.split()
        if len(row)==1 and row[0].isdigit(): rows.append(body[int(row[0])])
        elif len(row)==9:
            ids=[int(i) for i in row[:3]]
            values=list(map(float,row[3:]))
            rows.append(tuple(sum(body[j][a]*values[i] for i,j in enumerate(ids))+values[a+3]*scales[a] for a in range(3)))
    hide=set()
    if len(block)>1:
        for a,b in re.findall(r'(\d+)(?:\s*-\s*(\d+))?',block[1]):
            hide.update(range(int(a),int(b or a)+1))
    return rows,hide

def clip(poly,z,above):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        va,vb=(a[2]-z)*above,(b[2]-z)*above
        if va>=0: result.append(a)
        if va*vb<0: result.append(blend(a,b,va/(va-vb)))
    return result

def linear(n):
    s=n/255
    return s/12.92 if s<.04045 else ((s+.055)/1.055)**2.4

def outfit(name,source,body,skin_path):
    base,uv,faces=read_obj(source/(name+'.obj'))
    cloth,hidden=fitted(source/(name+'.mhclo'),body[0])
    if len(cloth)!=len(base):raise ValueError('Clothing mapping sizes disagree')
    skin=Image.open(skin_path).convert('RGB')
    result={p:dict(points=[],uv=[],faces=[]) for p in ('Body','Thigh','Shin')}
    index={p:({}, {}) for p in result}
    def append(part,poly,material):
        if len(poly)<3: return
        rec=result[part]; vp,vuv=index[part]; face=[]
        for x,y,z,u,v in poly:
            key=tuple(round(h*100000) for h in sub((x,y,z),ROOTS[part]))
            tex=tuple(round(limit(h)*65535) for h in (u,v))
            if key not in vp: vp[key]=len(rec['points']);rec['points'].append(key)
            if tex not in vuv: vuv[tex]=len(rec['uv']);rec['uv'].append(tex)
            face.extend((vp[key],vuv[tex]))
        if len(set(face[::2]))>=3: rec['faces'].append([material,*face])
    for geometry,paint in (((cloth,uv,faces),True),(body,False)):
        points,coords,polys=geometry
        mapped=[retarget(p) for p in points]
        for face in polys:
            ids=[v for v,_ in face]
            cx,cy,cd=(sum(points[i][j] for i in ids)/len(ids) for j in range(3))
            vtx=[(*mapped[v][0],*coords[t]) for v,t in face]
            if not paint:
                arm=abs(cx)>1.86 and cy>2 and cx>0
                if arm:continue
                if cy>5.76 or cy< -7.41 or (cy>1.6 and not arm and all(v in hidden for v in ids)):continue
                if cy>1.6 and (cy<4.40 or abs(cx)>1.5):continue
                if cy<=1.6 and (cx<0 or cy>.19):continue
                u,v=(sum(c[k] for c in vtx)/len(vtx) for k in (3,4))
                pixel=skin.getpixel((round(limit(u)*(skin.width-1)),round((1-limit(v))*(skin.height-1))))
                mat=''.join(f'{n:02x}' for n in pixel)
            else:mat='cloth'
            if cy>1.6:
                append('Body',vtx,mat)
            else:
                if paint:
                    # Make the dockhand's original long overalls into denim
                    # cutoffs. Keep the fly, pockets and both hems together.
                    if name=='male_worksuit01':
                        bottom=-.199
                        append('Body',clip(vtx,bottom,1),mat)
                        cuff=clip(clip(vtx,bottom,1),bottom+.020,-1)
                        cuff=[(x*1.018,y+(y-math.copysign(.093,y))*.023,z,u,v) for x,y,z,u,v in cuff]
                        append('Body',cuff,mat)
                    else:
                        append('Body',vtx,mat)
                    continue
                if cx>=0:
                    top=-.093 if name=='female_casualsuit02' else -.145
                    thigh=clip(clip(vtx,top,-1),-.427,1)
                    # Hide the attachment of the shared moving limb inside its
                    # shorts. The original crotch spans both leg centre lines.
                    adapted=[]
                    for x,y,z,u,v in thigh:
                        radius=math.hypot(x/.075,(y-.093)/.058)
                        permitted=.42+.61*smooth((top-z)/.135)
                        shrink=min(1,permitted/max(radius,.001))
                        adapted.append((x*shrink,.093+(y-.093)*shrink,z,u,v))
                    append('Thigh',adapted,mat)
                    append('Shin',clip(clip(vtx,-.415,-1),-.803,1),mat)
    return result

def fabrics(source,asset,dest):
    scale=(1024,1024)
    tex=Image.open(source/(asset+'_diffuse.png')).convert('RGB').resize(scale,Image.Resampling.LANCZOS)
    ao=Image.open(source/(asset+'_ao.png')).convert('L').resize(scale,Image.Resampling.LANCZOS)
    if asset.startswith('female'):
        # Replace the manufacturer's chest print using the adjacent fabric,
        # then dye only the jersey panels. Preserve the denim and stitching.
        patch=tex.crop((96,139,281,337))
        mask=Image.new('L',patch.size)
        ImageDraw.Draw(mask).ellipse((3,3,182,195),fill=255)
        mask=mask.filter(ImageFilter.GaussianBlur(4))
        tex.paste(patch,(712,135),mask)
        grey=ImageOps.grayscale(tex)
        dye=ImageOps.colorize(grey,(78,25,24),(247,157,122),blackpoint=0,whitepoint=210)
        mask=Image.new('L',scale)
        draw=ImageDraw.Draw(mask)
        draw.rectangle((0,0,1024,417),fill=255)
        draw.rectangle((755,562,1024,890),fill=255)
        tex.paste(dye,mask=mask)
    tex=ImageChops.multiply(tex,ImageOps.colorize(ao,(202,202,202),(255,255,255)))
    tex.save(HERE/('T_'+dest+'_Color.png'),optimize=True)
    normal=Image.open(source/(asset+'_normal.png')).convert('RGB').resize(scale,Image.Resampling.LANCZOS)
    normal.save(HERE/('T_'+dest+'_Normal.png'),optimize=True)

if __name__=='__main__':
    root=Path(sys.argv[1]);src=root/'wardrobe'
    body=read_obj(root/'base.obj',True)
    result={}
    for outfit_name,(asset,name,skin) in OUTFITS.items():
        result[outfit_name]=outfit(asset,src,body,root/skin)
        fabrics(src,asset,name)
        print(outfit_name,{p:len(r['faces']) for p,r in result[outfit_name].items()})
    (HERE/'wardrobe.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
