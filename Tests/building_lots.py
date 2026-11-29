"""Check the actual revised Key West lots against independent geometry and art."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest

from shapely.geometry import LineString, Point, Polygon
from shapely.strtree import STRtree

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
import KeyWestBuildingLots as lots
import KeyWestStreetFrontages as streets
from GenerateKeyWestDetail import Batch
from KeyWestArchitecture import _Facade, _Geometry, _model


class BuildingLots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
        catalog=json.loads((ROOT/'Art/KeyWestOldTown/Exports/assets.json').read_bytes())
        cls.grounds=catalog['street']
        cls.result=streets.build(cls.scene,cls.grounds,Batch,lambda *args,**kwargs:None)
        cls.rows=cls.result['frontages']
        cls.views=catalog['neighborhoods']['views']

    def test_rebuilt_elevations_leave_existing_cameras_and_rooflines_intact(self):
        stats=self.result['lot_details']
        self.assertEqual(json.loads(json.dumps(self.result['views'])),self.views)
        self.assertGreater(stats['side_elevations'],315)
        self.assertGreater(stats['side_windows'],1000)
        self.assertGreater(stats['bahama_shutters'],400)
        self.assertEqual(stats['side_elevations'],stats['downpipes'])
        self.assertGreater(stats['meter_boxes'],160)
        self.assertGreater(stats['planting_beds'],110)
        self.assertLess(self.result['triangles'],300000)
        samples={v['feature'] for v in self.views}
        for r in self.rows:
            if r['feature'] in samples:
                self.assertGreater(r['lot']['forecourt_depth_m'],1.)
            for s in r['lot']['sides']:
                f=_Facade(None,s['q'],s['r'])
                self.assertTrue(streets.on_frontage([f.point(.35,.11,3.3),f.point(1.,.13,4.1)],r))

    def test_footprints_roads_trees_walkers_and_other_lots_are_clear(self):
        obstacles=[Polygon(b['outer'],b['holes']) for b in self.scene['buildings']]
        for group in ('roads','runways','piers'):
            obstacles.extend(LineString(r['points']).buffer(r['width_m']*.5)
                             for r in self.scene[group] if len(r['points'])>1)
        obstacles.extend(LineString([r['start'][:2],r['end'][:2]]).buffer(.40)
                         for r in self.grounds['pedestrians'])
        canopy=json.loads((ROOT/'Art/KeyWestHarbour/Data/canopy.json').read_bytes())
        obstacles.extend(Point(*r['position_m'][:2]).buffer(.39) for r in self.grounds['foliage']+canopy['placements'])
        index=STRtree(obstacles)
        shapes=[]
        owners=[]
        for r in self.rows:
            f=_Facade(None,r['q'],r['r'])
            local=[f.strip(.18,f.length-.18,.065,r['reach'])]
            d=r['lot']['forecourt_depth_m']
            if d:
                local.append(f.strip(.30,f.length-.30,.08,d))
            for side in r['lot']['sides']:
                f=_Facade(None,side['q'],side['r'])
                local.append(f.strip(.145,f.length-.145,.055,side['reach']))
            for j,poly in enumerate(local):
                shape=Polygon(poly)
                if j:  # Original fronts already have their own placement test.
                    self.assertEqual(len(index.query(shape,predicate='intersects')),0,(r['feature'],j))
                shapes.append(shape)
                owners.append(r['feature'])
        index=STRtree(shapes)
        for i,shape in enumerate(shapes):
            self.assertFalse([owners[j] for j in index.query(shape,predicate='intersects') if owners[j]!=owners[i]],
                             owners[i])

    def test_sash_sits_inside_reveal_and_louvers_stay_below_eaves(self):
        for r in self.rows:
            b=self.scene['buildings'][r['index']]
            m=_model(b)
            for side in r['lot']['sides'][:1]:
                g=_Geometry()
                f=_Facade(g,side['q'],side['r'])
                count,hoods,_=lots.side_elevation(f,m,r['style'],7,side['reach'])
                panes=[face for face,slot,_ in g.faces if slot==lots.GLASS and len(face)==4]
                self.assertGreater(count,0)
                self.assertEqual(len(panes),count)
                for poly in panes:
                    for x,y,z in poly:
                        depth=(x-f.q[0])*f.n[0]+(y-f.q[1])*f.n[1]
                        self.assertAlmostEqual(depth,.068,places=5)
                        self.assertLess(z,m['top']((x-depth*f.n[0],y-depth*f.n[1])))
                self.assertTrue(side['reach']>.52 or hoods==0)
                for face,slot,_ in g.faces:
                    for x,y,z in face:
                        t=(x-f.q[0])*f.u[0]+(y-f.q[1])*f.u[1]
                        depth=(x-f.q[0])*f.n[0]+(y-f.q[1])*f.n[1]
                        self.assertTrue(.14<=t<=f.length-.14,(r['feature'],t))
                        self.assertLessEqual(depth,side['reach']+.0001)
                        self.assertGreaterEqual(z,m['ground']-.0001)

    def test_ground_panels_face_up_and_bed_leaves_leave_a_clear_walk(self):
        sides=Counter()
        for r in self.rows:
            d=r['lot']['forecourt_depth_m']
            if not d:
                continue
            g=_Geometry()
            f=_Facade(g,r['q'],r['r'])
            b=self.scene['buildings'][r['index']]
            key=int.from_bytes(hashlib.sha256(b['id'].encode()).digest()[:6],'big')
            details=lots.forecourt(f,_model(b),r,r['style'],key,d)
            sides.update(details)
            for face,slot,tint in g.faces:
                points=[((x-f.q[0])*f.u[0]+(y-f.q[1])*f.u[1],(x-f.q[0])*f.n[0]+(y-f.q[1])*f.n[1],z) for x,y,z in face]
                self.assertTrue(all(.299<=t<=f.length-.299 and .079<=p<=d+.001 for t,p,z in points))
                if slot==lots.LEAF:
                    self.assertGreater(min(p for t,p,z in points),r['reach'])
                if slot in (lots.PAVING,lots.BRICK,lots.SOIL) and all(math.isclose(p[2],b['ground_m']+.052) for p in points):
                    a,c,e=face[:3]
                    self.assertGreater((c[0]-a[0])*(e[1]-a[1])-(e[0]-a[0])*(c[1]-a[1]),0)
        for key in sides:
            self.assertEqual(sides[key],self.result['lot_details'][key])


if __name__=='__main__':
    unittest.main()
