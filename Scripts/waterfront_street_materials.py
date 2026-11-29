"""Physically textured walking surfaces for the Custom House block."""
import unreal as u

from showcase_material_api import checked, custom, prop, sample, world_uv


def street_surface(mat,name,base,rough):
    if name not in ('KWF_StreetPaving','KWF_GardenSoil','KWF_VisitorAsphalt'):
        return base,rough
    soil=name=='KWF_GardenSoil'
    asphalt=name=='KWF_VisitorAsphalt'
    path='/Game/Showcase/Textures/Forest' if soil else '/Game/KeyWestDetail/Textures/T_aerial_asphalt_01_'
    def texture(suffix):
        asset=path+(suffix.upper() if soil and suffix=='arm' else suffix.capitalize() if soil else suffix)
        return checked(u.load_asset(asset),asset)
    # XY projection keeps aggregate size consistent across curb and slab pieces.
    # A second coarse sample varies the degree of moisture in shaded depressions.
    fine=world_uv(mat,.0045 if soil else .0032)
    coarse=world_uv(mat,.00053)
    aggregate=sample(mat,texture('base'),fine)
    macro=sample(mat,texture('base'),coarse)
    arm=sample(mat,texture('arm'),fine)
    normal=sample(mat,texture('normal'),fine)
    wet=custom(mat,'return 1-smoothstep(.10,.42,sqrt(max(0,dot(M,float3(.2126,.7152,.0722)))));',
               {'M':macro},u.CustomMaterialOutputType.CMOT_FLOAT1)
    # Preserve the color differences baked into individual stone, slab and
    # parking lines while giving them the same photographed local grain.
    strength='.88' if soil else '.76' if asphalt else '.61'
    damp='.28' if soil else '.23' if asphalt else '.14'
    base=custom(mat,'float grain=saturate(2.1*sqrt(max(0,dot(T,float3(.2126,.7152,.0722)))));'
                'return C*lerp(1.0,.52+.67*grain,'+strength+')*(1-'+damp+'*W);',
                {'C':base,'T':aggregate,'W':wet})
    rough=custom(mat,'return clamp(R*(.81+.22*A.g)-'+damp+'*W,.49,.95);',
                 {'R':rough,'A':arm,'W':wet},u.CustomMaterialOutputType.CMOT_FLOAT1)
    strength='.60' if soil else '.48' if asphalt else '.28'
    prop(custom(mat,'return normalize(float3(N.xy*'+strength+',max(.08,N.z)));',{'N':normal}),
         u.MaterialProperty.MP_NORMAL)
    prop(custom(mat,'return lerp(.81,1.,A.r);',{'A':arm},u.CustomMaterialOutputType.CMOT_FLOAT1),
         u.MaterialProperty.MP_AMBIENT_OCCLUSION)
    return base,rough
