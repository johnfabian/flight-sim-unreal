"""Exercise the two photoreferenced streets, peeled original shells and true shop depth."""
import json
import math
from pathlib import Path
import sys
import unittest

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polygonize, unary_union

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWestDetail import Batch
from KeyWestOldTownBuildings import FEATURES, PILOT_IDS, SELECTED_IDS, make_buildings
from KeyWestArchitecture import _Facade, _edges
from KeyWestWaterfrontBlock import ccw
from KeyWestOldTownStreet import KINO_OUTER
import KeyWestWaterfrontBlock as waterfront
from waterfront_block import nearest


class OldTownBuildings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
        cls.objects={}
        def capture(name,batch,position,metadata,collision,**_):
            world=[tuple(x+y for x,y in zip(p,position)) for p in batch.vertices]
            faces=[([world[i] for i in f],batch.slots[s],t)
                   for f,s,t in zip(batch.faces,batch.face_slots,batch.colors)]
            cls.objects[name]=(faces,metadata,collision)
        cls.report=make_buildings(cls.scene,Batch,capture)

    def test_two_mapped_blocks_and_one_independent_aerial_mass(self):
        names={'Whitehead Street','Greene Street','Front Street','Duval Street','Fitzpatrick Street'}
        segments=[LineString(r['points']) for r in self.scene['roads'] if r['name'] in names
                  and LineString(r['points']).distance(Point(-670,-3650))<320]
        blocks=list(polygonize(unary_union(segments)))
        addresses={b['id']:Polygon(b['outer'],b['holes']) for b in self.scene['buildings']}
        found=[]
        for target,expected in [((-681,-3678),6),((-622,-3636),8)]:
            block,=[p for p in blocks if p.covers(Point(target))]
            ids=[k for k,p in addresses.items() if block.covers(p.representative_point())]
            self.assertEqual(len(ids),expected)
            found.extend(ids)
        self.assertEqual(set(found),SELECTED_IDS)
        self.assertEqual(len(self.objects),15)
        self.assertTrue(all(coll for _,_,coll in self.objects.values()))
        self.assertEqual(self.report['photo_reconstructions'],1)
        self.assertIsNone(self.objects['KWO_KinoShowroom'][1]['osm_feature'])
        self.assertTrue(Polygon(KINO_OUTER).is_valid)

    def test_glazed_displays_have_real_interiors_and_front_clearance(self):
        for id in PILOT_IDS:
            faces,_,_=self.objects['KWO_'+FEATURES[id]]
            pane,=[p for p,slot,_ in faces if slot=='KWO_DisplayGlass']
            x,y,_=pane[0]
            x1,y1,_=pane[1]
            norm=math.hypot(x1-x,y1-y)
            outward=((y1-y)/norm,(x-x1)/norm,0)
            low,high=min(p[2] for p in pane),max(p[2] for p in pane)
            eye=((x+x1)/2,(y+y1)/2,low+.89*(high-low))
            # Air to glass at the street-facing gallery. No accidental source
            # wall fills it; the rear wall is a further 2+ m behind the glass.
            start=tuple(p+1.20*n for p,n in zip(eye,outward))
            inward=tuple(-n for n in outward)
            self.assertAlmostEqual(nearest(faces,start,inward),1.2,delta=.02)
            behind=tuple(p-.07*n for p,n in zip(eye,outward))
            self.assertGreater(nearest(faces,behind,inward),1.78)
            self.assertLess(nearest(faces,behind,inward),2.19)
            self.assertGreater(len({tint for _,slot,tint in faces if slot=='KWQ_PaintedWood'}),9)
            glazing=[p for p,slot,_ in faces if slot=='KWO_RecessGlass']
            secondary=[p for p in glazing if max(v[2] for v in p)-min(v[2] for v in p)>1.]
            self.assertEqual(len(secondary),2 if id=='way/878225346/0' else 3)
            self.assertEqual(len(glazing)-len(secondary),int(id=='way/878225346/0'))
            # A clear transparent front must have real three-dimensional room
            # behind at least one upper corner, rather than a flat display panel.
            for p in secondary:
                ax,ay,az=p[0]; bx,by,_=p[1]
                top=p[2][2]
                depths=[]
                for u in (.17,.53,.81):
                    start=(ax+u*(bx-ax)-.05*outward[0],ay+u*(by-ay)-.05*outward[1],
                           az+.82*(top-az))
                    depths.append(nearest(faces,start,inward))
                self.assertGreater(max(depths),.75)
                self.assertLess(max(depths),1.0)

    def test_ground_geometry_does_not_block_the_traffic_lanes(self):
        names={'Whitehead Street','Greene Street','Front Street','Duval Street','Fitzpatrick Street'}
        roads=unary_union([LineString(r['points']).buffer(r['width_m']/2,cap_style='flat',join_style='mitre')
                           for r in self.scene['roads'] if r['name'] in names])
        for name,(faces,_,_) in self.objects.items():
            for points,slot,_ in faces:
                if min(p[2] for p in points)>2.28:continue
                poly=Polygon([p[:2] for p in points]).convex_hull
                self.assertFalse(roads.intersects(poly),name+' '+slot)

    def test_named_workshop_and_bars_have_open_fronts_and_projecting_roofs(self):
        # Sight lines pass through the street aperture before hitting the rear
        # wall. The overhang must be visible from above as the aircraft banks.
        buildings={b['id']:b for b in self.scene['buildings']}
        probes=[
            ('KWO_DuvalNarrowBar','Smallest Bar',buildings['way/495332222/0']['outer'],2,
             lambda w:w-1.20,1.42,3.4, .49),
            ('KWO_GreeneTortillaBar','Amigos Tortilla Bar',buildings['way/495332224/0']['outer'],3,
             lambda w:w*.39,2.45,2.3,.85),
            ('KWO_KinoShowroom','Kino Sandals',KINO_OUTER,11,lambda w:w*.45,2.56,2.06,1.53),
        ]
        ground=self.scene['terrain']['land_height_m']
        for name,place,ring,j,position,height,depth,overhang in probes:
            a,b=list(_edges(ccw(ring)))[j]
            f=_Facade(None,a,b)
            faces,meta,_=self.objects[name]
            self.assertEqual(meta['place_name'],place)
            self.assertTrue(meta['place_reference'].startswith('https://'))
            t=position(f.length)
            hit=nearest(faces,f.point(t,.05,ground+height),(-f.n[0],-f.n[1],0))
            self.assertGreater(hit,depth,name)
            self.assertLess(hit,depth+.5,name)
            top=12-nearest(faces,f.point(t,overhang,ground+12),(0,0,-1))
            self.assertTrue(2.75<top<3.6,(name,top))
        self.assertEqual(self.objects['KWO_GreenePastry'][1]['place_name'],'The Baklava')

    def test_combined_shell_filter_keeps_revision_bound_original_slot_order(self):
        kept=[]
        def collect(name,batch,position,metadata,**_):
            kept.append(name)
            self.assertEqual(batch.slots,metadata['original_slots'])
            self.assertTrue(all(i<len(batch.slots) for i in batch.face_slots))
        waterfront.filtered_shells(self.scene,Batch,collect,additional_ids=SELECTED_IDS)
        self.assertTrue(kept)
        self.assertEqual(len(kept),len(set(kept)))


if __name__=='__main__':
    unittest.main()
