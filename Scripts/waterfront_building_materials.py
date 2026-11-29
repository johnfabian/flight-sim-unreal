"""Meter-scale finish for Key West painted standing-seam roofs and sash glazing."""
import unreal as u
from showcase_material_api import node, custom


def surface_color(mat, name, base):
    if name not in ('KWQ_WeatheredMetal','KWQ_Glass'):
        return base
    p = node(mat,u.MaterialExpressionWorldPosition)
    n = node(mat,u.MaterialExpressionPixelNormalWS)
    if name == 'KWQ_Glass':
        return custom(mat,'''
float facing=1.-saturate(abs(dot(normalize(N),normalize(V))));
float sky=smoothstep(-.18,.62,reflect(-normalize(V),normalize(N)).z);
return C*(.70+.27*sky)+float3(.034,.051,.065)*(.23+.77*sky)*pow(facing,2.);
''',{'C':base,'N':n,'V':node(mat,u.MaterialExpressionCameraVectorWS)})
    return custom(mat,'''
// The two sheet axes follow the waterfront grid surveyed in the aerial mosaic.
float2 north=float2(.946,.325), east=float2(-.325,.946);
float2 xy=P.xy*.01;
float u=abs(dot(N.xy,north))>abs(dot(N.xy,east)) ? dot(xy,east) : dot(xy,north);
float v=abs(dot(N.xy,north))>abs(dot(N.xy,east)) ? dot(xy,north) : dot(xy,east);
float pan=u/.59;
float aa=max(fwidth(pan),.001);
float ridge=(1.-smoothstep(.014,.025+aa*.55,abs(frac(pan+.5)-.5)))*(1.-smoothstep(.22,.88,aa));
float tone=frac(sin(fmod(floor(pan),1024.)*.317+1.78)*124.71);
float weather=.5+.5*sin(v*.22+u*.13+1.3*sin(v*.41));
return C*(.88+.09*weather+.06*(tone-.5)*(1.-smoothstep(.25,.85,aa))-.34*ridge);
''',{'C':base,'P':p,'N':n})
