"""Check city integration using the same footprints and street polygons as the map."""
import json
import math
from collections import Counter
from pathlib import Path
import sys
import unittest
from shapely.geometry import LineString,Polygon
from shapely.strtree import STRtree

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
import KeyWestStreetFrontages as streets
from KeyWestArchitecture import _Facade,_Geometry,_model


class CityFrontages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
        data=json.loads((ROOT/'Art/KeyWestOldTown/Exports/assets.json').read_bytes())
        cls.ground=data['street']
        cls.generated=data['neighborhoods']
        cls.fronts=cls.generated['frontages']

    def test_edition_reaches_each_district_and_preserves_special_buildings(self):
        names={name for name,_,_ in streets.DISTRICTS}
        self.assertEqual({r['district'] for r in self.fronts},names)
        self.assertEqual(len(self.fronts),len({r['feature'] for r in self.fronts}))
        self.assertFalse(streets.exclusions()&{r['feature'] for r in self.fronts})
        self.assertEqual(self.generated['styles'],dict(Counter(r['style'] for r in self.fronts)))
        self.assertEqual({v['district'] for v in self.generated['views']},names)
        self.assertTrue(all(v['feature'] in {r['feature'] for r in self.fronts} for v in self.generated['views']))
        self.assertEqual(self.generated['triangles'],sum(r['triangles'] for r in self.fronts))

    def test_frontage_clearance_includes_the_existing_walking_routes_and_kino(self):
        from KeyWestOldTownStreet import KINO_OUTER
        obstacles=[Polygon(KINO_OUTER)]+[LineString([r['start'][:2],r['end'][:2]]).buffer(.4)
                                       for r in self.ground['pedestrians']]
        obstacles.extend(Polygon(b['outer'],b['holes']) for b in self.scene['buildings'])
        index=STRtree(obstacles)
        fronts=[]
        for r in self.fronts:
            f=_Facade(None,r['q'],r['r'])
            shape=Polygon(f.strip(.18,f.length-.18,.065,r['reach']))
            self.assertEqual(len(index.query(shape,predicate='intersects')),0,r['feature'])
            fronts.append(shape)
        index=STRtree(fronts)
        for i,shape in enumerate(fronts):
            self.assertEqual(list(index.query(shape,predicate='overlaps')),[],self.fronts[i]['feature'])

    def test_only_decoration_on_the_selected_wall_is_replaced(self):
        row=dict(q=(3.,7.),r=(15.,16.))
        facade=_Facade(_Geometry(),row['q'],row['r'])
        self.assertTrue(streets.on_frontage([facade.point(t,d,z) for t,d,z in ((1,0,2),(3,0,2),(3,1.5,5))],row))
        for outside in ((-1,.2,2),(facade.length+1,.2,2),(3,-.11,5),(3,3,5)):
            points=[facade.point(1,.2,2),facade.point(2,.2,2),facade.point(*outside)]
            self.assertFalse(streets.on_frontage(points,row))

    def test_review_cameras_see_the_whole_frontage_and_frame_roof_and_steps(self):
        fronts={r['feature']:r for r in self.fronts}
        buildings=self.scene['buildings']
        footprints=[Polygon(b['outer'],b['holes']) for b in buildings]
        index=STRtree(footprints)
        views=streets.review_views(self.scene,self.fronts)
        self.assertEqual(len(views),len(streets.DISTRICTS))
        self.assertGreaterEqual(len({fronts[v['feature']]['style'] for v in views}),7)
        for view in views:
            with self.subTest(district=view['district']):
                row=fronts[view['feature']]
                f=_Facade(None,row['q'],row['r'])
                eye,look=view['eye'],view['look']
                left=f.point(.15,.12,0)
                right=f.point(f.length-.15,.12,0)
                sight=Polygon([eye[:2],left[:2],right[:2]])
                self.assertEqual(len(index.query(sight,predicate='intersects')),0)
                forward=[(b-a)/math.dist(eye,look) for a,b in zip(eye,look)]
                fx,fy,fz=forward
                h=math.hypot(fx,fy)
                across=(fy/h,-fx/h,0.)
                up=(-fx*fz/h,-fy*fz/h,h)
                half_width=math.tan(math.radians(view['fov']/2))
                model=_model(buildings[row['index']])
                for t in (0,f.length/2,f.length):
                    for depth in (0,row['reach']):
                        for z in (model['ground'],model['ground']+model['height']+.41):
                            point=f.point(t,depth,z)
                            delta=[a-b for a,b in zip(point,eye)]
                            distance=sum(a*b for a,b in zip(forward,delta))
                            self.assertGreater(distance,0)
                            x=sum(a*b for a,b in zip(across,delta))
                            y=sum(a*b for a,b in zip(up,delta))
                            self.assertLess(abs(x),distance*half_width*.97)
                            self.assertLess(abs(y),distance*half_width*9/16*.97)


if __name__=='__main__':
    unittest.main()
