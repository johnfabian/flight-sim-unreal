"""Check the two named blocks, accessible frontages and aerial-guided planting."""
import json
import math
from pathlib import Path
import sys
import unittest
from shapely.geometry import LineString,Point,Polygon
from shapely.ops import unary_union
from shapely.strtree import STRtree

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
import KeyWestOldTownStreet as street
import OldTownApproachCanopy as approach


class OldTownStreetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=json.loads(street.SCENE.read_bytes())
        cls.survey=street.survey(cls.scene)
        cls.plan=street.ground_plan(cls.scene)
        cls.patches={}
        for _,_,points,group in cls.plan['faces']:
            if group=='curb':continue
            cls.patches.setdefault(group,[]).append(Polygon([p[:2] for p in points]))
        cls.ground={k:unary_union(v) for k,v in cls.patches.items()}

    def test_named_blocks_and_inferred_roof_respect_existing_walls_and_lanes(self):
        counts=[]
        buildings=[Polygon(b['outer'],b.get('holes',[])) for b in self.scene['buildings']]
        for b in self.survey['blocks']:
            counts.append(sum(b.covers(p.representative_point()) for p in buildings))
        self.assertEqual(counts,[6,8])
        kino=Polygon(street.KINO_OUTER)
        self.assertTrue(kino.is_valid)
        self.assertTrue(self.survey['area'].covers(kino))
        self.assertGreater(kino.distance(self.survey['lanes']),1.30)
        self.assertGreater(kino.area,2000)
        self.assertFalse(any(p.intersects(kino) for p in buildings))
        self.assertGreater(self.ground['brick'].area,590)

    def test_walking_circuits_stay_on_real_pavement_and_clear_each_other(self):
        routes=self.plan['pedestrians']
        port=street.waterfront.layout(self.scene)
        waterside=unary_union([Polygon([p[:2] for p in xyz]) for kind,_,xyz in port['faces']
                              if kind=='walk' and xyz[0][2]==2.132])
        fixtures=unary_union([Polygon(street.waterfront.oriented(o['n'],o['e'],o['angle'],o['length'],o['width']))
                              for o in port['objects']])
        parked=unary_union([Polygon(street.waterfront.oriented(o['n'],o['e'],o['angle'],o['length'],o['width']))
                            for o in self.plan['cars']])
        footprints=[LineString([r['start'][:2],r['end'][:2]]) for r in routes]
        self.assertEqual({r['street'] for r in routes},street.PERIMETER|{'Mallory Square waterfront'})
        self.assertGreaterEqual(len(routes),35)
        for i,(route,path) in enumerate(zip(routes,footprints)):
            waterfront=route['street']=='Mallory Square waterfront'
            pavement=waterside if waterfront else self.ground['walk']
            self.assertTrue(pavement.covers(path.buffer(.30)),route)
            self.assertGreater(path.distance(fixtures),.4)
            self.assertGreater(path.distance(parked),.4)
            self.assertEqual(route['start'][2],2.155 if waterfront else 2.12)
            self.assertTrue(6<=path.length<=18)
            self.assertTrue(all(path.distance(other)>1.14 for other in footprints[:i]))

    def test_frontages_have_continuous_level_thresholds_and_drop_at_corners(self):
        walk=self.ground['walk']
        self.assertGreater(walk.area,1800)
        self.assertLess(walk.symmetric_difference(self.survey['walk']).area,.09)
        for footprint in ['way/878225346/0','way/878225347/0','way/495332226/0']:
            b=next(b for b in self.scene['buildings'] if b['id']==footprint)
            p=Polygon(b['outer'],b.get('holes',[]))
            self.assertGreater(p.boundary.intersection(walk.buffer(.02)).length,4,footprint)
        heights={round(p[2],3) for _,_,v,g in self.plan['faces'] if g=='walk' for p in v}
        self.assertIn(2.057,heights)
        self.assertIn(2.120,heights)
        for _,_,points,group in self.plan['faces']:
            if group=='curb':
                self.assertLessEqual(math.dist(points[0],points[1]),1.801)
        for g in ('walk','lane','brick','lot','patio','planting'):
            self.assertLess(self.ground[g].intersection(self.survey['walls']).area,.01,g)
        self.assertLess(self.ground['walk'].intersection(self.survey['lanes']).area,.01)
        self.assertFalse(self.ground['walk'].is_empty)
        self.assertGreater(self.plan['covers'],0)
        self.assertGreater(self.plan['patio_m2'],40)

    def test_cars_are_grounded_in_the_photographed_parking_court(self):
        occupied=[]
        self.assertGreaterEqual(len(self.plan['cars']),3)
        for o in self.plan['cars']:
            p=Polygon(street.waterfront.oriented(o['n'],o['e'],o['angle'],o['length'],o['width']))
            self.assertTrue(self.ground['lot'].covers(p))
            self.assertTrue(self.survey['lanes'].disjoint(p))
            self.assertEqual(o['z'],2.057)
            self.assertTrue(all(p.distance(q)>.40 for q in occupied))
            occupied.append(p)
        for o in self.plan['grates']:
            p=Polygon(street.waterfront.oriented(o['n'],o['e'],o['angle'],o['length'],o['width']))
            self.assertTrue(self.survey['lanes'].covers(p))
            self.assertGreaterEqual(p.distance(self.survey['walk']),.01)

    def test_saved_crown_bounds_and_native_color_support(self):
        crowns=[]
        self.assertGreaterEqual(len(self.plan['foliage']),3)
        for tree in self.plan['foliage']:
            p=Point(*tree['position_m'][:2])
            disk=p.buffer(tree['radius_m'])
            self.assertTrue(self.survey['area'].covers(p))
            self.assertGreaterEqual(p.distance(self.survey['walls'])-tree['radius_m'],.34)
            self.assertGreaterEqual(p.distance(self.survey['lanes'])-tree['radius_m'],.16)
            self.assertTrue(all(disk.disjoint(q) for q in crowns))
            self.assertGreaterEqual(tree['green_samples'],4)
            self.assertTrue(self.ground['planting'].covers(p))
            crowns.append(disk)

    def test_approach_shade_is_visible_in_all_four_neighborhoods(self):
        additions=self.plan['approach_trees']
        self.assertGreaterEqual(len(additions),40)
        self.assertEqual({r['asset'] for r in additions},
                         {'KWH_GumboLimbo','KWH_ShadeCrown','KWH_Seagrape'})
        self.assertGreaterEqual(sum(r['radius_m']>=4 for r in additions),25)
        for name,n,e,reach,limit in approach.GARDENS:
            local=[r for r in additions if r['zone']==name]
            self.assertGreaterEqual(len(local),4,name)
            self.assertLessEqual(len(local),limit,name)
            for r in local:
                self.assertLessEqual(math.hypot(r['position_m'][0]-n,r['position_m'][1]-e),reach+2.0)
        images=approach.native_images(approach.extent())
        for r in additions:
            n,e,z=r['position_m']
            self.assertEqual(z,self.scene['terrain']['land_height_m'])
            self.assertGreaterEqual(r['green_samples'],5)
            self.assertEqual(approach.leaf_support(images,n,e),r['green_samples'])

    def test_mature_crowns_clear_roofs_streets_water_and_earlier_planting(self):
        crowns=[Point(*r['position_m'][:2]).buffer(r['radius_m']) for r in self.plan['foliage']]
        _,existing=street.inherited_crowns(approach.extent())
        solids=[Polygon(b['outer'],b['holes']) for b in self.scene['buildings']]
        solids.append(Polygon(street.KINO_OUTER))
        solids.extend(LineString(s['points']).buffer(s['width_m']/2) for s in self.scene['roads']+self.scene['piers'])
        solids.extend(existing+crowns)
        index=STRtree(solids)
        land=unary_union([Polygon(g['outer'],g['holes']) for g in self.scene['land_polygons']])
        previous=[]
        for r in self.plan['approach_trees']:
            center=Point(*r['position_m'][:2])
            radius=r['radius_m']
            self.assertGreaterEqual(center.distance(solids[index.nearest(center)])-radius,.69)
            self.assertTrue(land.covers(center.buffer(radius+.68)))
            for p,other_radius in previous:
                self.assertGreaterEqual(center.distance(p)-radius-other_radius,1.249)
            previous.append((center,radius))

    def test_alley_ground_and_tree_wells_meet_at_grade(self):
        # Back-projected centers of the shadow ghosts from the first in-game
        # review. These receive real ground instead of duplicated aerial shadows.
        soil=unary_union([self.ground[k] for k in ('service_yard','alley_bed','planting')])
        for n,e in [(-605.74,-3644.85),(-609.12,-3640.42),(-622.14,-3631.67),
                    (-633.08,-3620.89),(-641.29,-3616.82)]:
            self.assertTrue(soil.covers(Point(n,e)),(n,e))
        grade={p[2] for _,_,v,g in self.plan['faces'] if g in ('planting','patio','alley_bed','service_yard') for p in v}
        self.assertEqual(grade,{2.016})
        self.assertLess(soil.intersection(self.survey['lanes']).area,.01)
        self.assertLess(soil.intersection(self.survey['walls']).area,.01)


if __name__=='__main__':
    unittest.main()
