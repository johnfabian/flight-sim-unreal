"""Verify furnishing footprints and actual deck contact on the mapped porches."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest

from shapely.geometry import LineString,MultiPoint,Polygon,box

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
import KeyWestPorchFurniture as furniture
import KeyWestResidentialStreets as houses
from KeyWestArchitecture import _Facade,_Geometry,_model
from KeyWestStreetFrontages import BUSINESS


class PorchFurniture(unittest.TestCase):
    def test_street_furnishings_fit_real_decks_and_door_approaches(self):
        c=json.loads((ROOT/'Art/KeyWestOldTown/Exports/assets.json').read_bytes())['neighborhoods']
        s=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
        stats=Counter()
        stops={v['feature'] for v in c['views']}
        named=[]
        for r in c['frontages']:
            if r['use'] in BUSINESS or r['reach']<1.45:
                continue
            b=s['buildings'][r['index']]
            m=_model(b)
            f=_Facade(None,r['q'],r['r'])
            reach=min(r['reach'],2.05)
            if min(m['top'](f.point(t,0,0)[:2]) for t in (.2,f.length-.2))-m['ground']<=3.05:
                continue
            key=int.from_bytes(hashlib.sha256(b['id'].encode()).digest()[:6],'big')
            kind=r['style']
            bays,entry=houses._bays(.20,f.length-.20,kind in ('bungalow','walkup'),kind,key,2)
            door=bays[entry][0]
            porch=houses._porch(f,m,reach,kind,door,key)
            if porch['form']=='stoop':
                continue
            post=porch['front']-.22
            items=furniture.plan(porch['start'],porch['end'],.145,post,door,key)
            if not items:
                continue
            stats['houses']+=1
            if r['feature'] in stops:
                named.append(r['street'])
            if r['feature']=='way/544420431/0':
                self.assertEqual([i.kind for i in items],['rocker','rocker','planted_table'])
                stats['truman']+=1
            floor=m['ground']+(.28 if kind=='bungalow' else .40)
            deck=box(porch['start'],.233,porch['end'],post-.115)
            doorway=box(door-.73,0,door+.73,porch['front']+.42)
            occupied=[]
            for item in items:
                g=_Geometry()
                furniture.model(_Facade(g,(0,0),(f.length,0)),item,floor,key)
                pts=[(x,-y,z) for face,_,_ in g.faces for x,y,z in face]
                hull=MultiPoint([(x,d) for x,d,z in pts]).convex_hull
                self.assertTrue(deck.contains(hull),(r['feature'],item))
                self.assertFalse(doorway.intersects(hull),r['feature'])
                self.assertFalse(any(hull.intersects(other) for other in occupied),r['feature'])
                occupied.append(hull)
                self.assertAlmostEqual(min(p[2] for p in pts),floor)
                if item.kind in ('rocker','garden_chair'):
                    self.assertGreater(max(p[2] for p in pts)-floor,.91)
                    # A seated resident's shoes must also fit behind the railing.
                    sx=item.t+.59*math.sin(item.yaw)
                    sd=item.d+.59*math.cos(item.yaw)
                    shoes=LineString([(sx+t*math.cos(item.yaw),sd-t*math.sin(item.yaw)) for t in (-.19,.19)])
                    self.assertTrue(deck.contains(shoes))
                stats[item.kind]+=1
                stats['triangles']+=g.triangles
        self.assertEqual(stats['truman'],1)
        self.assertGreater(len(named),3)
        self.assertGreater(stats['houses'],45)
        self.assertGreater(stats['garden_chair'],6)
        self.assertLess(stats['triangles'],32000)
        print('Porches:',dict(stats),'Named streets:',named)

    def test_slat_gaps_backrests_and_curved_runners(self):
        for kind in ('rocker','garden_chair'):
            g=_Geometry()
            furniture.model(_Facade(g,(0,0),(8,0)),furniture.Piece(kind,0,0,0),0,3)
            # Across the upper back, count distinct slats and open gaps.
            backs=[Polygon([(p[0],p[2]) for p in points])
                   for points,_,_ in g.faces if all(p[1]>.18 for p in points)]
            line=LineString([(-.2,.77),(.2,.77)])
            from shapely.ops import unary_union
            hits=unary_union([p.intersection(line) for p in backs if p.area>.00001])
            self.assertEqual(len(hits.geoms),5)
            ground=[p for face,_,_ in g.faces for p in face if p[2]<.06]
            extent=max(-p[1] for p in ground)-min(-p[1] for p in ground)
            self.assertGreater(extent,.74) if kind=='rocker' else self.assertLess(extent,.53)


if __name__=='__main__':
    unittest.main()
