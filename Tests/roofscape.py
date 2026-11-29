"""Run with ordinary Python; no Blender, editor or game process is required."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
import KeyWestRoofscape as roofs
from GenerateKeyWestDetail import Batch
from KeyWestArchitecture import _Geometry, _area, _in_shape, _model
from KeyWestShells import _normal


class RoofscapeTests(unittest.TestCase):
    def test_dormer_and_monitor_respect_courtyards_and_roof_normals(self):
        rect = [(0,0),(30,0),(30,22),(0,22)]
        courtyard = [(1,1),(3,1),(3,3),(1,3)]
        for broad in (False,True):
            b = dict(id='fixture',outer=rect,holes=[courtyard],ground_m=2,height_m=6.5,
                     kind='house',roof_shape='flat' if broad else 'gable')
            model = _model(b)
            g = _Geometry()
            self.assertTrue(roofs._roof_element(g,model,0,broad))
            for points,mat,color in g.faces:
                for p in points:
                    self.assertTrue(_in_shape(p[:2],(rect,[courtyard])))
                if mat=='KWD_Roof':
                    self.assertGreater(_normal(points)[2],0)
            # A courtyard cannot lie entirely inside a proposed dormer either.
            self.assertFalse(roofs._inset_ok([(.5,.5),(4,.5),(4,4),(.5,4)],model))

    def test_projected_canopies_leave_short_or_obstructed_walls_alone(self):
        b = dict(id='house',outer=[(0,0),(16,0),(16,10),(0,10)],ground_m=2,
                 height_m=5.5,kind='house')
        s = dict(buildings=[b],land_polygons=[dict(outer=[(-30,-30),(30,-30),(30,30),(-30,30)])])
        model=_model(b)
        # Duplicate footprint encloses every wall and violates the neighbour setback.
        blocked=roofs._Safety(dict(s,buildings=[b,b]))
        self.assertFalse(roofs._facades(_Geometry(),model,16,blocked,0,False))
        clear=roofs._Safety(s)
        g = _Geometry()
        stats=roofs._facades(g,model,16,clear,0,False)
        self.assertGreater(stats['side_windows'],0)
        self.assertEqual(stats['side_galleries'],1)
        self.assertEqual(stats['side_facades'],1)

    def test_actual_landmark_is_anchored_closed_and_faces_up(self):
        scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_text(encoding='utf-8-sig'))
        b=next(b for b in scene['buildings'] if b['id']==roofs.MUSEUM)
        records=[]
        def emit(name,batch,**options):
            records.append((name,batch,options))
        report=roofs._custom_house(b,Batch,emit)
        name,batch,options=records[0]
        self.assertEqual(name,'KWD_CustomHouseMuseum')
        self.assertTrue(options['collision'])
        roofs_area=0
        for face,slot in zip(batch.faces,batch.face_slots):
            points=[batch.vertices[i] for i in face]
            self.assertEqual(len(set(points)),len(face))
            normal = _normal(points)
            self.assertGreater(math.hypot(*normal),.000001)
            if batch.slots[slot]=='KWX_Terracotta':
                self.assertGreater(normal[2],0)
                roofs_area+=normal[2]/2
        # Includes the original footprint plus the two crossing gables.
        self.assertGreaterEqual(roofs_area,abs(_area(b['outer']))-.005)
        center=options['position'][:2]
        self.assertTrue(_in_shape(center,(b['outer'],b['holes'])))
        self.assertGreater(report['position_m'][2],b['ground_m']+b['height_m']+10)


if __name__=='__main__':
    unittest.main()
