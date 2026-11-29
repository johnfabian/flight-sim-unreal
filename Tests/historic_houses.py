"""Sight lines, footprint orientation and unequal dormers on the exported house geometry."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWestDetail import Batch
import KeyWestHistoricHouses as houses
from waterfront_block import nearest


class HistoricHouses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scene = json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
        cls.scene=scene
        cls.faces, cls.dimensions, cls.world = {}, {}, {}
        def collect(name,batch,position,role,collision,metadata):
            key = metadata['osm_feature']
            b, = [b for b in scene['buildings'] if b['id']==key]
            origin,u,v,width,depth = houses.frontage(b)
            cls.world[key] = (position,houses.center(houses.ccw(b['outer'])),v,role,collision)
            cls.dimensions[key] = (width,depth)
            local = []
            for n,e,z in batch.vertices:
                n += position[0]-origin[0]
                e += position[1]-origin[1]
                local.append((n*u[0]+e*u[1],n*v[0]+e*v[1],z-b['ground_m']))
            cls.faces[key] = [([local[i] for i in face],batch.slots[slot],color)
                              for face,slot,color in zip(batch.faces,batch.face_slots,batch.colors)]
        oldtown=json.loads((ROOT/'Art/KeyWestOldTown/Exports/assets.json').read_bytes())
        cls.established=oldtown['street']['foliage']
        cls.reports = houses.build(scene,Batch,collect,existing_foliage=cls.established)

    def test_georeferenced_street_facades(self):
        self.assertEqual(set(self.faces),houses.SELECTED_IDS)
        for key,(position,pivot,inside,role,collision) in self.world.items():
            self.assertEqual(position,(*pivot,0))
            self.assertEqual(role,'historic_house')
            self.assertTrue(collision)
            sign = 1 if key==houses.AUDUBON else -1
            self.assertTrue(all(d*sign>.45 for d in inside))
        self.assertTrue(all(r['triangles']<15_000 for r in self.reports))

    def test_actual_frontage_openings_and_rear_gallery(self):
        for k,faces in self.faces.items():
            w,d = self.dimensions[k]
            # Between the posts and above the street balustrade, at eye level.
            self.assertAlmostEqual(nearest(faces,(w*.39,-1,2.13),(0,1,0)),2.90,delta=.20)
            if k==houses.AUDUBON:
                self.assertAlmostEqual(nearest(faces,(w*.39,-1,5.38),(0,1,0)),2.85,delta=.20)
                self.assertAlmostEqual(nearest(faces,(w*.39,d+1,5.38),(0,-1,0)),2.85,delta=.20)

    def test_three_distinct_front_dormers_and_audubon_rear(self):
        for k,faces in self.faces.items():
            w,d = self.dimensions[k]
            def roof(x,y):
                return 20-nearest(faces,(x,y,20),(0,0,-1))
            increments = []
            for f in (.19,.50,.81):
                # Above each dormer, normal roof remains on either side.
                front = roof(w*f,1.4)-roof(.035*w,1.4)
                self.assertGreater(front,.72)
                rear = roof(w*f,d-1.4)-roof(.035*w,d-1.4)
                if k==houses.AUDUBON:
                    self.assertGreater(rear,1.0)
                else:
                    self.assertLess(abs(rear),.05)
                increments.append(front)
            if k==houses.OLDEST:
                # The largest dormer is at the south, or increasing local X.
                self.assertLess(increments[0],increments[1]-.12)
                self.assertLess(increments[1],increments[2]-.12)

    def test_reconstructed_duval_side_office_meets_main_gable(self):
        k = houses.OLDEST
        w,d = self.dimensions[k]
        roof = 15-nearest(self.faces[k],(-.74,d*.78,15),(0,0,-1))
        self.assertTrue(3.12 < roof < 3.47,roof)
        self.assertLess(nearest(self.faces[k],(w*.5,d*.5,15),(0,0,-1)),8.10)

    def test_garden_crowns_clear_parcels_buildings_roads_and_each_other(self):
        safety=houses._Safety(self.scene)
        crowns=[(*p['position_m'][:2],p['radius_m']) for p in self.established]
        for report in self.reports:
            key=report['osm_feature']
            b,=[b for b in self.scene['buildings'] if b['id']==key]
            origin,u,v,_,_=houses.frontage(b)
            # Independent conservative bounds inside the county parcel.
            left,front,right,back = (-19.5,-3.49,19.9,26.0) if key==houses.AUDUBON else (-7.1,.30,16,54)
            foliage=report['foliage']
            self.assertGreaterEqual(len(foliage),3)
            self.assertGreaterEqual(report['garden_beds'],7)
            for tree in foliage:
                n,e,z=tree['position_m']
                r=tree['radius_m']
                x=(n-origin[0])*u[0]+(e-origin[1])*u[1]
                y=(n-origin[0])*v[0]+(e-origin[1])*v[1]
                self.assertTrue(left<x-r<x+r<right and front<y-r<y+r<back)
                ring=[(n+r*math.cos(i*math.tau/16),e+r*math.sin(i*math.tau/16)) for i in range(16)]
                self.assertTrue(safety.clear(ring,-1))
                self.assertAlmostEqual(z,b['ground_m'],delta=.02)
                self.assertTrue(all(math.hypot(n-nn,e-ee)>r+rr for nn,ee,rr in crowns))
                crowns.append((n,e,r))

    def test_walks_and_picket_entrance_have_physical_geometry(self):
        for key,x,y in ((houses.AUDUBON,-8.24,8.0),(houses.OLDEST,-3.3,1.0)):
            ground=2-nearest(self.faces[key],(x,y,2),(0,0,-1))
            self.assertAlmostEqual(ground,.066,delta=.008)
        faces=self.faces[houses.OLDEST]
        self.assertLess(nearest(faces,(-5.6,.06,.68),(0,1,0)),.60)
        self.assertGreater(nearest(faces,(-3.3,.06,.68),(0,1,0)),1.2)


if __name__=='__main__':
    unittest.main()
