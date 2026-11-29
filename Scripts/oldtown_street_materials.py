"""Antialiased stone courses on the mapped Fitzpatrick Street carriageway."""
import unreal as u
from showcase_material_api import custom,node
from waterfront_street_materials import street_surface


def oldtown_surface(mat,name,base,roughness):
    if name!='KWO_FitzpatrickBrick':
        return base,roughness
    base,roughness=street_surface(mat,'KWF_StreetPaving',base,roughness)
    position=node(mat,u.MaterialExpressionWorldPosition)
    base=custom(mat,'''
float2 p=W.xy*.01-float2(-623.05,-3691.79);
float2 b=float2(dot(p,float2(-.7963,.6049))/.216,dot(p,float2(-.6049,-.7963))/.108);
b.x+=fmod(abs(floor(b.y)),2)*.5;
float2 cell=floor(b), edge=min(frac(b),1-frac(b))*float2(.216,.108);
float dist=min(edge.x,edge.y);
float aa=max(.0008, .5*max(fwidth(b.x)*.216,fwidth(b.y)*.108));
float detail=1-smoothstep(.014,.085,aa);
float seam=(1-smoothstep(.003-aa,.003+aa,dist))*detail;
float variety=frac(sin(dot(fmod(cell,1024),float2(12.9898,78.233)))*43758.5453)-.5;
return C*(1+.24*variety*detail)*(1-.44*seam);
''',{'C':base,'W':position})
    return base,roughness
