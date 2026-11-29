"""Measure the paired west gables, porticoes and south sundeck on exported faces."""
import json
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWestDetail import Batch
import KeyWestTrumanHouse as truman
from waterfront_block import nearest


class TrumanHouse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
        b,=[b for b in scene['buildings'] if b['id']==truman.FEATURE]
        base,u,v,cls.width,cls.depth,cls.porticoes=truman.layout(b)
        def collect(name,batch,position,role,collision,metadata):
            cls.name=name
            cls.properties=(position,role,collision)
            cls.expected_pivot=(*truman.center(truman.ccw(b['outer'])),0)
            local=[]
            for n,e,z in batch.vertices:
                n+=position[0]-base[0]
                e+=position[1]-base[1]
                local.append((n*u[0]+e*u[1],n*v[0]+e*v[1],z-b['ground_m']))
            cls.faces=[([local[i] for i in face],batch.slots[slot],color)
                       for face,slot,color in zip(batch.faces,batch.face_slots,batch.colors)]
        cls.report,=truman.build(scene,Batch,collect)

    def roof(self,x,y):
        return 20-nearest(self.faces,(x,y,20),(0,0,-1))

    def test_maps_to_named_building_without_false_collision_actor(self):
        self.assertEqual(self.name,'KWO_TrumanLittleWhiteHouse')
        self.assertEqual(self.properties,(self.expected_pivot,'historic_house',True))
        self.assertLess(self.report['triangles'],15_000)

    def test_mapped_west_porches_are_open_below_shed_roofs(self):
        for left,right,front in self.porticoes:
            x=left+(right-left)*.31
            entrance=nearest(self.faces,(x,front+1.0,1.75),(0,-1,0))
            self.assertAlmostEqual(entrance,front+1-self.depth,delta=.18)
            self.assertTrue(3.05 < self.roof(x,front-.5) < 3.38)
            self.assertGreater(self.roof((left+right)/2,self.depth-1.50)
                               -self.roof(left,self.depth-1.50),1.15)

    def test_three_chimneys_and_one_story_south_sundeck(self):
        upper=self.width-3.05
        half=self.depth/2
        for x,y in ((4.15,half-.20),(upper-4.0,half+.20),(upper*.51,half-3.9)):
            self.assertGreater(self.roof(x,y)-self.roof(x+1.4,y),.88)
        self.assertAlmostEqual(self.roof(self.width-1.05,half),3.80,delta=.025)
        self.assertGreater(self.roof(self.width-5,half),9.5)


if __name__=='__main__':
    unittest.main()
