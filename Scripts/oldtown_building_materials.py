"""Original Old Town roof finish and transparent glass for two modeled shop interiors."""
import unreal as u
from showcase_material_api import checked, custom, node, prop, sample


def building_surface(mat,name,base,roughness):
    if name in ('KWO_DisplayGlass','KWO_RecessGlass'):
        mat.set_editor_property('blend_mode',u.BlendMode.BLEND_TRANSLUCENT)
        mat.set_editor_property('two_sided',True)
        # Physical shelves and counters behind this thin reflection layer keep
        # full parallax when moving from the doorway to the opposite pavement.
        prop(custom(mat,'return .040+.18*pow(1.-saturate(abs(dot(normalize(N),normalize(V)))),3.);',
                    {'N':node(mat,u.MaterialExpressionPixelNormalWS),'V':node(mat,u.MaterialExpressionCameraVectorWS)},
                    u.CustomMaterialOutputType.CMOT_FLOAT1),u.MaterialProperty.MP_OPACITY)
        return base,roughness
    if name not in ('KWO_StandingSeam','KWO_KinoRoof'):
        return base,roughness
    p=node(mat,u.MaterialExpressionWorldPosition)
    n=node(mat,u.MaterialExpressionPixelNormalWS)
    # Antialias sub-pixel ribs, with panel direction following the actual roof.
    # The photographed fine breakup is from our shared CC0 iron material.
    uv=node(mat,u.MaterialExpressionTextureCoordinate)
    corrugated=checked(u.load_asset('/Game/KeyWestDetail/Textures/T_corrugated_iron_base'),'Existing iron texture')
    base=custom(mat,'''
float slopeSq=dot(N.xy,N.xy);
float2 axis=slopeSq>.01 ? float2(-N.y,N.x)*rsqrt(max(slopeSq,.0001)) : float2(.826,-.564);
float rib=dot(P.xy*.01,axis)/.54, aa=max(fwidth(rib),.001);
float seamMask=(1.-smoothstep(.016,.030+aa*.65,abs(frac(rib+.5)-.5)))*(1.-smoothstep(.22,.82,aa));
float fine=dot(T,float3(.21,.72,.07));
return C*(.82+.23*sqrt(saturate(fine))-.22*seamMask);
''',{'P':p,'N':n,'C':base,'T':sample(mat,corrugated,uv)})
    if name=='KWO_KinoRoof':
        image=checked(u.load_asset('/Game/KeyWestDetail/Ground/Textures/T_KWD_Ground_oldtown_r1_c1'),'Kino roof photograph')
        coord=custom(mat,'return float2((P.y*.01+3814.4)/614.4,(-585.6-P.x*.01)/614.4);',
                     {'P':p},u.CustomMaterialOutputType.CMOT_FLOAT2)
        base=custom(mat,'''
float2 xy=P.xy*.01;
float2 a=float2(-617.,-3650.), d=normalize(float2(-58.,35.));
float along=dot(xy-a,d), across=abs(dot(xy-a,float2(-d.y,d.x)));
float mask=smoothstep(-3.,0.,along)*(1.-smoothstep(61.,66.,along))*(1.-smoothstep(3.6,6.8,across));
return lerp(C,clamp(.64*Photo+.035,.032,.58),mask*.92);
''',{'C':base,'Photo':sample(mat,image,coord),'P':p})
    return base,roughness
