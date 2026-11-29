"""Check the open museum arcade and resort courtyard against actual mesh faces."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWestDetail import Batch
from KeyWestArchitecture import _Facade, _Geometry, _edges
import KeyWestWaterfrontBlock as block


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def nearest(faces, origin, direction):
    result=math.inf
    for points,_,_ in faces:
        for b,c in zip(points[1:-1],points[2:]):
            e1,e2=sub(b,points[0]),sub(c,points[0])
            h=cross(direction,e2)
            det=dot(e1,h)
            if abs(det)<1e-9: continue
            offset=sub(origin,points[0])
            t=dot(offset,h)/det
            q=cross(offset,e1)
            u=dot(direction,q)/det
            if t>=0 and u>=0 and t+u<=1:
                distance=dot(e2,q)/det
                if distance>=0: result=min(distance,result)
    return result


class WaterfrontBuildings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_text())
        cls.sources={block.FEATURES[b['id']]:b for b in cls.scene['buildings'] if b['id'] in block.FEATURES}
        cls.faces={}
        def collect(name,batch,position,**kw):
            cls.faces[name[4:]]=[([tuple(p+offset for p,offset in zip(batch.vertices[i],position))
                                  for i in face],batch.slots[slot],color)
                                 for face,slot,color in zip(batch.faces,batch.face_slots,batch.colors)]
        cls.stats=block.make_buildings(cls.scene,Batch,collect)

    def test_central_arch_opens_onto_deep_veranda(self):
        b=self.sources['CustomHouse']
        q,r=max(_edges(block.ccw(b['outer'])),key=lambda edge:math.dist(*edge))
        f=_Facade(_Geometry(),q,r)
        width=f.length/round(f.length/4.5)
        inward=(-f.n[0],-f.n[1],0)
        mid=f.point(width*.5,1,b['ground_m']+1.47)
        rear=nearest(self.faces['CustomHouse'],mid,inward)
        self.assertGreater(rear,3.35)
        self.assertLess(rear,3.68)
        at_pier=f.point(.14,1,b['ground_m']+1.47)
        self.assertAlmostEqual(nearest(self.faces['CustomHouse'],at_pier,inward),1,places=3)

    def test_redecorating_a_street_preserves_complete_coping_and_eaves(self):
        from collections import Counter
        from KeyWestArchitecture import _model, _roof_edges, _Safety
        for roof in ('flat','gable'):
            building=dict(id='test/road-front',outer=[(4,4),(20,4),(20,14),(4,14)],
                          holes=[],kind='house',zone='old_town',roof_shape=roof,
                          ground_m=2.,height_m=5.7,source_tags={})
            scene=dict(buildings=[building],land_polygons=[dict(outer=[(-50,-50),(50,-50),(50,50),(-50,50)])])
            row=dict(feature=building['id'],q=(4,4),r=(20,4))
            removable=block.old_detail_faces(scene,frontages=[row])['KWD_Architecture_Np000_Ep000']
            edges=_Geometry()
            _roof_edges(edges,_model(building),_Safety(scene),0,Counter())
            self.assertTrue(removable)
            self.assertTrue(edges.faces)
            for points,slot,_ in edges.faces:
                self.assertNotIn((block.face_key(points),slot),removable,roof)

    def test_courtyard_roof_hole_and_tower_elevation(self):
        hole=self.sources['OpalCourtyard']['holes'][0]
        x,y=block.center(hole)
        self.assertEqual(nearest(self.faces['OpalCourtyard'],(x,y,80),(0,0,-1)),math.inf)
        top=max(p[2] for face,_,_ in self.faces['ShipwreckMuseum'] for p in face)
        self.assertAlmostEqual(top-self.sources['ShipwreckMuseum']['ground_m'],19.8,delta=.08)

    def test_central_gable_glazing_and_storehouse_vents(self):
        museum=self.faces['CustomHouse']
        bounds=self.sources['CustomHouse']['outer']
        x=(min(p[0] for p in bounds)+max(p[0] for p in bounds))/2
        y=min(p[1] for p in bounds)
        # The high central block continues to the west facade, across the
        # previous model's low hip. Probe the actual roof, away from its peak.
        height=50-nearest(museum,(x+1,y,50),(0,0,-1))
        self.assertGreater(height,23.)
        glass={col for _,mat,col in museum if mat==block.GLASS}
        self.assertGreaterEqual(len(glass),8)
        vents=[pts for pts,mat,_ in self.faces['NavalStorehouse']
               if mat=='KWQ_Hardware' and min(p[2] for p in pts)>13]
        self.assertGreaterEqual(len(vents),30)

    def test_roofs_and_replacements(self):
        self.assertEqual(len(self.stats),8)
        for name,faces in self.faces.items():
            self.assertTrue(all(len(face)>=3 and all(math.isfinite(v) for p in face for v in p) for face,_,_ in faces))
            for face,material,_ in faces:
                self.assertGreater(sum(math.sqrt(dot(cross(sub(a,face[0]),sub(b,face[0])),
                                                          cross(sub(a,face[0]),sub(b,face[0]))))
                                       for a,b in zip(face[1:-1],face[2:])),1e-10,name+' '+material)
        shells=[]
        def record(name,batch,metadata,**kw):
            shells.append(metadata['replaces_mesh'])
            self.assertEqual(set(batch.slots),set(metadata['original_slots']))
        block.filtered_shells(self.scene,Batch,record)
        self.assertEqual(shells,['KWD_City_Nm003_Em015'])


if __name__=='__main__':
    unittest.main()
