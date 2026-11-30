"""Offline airport art, physical clearances and shared flight-surface contract."""
import json
import sys
import unittest
from collections import Counter
from pathlib import Path
from shapely import LineString, MultiPoint, Point, Polygon, union_all

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
import KeyWestAirport as airport
from GenerateKeyWestDetail import Batch
from KeyWestAirportSurfaces import GROUND, LOUNGE_DOOR, PEDESTRIANS, STAND, layout, triangulate


class AirportGeometry(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_text())
        cls.layout=layout(cls.scene)
        cls.tris=triangulate(cls.layout)
        cls.models={}
        def collect(name,b,origin,collision,**unused):
            points=[tuple(v[k]+origin[k] for k in range(3)) for v in b.vertices]
            cls.models[name]=(b,points,collision)
        airport.build(cls.scene,cls.tris,Batch,collect)

    def test_pavement_is_watertight_nonoverlapping_and_matches_query(self):
        triangles=[Polygon(t) for surfaces in self.tris.values() for t in surfaces]
        shape=union_all(triangles)
        self.assertAlmostEqual(shape.area,sum(t.area for t in triangles),places=4)
        self.assertTrue(all(t.exterior.is_ccw for t in triangles))
        self.assertEqual(len(self.layout['taxiways']),52)
        self.assertEqual(len(self.layout['aprons']),2)
        for n in range(-1079,-979):
            self.assertTrue(shape.covers(Point(n,1430)),('A3 disconnect',n))
        path=LineString([(-1075,1430),(-1127,1430),(-1127,1390),STAND])
        self.assertTrue(shape.covers(path.buffer(5.5)))
        runway=LineString(self.layout['runway']['points'])
        self.assertTrue(1462<runway.length<1465)
        for ring in self.layout['aprons']:
            self.assertTrue(shape.buffer(.0001).covers(Polygon(ring)))

    def assert_free(self,path,radius,vertical_range,exclusions=()):
        corridor=path.buffer(radius)
        for name,(batch,vertices,collision) in self.models.items():
            if not collision or name in exclusions: continue
            for ids in batch.faces:
                pts=[vertices[i] for i in ids]
                if max(p[2] for p in pts)<vertical_range[0] or min(p[2] for p in pts)>vertical_range[1]:
                    continue
                footprint=MultiPoint([(n,e) for n,e,z in pts]).convex_hull
                self.assertFalse(corridor.intersects(footprint),(name,pts))

    def test_stand_walking_route_door_and_runway_clearance(self):
        walk=LineString([(-1173,1392),(-1184,1392),(-1187,1370),LOUNGE_DOOR,(-1198,1370)])
        self.assert_free(walk,.40,(GROUND+.14,GROUND+1.88))
        self.assert_free(Point(*STAND),14.9,(GROUND+.10,GROUND+3.65))
        self.assert_free(LineString(self.layout['runway']['points']),15.25,(GROUND+.09,GROUND+4.6))
        for b in self.scene['buildings']:
            p=Polygon(b['outer'])
            self.assertFalse(p.intersects(walk.buffer(.45)),b['id'])

    def test_airport_pedestrians_fit_their_apron_routes(self):
        self.assertEqual(len(PEDESTRIANS),3)
        aprons=union_all([Polygon(r) for r in self.layout['aprons']])
        stand=Point(*STAND)
        doorway=Point(*LOUNGE_DOOR)
        buildings=[Polygon(b['outer']) for b in self.scene['buildings']]
        for outfit,label,p,q,speed,phase,scale in PEDESTRIANS:
            path=LineString([p,q])
            self.assertTrue(5<path.length<20,label)
            self.assertTrue(aprons.covers(path.buffer(.40)),label)
            self.assertGreater(path.distance(stand),15.5,label)
            self.assertGreater(path.distance(doorway),4,label)
            self.assertFalse(any(b.intersects(path.buffer(.4)) for b in buildings),label)
            self.assert_free(path,.40,(GROUND+.09,GROUND+1.93))

    def test_signs_sections_and_detailed_mesh_budget(self):
        slots=Counter()
        triangles=0
        for name,(batch,pts,physical) in self.models.items():
            self.assertEqual(physical,name!='EYW_AirfieldPaint')
            for i,ids in enumerate(batch.faces):
                slot=batch.slots[batch.face_slots[i]]
                slots[slot]+=1
                triangles+=len(ids)-2
                if slot=='KWA_Signs':
                    uvs=batch.face_uvs[i]
                    self.assertEqual(len(uvs),4)
                    self.assertGreater(Polygon(uvs).area,.035)
                    self.assertTrue(all(0<s<1 and 0<t<1 for s,t in uvs))
        self.assertEqual(set(slots),set(airport.MATERIALS))
        self.assertGreaterEqual(slots['KWA_Signs'],24)
        self.assertLess(triangles,50000)
        b,vs,_=self.models['EYW_PilotLounge']
        self.assertTrue(any(Polygon([(vs[i][0],vs[i][1]) for i in face]).covers(Point(-1198,1370))
                        for face in b.faces if all(abs(vs[i][2]-GROUND-.044)<.001 for i in face)))

    def test_legacy_shell_roofs_and_runway_paint_are_under_new_surfaces(self):
        buildings={s['id']:s for s in self.scene['buildings']}
        IDs=[('way/1483062493/0','EYW_ConcourseA'),('way/43568387/0','EYW_HangarRow'),
             ('way/305700487/0','EYW_HangarRow'),('way/305700490/0','EYW_HangarRow')]
        for key,name in IDs:
            inherited=buildings[key]
            # Sample the north facade and central roof area. Irregular attached
            # annexes on the southern terminal elevation are deliberately retained.
            ns,es=zip(*inherited['outer'])
            site=Point(max(ns)-4,(min(es)+max(es))/2)
            ceiling=inherited['ground_m']+inherited['height_m']
            batch,vertices,_=self.models[name]
            roof_polys=[]
            for ids in batch.faces:
                pts=[vertices[i] for i in ids]
                if min(v[2] for v in pts)>ceiling+.13:
                    roof_polys.append(MultiPoint([(n,e) for n,e,z in pts]).convex_hull)
            self.assertTrue(any(p.covers(site) for p in roof_polys),key)
        pavement=self.models['EYW_Pavement'][1]
        self.assertGreater(min(v[2] for v in pavement),2.105+.025)


if __name__=='__main__':
    unittest.main()
