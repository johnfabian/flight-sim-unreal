"""Actual facade geometry: coverage, recessed sash, porch openings and envelopes."""
import math
from pathlib import Path
import sys
import unittest

from shapely.geometry import Point,Polygon

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Art'))
from KeyWestArchitecture import _Facade,_Geometry,_model,WALL_PALETTE
import KeyWestResidentialStreets as houses


def fixture(width=9.6,height=4.8,kind='house',zone='old_town',key=7,tier=1,reach=2.05):
    b=dict(id='way/residential-test',outer=[(0,0),(width,0),(width,8.),(0,8.)],
           ground_m=2.,height_m=height,zone=zone,kind=kind)
    m=_model(b)
    m['street_reach_m']=reach
    g=_Geometry()
    f=_Facade(g,(0,0),(width,0))
    family=houses.decorate(g,b,m,f,key,tier)
    return g,m,f,family


def front_hits(g,x,z):
    """Actual material and depth of front-facing coplanar XZ quads."""
    result=[]
    for points,mat,col in g.faces:
        if max(p[1] for p in points)-min(p[1] for p in points)>.0001:
            continue
        p=Polygon([(q[0],q[2]) for q in points])
        if p.area>.00001 and p.contains(Point(x,z)):
            result.append((round(-points[0][1],4),mat))
    return sorted(result,reverse=True)


