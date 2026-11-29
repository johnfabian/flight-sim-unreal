"""Verify the Custom House block against the saved scene before Blender export."""
import json
import sys
import unittest
from pathlib import Path
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
import KeyWestWaterfrontStreet as street
from GenerateKeyWestDetail import Batch


class WaterfrontStreetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scene=json.loads(street.SCENE.read_text())
        cls.plan=street.layout(scene)
        cls.bounds=box(*street.REGION)
        cls.land=unary_union([Polygon(p['outer'],p['holes']).intersection(cls.bounds)
                              for p in scene['land_polygons']])
        cls.footprints=unary_union([p for b in scene['buildings']
                                    if (p:=Polygon(b['outer'],b['holes'])).intersects(cls.bounds)])
        cls.roads=unary_union([p for r in scene['roads']
                               if (p:=LineString(r['points']).buffer(r['width_m']/2,
                                      join_style='mitre',cap_style='flat')).intersects(cls.bounds)])
        resort=next(b for b in scene['buildings'] if b['id']=='relation/7265186/0')
        cls.courtyard=Polygon(resort['holes'][0])

    def test_vehicles_and_furniture_fit_entirely_on_clear_land(self):
        accepted=[]
        for obj in self.plan['objects']:
            rectangle=Polygon(street.oriented(obj['n'],obj['e'],obj['angle'],obj['length'],obj['width']))
            self.assertTrue(self.land.covers(rectangle),obj)
            self.assertGreaterEqual(self.footprints.distance(rectangle),1.4 if obj['kind']=='car' else 2.49,obj)
            self.assertGreaterEqual(self.roads.distance(rectangle),.12,obj)
            self.assertTrue(all(x.distance(rectangle)>.16 for x in accepted),obj)
            accepted.append(rectangle)
        self.assertGreaterEqual(sum(o['kind']=='car' for o in self.plan['objects']),3)

    def test_courtyard_pool_and_walk_winding(self):
        pools=[]
        for group,_,points in self.plan['faces']:
            if group=='curb': continue
            face=Polygon([p[:2] for p in points])
            self.assertGreater(face.area,.00005)
            self.assertTrue(face.exterior.is_ccw,group)
            if group=='water': pools.append(face)
        water=unary_union(pools)
        self.assertTrue(self.courtyard.buffer(-2.5).covers(water))
        self.assertGreater(water.area,170)
        self.assertLess(water.centroid.distance(Point(-706.6,-3821.8)),.2)
        self.assertTrue(water.contains(Point(-706.6,-3814.95)))
        self.assertGreater(self.plan['stone_m2'],700)
        deck_furniture=[o for o in self.plan['objects'] if o['kind'] in ('chaise','umbrella')]
        self.assertGreaterEqual(sum(o['kind']=='umbrella' for o in deck_furniture),2)
        for o in deck_furniture:
            self.assertEqual(o['z'],2.12)
            self.assertTrue(water.disjoint(Polygon(street.oriented(o['n'],o['e'],o['angle'],o['length'],o['width']))))

    def test_car_geometry_has_glazing_and_touches_the_parking_surface(self):
        o=next(obj for obj in self.plan['objects'] if obj['kind']=='car')
        batch=Batch()
        fixture=street.Fixture(batch,o)
        street.car(fixture,o,0)
        self.assertEqual(set(batch.slots),{street.STONE,street.PAINT,street.GLASS,street.METAL})
        self.assertEqual(len(batch.faces),len(batch.colors))
        self.assertAlmostEqual(min(z for _,_,z in batch.vertices),o['z'])
        self.assertGreater(max(z for _,_,z in batch.vertices)-o['z'],1.3)
        self.assertTrue(all(mat in street.MATERIALS for mat in batch.slots))

    def test_parking_court_supports_every_wheel_and_marking(self):
        parking=unary_union([Polygon([p[:2] for p in v]) for group,_,v in self.plan['faces'] if group=='parking'])
        self.assertLess(parking.intersection(self.footprints).area,.001)
        self.assertLess(parking.difference(self.land).area,.001)
        for o in self.plan['objects']:
            if o['kind']=='car':
                self.assertTrue(parking.covers(Polygon(street.oriented(
                    o['n'],o['e'],o['angle'],o['length'],o['width']))))
                self.assertEqual(o['z'],2.056)
        for group,_,v in self.plan['faces']:
            if group=='marking':
                self.assertTrue(parking.buffer(.001).covers(Polygon([p[:2] for p in v])))


if __name__=='__main__':
    unittest.main()
