"""Geographic registration, visible tower asymmetry and the open Duval porch."""
import json
import sys
import unittest
from pathlib import Path

from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWestDetail import Batch
from KeyWestChurch import build, FEATURE, _frame
from waterfront_block import nearest


class StPauls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
        cls.source,=(b for b in cls.scene['buildings'] if b['id']==FEATURE)
        cls.origin,cls.u,cls.v,project=_frame(cls.source['outer'])
        def capture(name,batch,position,metadata,**options):
            cls.options=options
            cls.meta=metadata
            cls.name=name
            cls.world=[(x+position[0],y+position[1],z+position[2]) for x,y,z in batch.vertices]
            local=[(*project(q),q[2]-cls.source['ground_m']) for q in cls.world]
            cls.faces=[([local[v] for v in face],batch.slots[s],tone) for face,s,tone
                       in zip(batch.faces,batch.face_slots,batch.colors)]
        build(cls.scene,Batch,capture)

    def test_entry_faces_duval_and_collision_stays_out_of_traffic(self):
        self.assertEqual(self.name,'KWO_StPaulsChurch')
        self.assertEqual(self.meta['osm_feature'],FEATURE)
        self.assertTrue(self.options['collision'])
        self.assertEqual(self.options['role'],'historic_house')
        road=unary_union([LineString(s['points']).buffer(s['width_m']/2) for s in self.scene['roads']
                          if s['name'] in ('Eaton Street','Duval Street')])
        ground=MultiPoint([q[:2] for q in self.world if q[2]<4.4]).convex_hull
        self.assertFalse(ground.intersects(road))
        self.assertGreater(self.v[1],.78)
        self.assertLess(nearest(self.faces,(7.80,-.4,2.30),(0,1,0)),3.3)
        self.assertGreater(nearest(self.faces,(7.80,-.4,2.30),(0,1,0)),2.7)

    def test_unequal_towers_either_side_of_gable_and_cross(self):
        def peak(x,y,radius):
            return max(z for face,_,_ in self.faces for a,b,z in face
                       if abs(a-x)<radius and abs(b-y)<radius)
        self.assertGreater(peak(15,5.52,2.55),18.5)
        self.assertTrue(14.5<peak(.20,5.52,2.55)<15.6)
        self.assertTrue(15.4<peak(7.74,2.55,.48)<15.65)
        self.assertLess(self.meta['triangles'],7500)
        colors={tone for _,slot,tone in self.faces if slot=='KWQ_Glass'}
        self.assertGreaterEqual(len(colors),6)

    def test_roof_continues_across_nave_transepts_and_polygon_jogs(self):
        polygons=[Polygon([p[:2] for p in face]) for face,slot,_ in self.faces if slot=='KWO_StandingSeam']
        covered=unary_union(polygons)
        for p in ((7.54,40.),(7.54,8.),(-4.25,22.),(17.92,23.),(3.40,45.25)):
            self.assertTrue(covered.covers(Point(*p)),p)
        self.assertFalse(covered.covers(Point(-4.25,8.)))
        for x,y,target in ((7.54,39.2,14.11),(-4.15,23.70,13.05),(17.9,24.20,12.75)):
            h=30-nearest(self.faces,(x,y,30),(0,0,-1))
            self.assertAlmostEqual(h,target,delta=.022)


if __name__=='__main__':
    unittest.main()
