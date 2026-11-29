"""Original metre-scale walking figures. Each exported limb starts at its joint."""
import math

SLOT = 'KWP_Cotton'
MATERIALS = {SLOT: dict(color=[1,1,1], vertex_color=True, roughness=.78, instanced=True)}
# Shirt, shorts, skin, hair and accessory colours, in scene-linear space.
OUTFITS = {
    'Coral': ((.61,.16,.091),(.095,.111,.130),(.48,.255,.154),(.070,.035,.021),(.50,.39,.22)),
    'Harbor': ((.048,.22,.26),(.48,.35,.205),(.22,.097,.052),(.027,.016,.010),(.68,.62,.46)),
    'Linen': ((.71,.63,.47),(.061,.131,.21),(.63,.356,.224),(.18,.077,.030),(.106,.22,.20)),
    'Marina': ((.145,.26,.46),(.36,.25,.14),(.33,.15,.079),(.048,.022,.013),(.45,.19,.11)),
}
PARTS = ('Body','Arm','Forearm','Thigh','Shin','Shoe')


def rings(batch, sections, color, sides=12):
    """Stack convex elliptical rings from bottom to top, including flat end caps."""
    rows = [[(x+rx*math.cos(a*math.tau/sides), y+ry*math.sin(a*math.tau/sides), z)
             for a in range(sides)] for z,x,y,rx,ry in sections]
    batch.face(list(reversed(rows[0])),SLOT,color)
    for lower,upper in zip(rows,rows[1:]):
        for a in range(sides):
            b=(a+1)%sides
            batch.face([lower[a],lower[b],upper[b],upper[a]],SLOT,color)
    batch.face(rows[-1],SLOT,color)


def profile(batch, color, sections, sides=12):
    rings(batch,[(z,0,0,x,y) for z,x,y in sections],color,sides)


def ellipsoid(batch, xyz, radii, color, sides=10):
    x,y,z=xyz
    rx,ry,rz=radii
    rings(batch,[(z+rz*h,x,y,rx*s,ry*s) for h,s in
                 ((-.98,.16),(-.66,.75),(0,1),(.66,.75),(.98,.16))],color,sides)


def model(part, outfit, batch):
    shirt,shorts,skin,hair,accent=OUTFITS[outfit]
    if part=='Body':
        profile(batch,shorts,[(-.06,.10,.14),(.028,.129,.172),(.119,.112,.15)])
        profile(batch,shirt,[(.069,.133,.169),(.11,.139,.171),(.24,.135,.155),
                              (.38,.147,.188),(.474,.112,.202),(.51,.083,.14),(.521,.068,.078)])
        profile(batch,skin,[(.497,.066,.068),(.56,.062,.056),(.61,.069,.061)])
        rings(batch,[(.552,.024,0,.061,.054),(.577,.021,0,.09,.075),(.637,.005,0,.103,.086),
                     (.717,-.003,0,.112,.091),(.77,-.007,0,.105,.086),(.804,-.007,0,.071,.064)],skin)
        ellipsoid(batch,(.102,0,.657),(.033,.024,.03),skin)
        for side in (-1,1):
            ellipsoid(batch,(0,side*.087,.665),(.025,.016,.038),skin,8)
        rings(batch,[(.707,-.019,0,.106,.091),(.747,-.012,0,.114,.096),(.795,-.01,0,.094,.082),
                     (.824,-.012,0,.054,.051)],hair)
        if outfit in ('Coral','Linen'):
            ellipsoid(batch,(-.088,0,.66),(.068,.072,.087),hair)
        if outfit in ('Harbor','Linen'):
            brim=.166 if outfit=='Linen' else .114
            rings(batch,[(.744,.018,0,brim,.129),(.756,.018,0,brim,.129)],accent)
            rings(batch,[(.75,-.004,0,.115,.098),(.803,-.009,0,.105,.088),(.83,-.014,0,.073,.062)],accent)
        if outfit in ('Coral','Marina'):
            for y in (-.044,.044):
                ellipsoid(batch,(.092,y,.70),(.019,.045,.026),(.021,.033,.036),8)
        else:
            for y in (-.042,.042):
                ellipsoid(batch,(.099,y,.689),(.007,.015,.006),hair,8)
                ellipsoid(batch,(.096,y,.705),(.008,.021,.005),hair,8)
        ellipsoid(batch,(.105,0,.611),(.010,.024,.006),tuple(c*.58 for c in skin),8)
        if outfit=='Harbor':
            for z in (.19,.245,.30,.355,.41):
                ellipsoid(batch,(.140,0,z),(.01,.007,.007),accent,8)
        if outfit in ('Marina','Harbor'):
            ellipsoid(batch,(-.121,0,.255),(.079,.119,.160),accent)
            for y in (-.092,.092):
                ellipsoid(batch,(.099,y,.356),(.028,.018,.115),accent,8)
    elif part=='Arm':
        profile(batch,skin,[(-.30,.042,.044),(-.26,.052,.05),(-.12,.064,.059),(-.045,.065,.059)])
        profile(batch,shirt,[(-.165,.066,.065),(-.143,.075,.069),(-.036,.079,.075),(.019,.060,.057)])
    elif part=='Forearm':
        profile(batch,skin,[(-.283,.030,.021),(-.254,.045,.027),(-.211,.041,.030),
                            (-.183,.031,.029),(-.087,.053,.047),(-.015,.045,.044),(.016,.034,.035)])
    elif part=='Thigh':
        profile(batch,skin,[(-.431,.056,.055),(-.388,.070,.063),(-.22,.081,.078),(-.133,.09,.088)])
        profile(batch,shorts,[(-.233,.091,.086),(-.202,.101,.092),(-.061,.106,.096),(.027,.084,.080)])
    elif part=='Shin':
        profile(batch,skin,[(-.405,.037,.04),(-.343,.043,.044),(-.213,.060,.06),(-.105,.069,.065),
                            (-.033,.058,.056),(.014,.05,.05)])
    elif part=='Shoe':
        for low,high,color in [(-.074,-.052,(.48,.45,.38)),(-.052,.018,accent)]:
            rings(batch,[(low,.051,0,.128,.058),(low+.009,.052,0,.129,.061),
                         (high,.034,0,.103 if high>0 else .127,.055)],color)


def build(Batch,export):
    for outfit in OUTFITS:
        for part in PARTS:
            batch=Batch()
            model(part,outfit,batch)
            export(f'KWP_{outfit}_{part}',batch,role='pedestrian_part',collision=False,
                   metadata=dict(outfit=outfit,part=part))
    return dict(outfits=list(OUTFITS),parts=list(PARTS))
