"""Geometric line-of-sight checks against the actual replacement mesh."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWestDetail import Batch
from KeyWestArchitecture import _edges
import KeyWestOldTownMuseum as museum
from waterfront_block import nearest


class OldTownMuseum(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scene = json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
        b, = [b for b in scene['buildings'] if b['id'] == museum.FEATURE]
        ring = museum.ccw(b['outer'])
        base, end = max(_edges(ring),key=lambda edge:math.dist(*edge))
        cls.length = math.dist(base,end)
        along = [(end[i]-base[i])/cls.length for i in (0,1)]
        across = [-along[1],along[0]]

        def collect(name,batch,position,**kw):
            cls.position = position
            cls.replaces = kw['metadata']['replaces_mesh']
            cls.name = name
            cls.faces = []
            for face,idx,color in zip(batch.faces,batch.face_slots,batch.colors):
                pts = []
                for i in face:
                    n,e,z = batch.vertices[i]
                    n += position[0]-base[0]
                    e += position[1]-base[1]
                    pts.append((n*along[0]+e*along[1],n*across[0]+e*across[1],z-b['ground_m']))
                cls.faces.append((pts,batch.slots[idx],color))
        cls.report = museum.build(scene,Batch,collect)

    def test_swap_uses_existing_world_pivot(self):
        previous = json.loads((ROOT/'Art/KeyWestWaterfront/Exports/assets.json').read_bytes())
        prev, = [a for a in previous['assets'] if a['name']==self.replaces]
        self.assertEqual(self.name, 'KWO_CustomHouseApproach')
        self.assertEqual(tuple(prev['position_m']), self.position)
        self.assertLessEqual(self.report['triangles'], 16_000)

    def test_gallery_and_upper_wing_are_independently_set_back(self):
        x = self.length/8 * 1.5
        # From one metre outside the long waterfront side, the eye passes
        # through an open arch and reaches the rear sash/wall of the gallery.
        depth = nearest(self.faces,(x,-1,1.47),(0,1,0))
        self.assertTrue(3.35 < depth < 3.71,depth)
        self.assertAlmostEqual(nearest(self.faces,(x,-1,8.71),(0,1,0)), 4.35, delta=.25)
        roof = 40-nearest(self.faces,(x,1.20,40),(0,0,-1))
        self.assertTrue(5.0 < roof < 5.60,roof)

    def test_hipped_dormers_and_central_ridge_interrupt_skyline(self):
        def roof(x,y):
            return 40-nearest(self.faces,(x,y,40),(0,0,-1))
        for x in (7.15, self.length-7.15):
            for y in (4.5,16.5):
                self.assertGreater(roof(x,y)-roof(x+2.45,y),1.35)
        self.assertAlmostEqual(roof(self.length/2,11),23.10,delta=.02)
        self.assertGreater(roof(self.length/2,11)-roof(6.9,11),3.75)


if __name__ == '__main__':
    unittest.main()
