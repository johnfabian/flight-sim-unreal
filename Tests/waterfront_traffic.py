"""Verify harbour motion geometry and the exact NOAA mask without Unreal or network."""
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
import WaterfrontTrafficData as traffic
import KeyWestHarbourFleet as fleet_source
from PIL import Image
import numpy as np


class WaterfrontTrafficTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((traffic.OUT/'waterfront-traffic.json').read_bytes())

    def test_distance_speed_and_continuous_turns(self):
        for boat in self.data['circuits']:
            args=(*boat['center_m'],boat['yaw'],boat['half_m'],boat['radius_m'])
            lap=boat['lap_m']
            for s in [-12.,0.,2*args[-2],2*args[-2]+math.pi*args[-1],4*args[-2]+math.pi*args[-1],lap]:
                p=traffic.sample_circuit(*args,s)
                self.assertLess(math.dist(p,traffic.sample_circuit(*args,s+lap)),1e-7)
                before=traffic.sample_circuit(*args,s-.05)
                after=traffic.sample_circuit(*args,s+.05)
                self.assertAlmostEqual(math.dist(before,after),.1,places=6)

    def test_clearance_and_moorings(self):
        result=traffic.routes(json.loads(fleet_source.SCENE.read_bytes()),json.loads(fleet_source.OUTPUT.read_bytes()))
        # JSON serialisation converts the accepted position tuples to lists.
        self.assertEqual(json.loads(json.dumps(result)),{k:v for k,v in self.data.items() if k!='depth'})
        self.assertGreater(result['between_circuit_envelopes_m'],8.)
        self.assertEqual(len({r['id'] for r in result['rocking_moorings']}),5)

    def test_primary_depth_samples_and_nodata_are_distinct(self):
        depth=self.data['depth']
        for file,key in [('WaterfrontSurveyMask.png','mask_sha256'),('NOAA_2016_Waterfront.tif','clip_sha256')]:
            self.assertEqual(hashlib.sha256((traffic.OUT/file).read_bytes()).hexdigest(),depth[key])
        image=np.asarray(Image.open(traffic.OUT/'WaterfrontSurveyMask.png'))
        valid=image[:,:,1]>0
        self.assertEqual(int(valid.sum()),depth['submerged_sample_pixels'])
        self.assertTrue(np.all(image[:,:,0][~valid]==0))
        self.assertGreater(int(image[:,:,0][valid].max()),int(image[:,:,0][valid].min())+50)


if __name__=='__main__':
    unittest.main()