class ResidentialStreets(unittest.TestCase):
    def test_rotated_irregular_front_meets_its_shell_palette_and_corner_clearance(self):
        b={'outer':[(6.,4.),(15.,7.),(14.,14.),(9.,13.),(7.,16.),(3.,10.)],
           'height_m':5.5,'ground_m':2.,'zone':'old_town'}
        paints=set()
        for i,code in enumerate(WALL_PALETTE):
            g=_Geometry()
            f=_Facade(g,*b['outer'][:2])
            m=dict(_model(b),wall_color=code,street_reach_m=2.05)
            houses.decorate(g,b,m,f,17,2)
            color=houses.SHELL_PAINT[code]
            self.assertTrue(any(mat==houses.WOOD and tint==color for pts,mat,tint in g.faces))
            paints.add(color)
            for pts,_,_ in g.faces:
                for x,y,z in pts:
                    delta=(x-f.q[0],y-f.q[1])
                    along=sum(a*c for a,c in zip(delta,f.u))
                    out=sum(a*c for a,c in zip(delta,f.n))
                    self.assertTrue(.179<=along<=f.length-.179)
                    self.assertTrue(-.001<=out<=2.051)
        self.assertEqual(len(paints),5)

    def test_family_follows_footprint_height_district_and_survey(self):
        cases=[
            (dict(width=6.5), 'cigar_cottage'),
            (dict(),'single_gallery'),
            (dict(width=14.0,height=6.75,key=12),'eyebrow'),
            (dict(height=9.),'double_gallery'),
            (dict(zone='new_town'),'bungalow'),
            (dict(height=10.,kind='apartments',zone='new_town'),'walkup'),
        ]
        for kw,family in cases:
            with self.subTest(family=family):
                self.assertEqual(fixture(**kw)[3],family)

    def test_window_is_a_true_opening_in_the_cladding(self):
        g,_,_,_=fixture(width=9.6,key=7,reach=.31)
        # Four bays. Probe the left window and one of its deep side reveals.
        c=.2+(9.6-.4)/8
        probes=front_hits(g,c+.19,3.36)
        self.assertEqual(probes,[(.064,houses.GLASS)])
        self.assertGreater(.145-probes[0][0],.079)
        wall=front_hits(g,c,3.0)
        self.assertIn((.145,houses.WOOD),wall)
        self.assertTrue(any(abs(p[0]-(c+.55))<.001 and abs(p[1]+.064)<.001
                            for points,_,_ in g.faces for p in points))

    def test_gallery_stairs_lead_into_open_bay(self):
        g,_,f,_=fixture(key=7)
        entry=.2+(1+.5)*(f.length-.4)/4
        post_depth=2.05-.38-.08-.14
        blocking=[m for depth,m in front_hits(g,entry,2.+1.05) if depth>post_depth-.21]
        self.assertFalse(blocking)
        self.assertTrue(any(abs(p[1]+2.05)<.001 and abs(p[0]-entry)<.59 and 2<p[2]<2.28
                            for pts,_,_ in g.faces for p in pts))

    def test_built_porch_shapes_and_shaded_wall_follow_the_actual_overhang(self):
        outlines={}
        for variant in range(5):
            key=variant<<13
            g,m,f,kind=fixture(width=12.,key=key,tier=1)
            bays,entry=houses._bays(.2,f.length-.2,False,kind,key,1)
            spec=houses._porch(f,m,2.05,kind,bays[entry][0],key)
            metal=[p for points,mat,_ in g.faces if mat==houses.METAL for p in points]
            lo=min(p[0] for p in metal)
            hi=max(p[0] for p in metal)
            depth=max(-p[1] for p in metal)
            outlines[spec['form']]=(hi-lo,depth)
            self.assertAlmostEqual(depth,spec['front'])
            self.assertLess(spec['start']+.75,bays[entry][0])
            self.assertGreater(spec['end']-.75,bays[entry][0])
            # Only the wall beneath the actual roof is ambient-tinted.
            tint=tuple(c*.64 for c in houses.SHELL_PAINT[m['wall_color']])
            panels=[pts for pts,mat,col in g.faces if mat==houses.WOOD and col==tint]
            self.assertTrue(panels)
            self.assertGreaterEqual(min(p[0] for pts in panels for p in pts),lo-.0001)
            self.assertLessEqual(max(p[0] for pts in panels for p in pts),hi+.0001)
            if spec['form']=='return':
                l,r=spec['wing']
                wing_depths=[-p[1] for p in metal if l<=p[0]<=r and abs(p[0]-(l+r)*.5)>.001]
                self.assertTrue(any(abs(d-spec['front']*.63)<.001 for d in wing_depths))
        self.assertGreater(outlines['full'][0],outlines['offset'][0]+2.)
        self.assertGreater(outlines['offset'][0],outlines['stoop'][0]+1.)
        self.assertGreater(outlines['deep'][1],outlines['full'][1]+.10)

    def test_built_door_and_windows_vary_in_position_spacing_and_number(self):
        doors=set()
        signatures=set()
        counts=set()
        for seed in range(16):
            key=(seed%4<<5)|((seed//4)<<8)
            g,_,f,kind=fixture(width=11.8,key=key)
            bays,entry=houses._bays(.2,f.length-.2,False,kind,key,1)
            positions=[round(c,2) for c,_ in bays]
            signatures.add(tuple(positions))
            doors.add(round(positions[entry]/f.length,1))
            counts.add(len(bays))
            built=[p for pts,mat,col in g.faces if mat==houses.WOOD and col==houses.SHUTTERS[(key//17)%len(houses.SHUTTERS)]
                   and min(q[2] for q in pts)>2.39 and min(q[2] for q in pts)<2.41
                   and all(abs(q[1]+.064)<.00001 for q in pts) for p in pts]
            self.assertTrue(built)
            self.assertAlmostEqual((min(p[0] for p in built)+max(p[0] for p in built))*.5,bays[entry][0])
        self.assertGreaterEqual(len(doors),4)
        self.assertGreaterEqual(len(signatures),4)
        self.assertGreaterEqual(len(counts),2)

    def test_known_legacy_porch_keeps_its_ground_volume(self):
        b=dict(id='example',outer=[(0,0),(11,0),(11,8),(0,8)],ground_m=2,
               height_m=5,zone='old_town',kind='house')
        g=_Geometry()
        model=dict(_model(b),street_reach_m=2.05,street_legacy_porch=True)
        houses.decorate(g,b,model,_Facade(g,(0.,0.),(11.,0.)),6,2)
        self.assertLessEqual(max(-p[1] for pts,_,_ in g.faces for p in pts),.75)

    def test_clearance_and_triangle_budget(self):
        for width in (3.1,4.3,7.,10.5,18.2,29.):
            for reach in (.24,.30,.80,1.44,1.45,2.05):
                for height in (3.05,4.5,6.75,10.):
                    for tier in (0,1,2):
                        g,_,_,family=fixture(width=width,height=height,reach=reach,tier=tier,key=19)
                        if width<3.6 or reach<.30:
                            self.assertFalse(family)
                        if not family:
                            self.assertEqual(len(g.faces),0)
                            continue
                        self.assertLess(g.triangles,3200)
                        for pts,mat,col in g.faces:
                            self.assertIn(mat,(houses.WOOD,houses.METAL,houses.GLASS,houses.PLASTER))
                            # Sum of fan triangle areas over the actual polygon.
                            normal=[sum((a[(j+1)%3]-b[(j+1)%3])*(a[(j+2)%3]+b[(j+2)%3])
                                        for a,b in zip(pts,pts[1:]+pts[:1])) for j in range(3)]
                            self.assertGreater(math.hypot(*normal),1e-7)
                            for x,y,z in pts:
                                self.assertGreaterEqual(x,.18-.001)
                                self.assertLessEqual(x,width-.18+.001)
                                self.assertLessEqual(-y,reach+.001)
                                self.assertGreaterEqual(z,2-.001)


if __name__=='__main__':
    unittest.main()
