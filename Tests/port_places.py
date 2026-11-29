"""Probe the landmark meshes exported through the normal Old Town Batch API."""
import json
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'Art'),str(ROOT/'Tests')]
from GenerateKeyWestDetail import Batch
import KeyWestPortPlaces as port
from waterfront_block import cross, nearest, sub


class PortPlaces(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scene = json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_bytes())
        cls.buildings = {port.FEATURES[b['id']][0]:b for b in scene['buildings'] if b['id'] in port.FEATURES}
        cls.meshes = {}
        cls.handles = {}
        def collect(name,batch,position,**opts):
            cls.handles[name] = (position,opts)
            cls.meshes[name] = [([tuple(p+o for p,o in zip(batch.vertices[k],position)) for k in face],
                                 batch.slots[slot],tint)
                                for face,slot,tint in zip(batch.faces,batch.face_slots,batch.colors)]
        cls.report = port.build(scene,Batch,collect)

    def test_all_three_singly_replace_collidable_mapped_shells(self):
        prior = json.loads((ROOT/'Art/KeyWestWaterfront/Exports/assets.json').read_bytes())
        prior = {a['name']:a for a in prior['assets']}
        self.assertEqual(set(self.handles),set(self.buildings))
        for row in self.report:
            name = row['name']
            position,opts = self.handles[name]
            self.assertEqual(tuple(prior[row['replaces_mesh']]['position_m']),position)
            self.assertEqual(opts['metadata']['osm_feature'],self.buildings[name]['id'])
            self.assertEqual(opts['role'],'landmark_replacement')
            self.assertTrue(opts['collision'])
            self.assertLess(row['triangles'],9000)
            self.assertTrue(all(url.startswith('https://') for url in row['references']))

    def test_faces_survive_fan_triangulation(self):
        for name,faces in self.meshes.items():
            for pts,mat,tint in faces:
                for i in range(1,len(pts)-1):
                    normal = cross(sub(pts[i],pts[0]),sub(pts[i+1],pts[0]))
                    self.assertGreater(sum(v*v for v in normal),1e-15,(name,mat,pts))
                self.assertTrue(all(0<=v<=1 for v in tint))

    def test_aquarium_gate_recedes_below_a_raised_entrance_crest(self):
        name = 'KWO_PortAquarium'
        frame,depth = port.rect_frame(self.buildings[name])
        z = self.buildings[name]['ground_m']
        w = frame.length
        inward = (-frame.n[0],-frame.n[1],0)
        eye = frame.point(w*.5,1,z+1.48)
        self.assertAlmostEqual(nearest(self.meshes[name],eye,inward),2.45,delta=.03)
        jamb = frame.point(w*.5-2.17,1,z+1.52)
        self.assertAlmostEqual(nearest(self.meshes[name],jamb,inward),1.0,delta=.015)
        heights = [32-nearest(self.meshes[name],frame.point(w/2,d,32),(0,0,-1))-z
                   for d in (-.08,-depth/2)]
        self.assertGreater(heights[0]-heights[1],3.75)

    def test_aquarium_sign_reads_left_to_right_in_the_unreal_camera(self):
        name = 'KWO_PortAquarium'
        frame,_ = port.rect_frame(self.buildings[name])
        ground = self.buildings[name]['ground_m']
        # At this eastern entrance, viewer-right is -frame.u in Unreal X/Y.
        cells = sorted((-sum((p[i]-frame.q[i])*frame.u[i] for i in (0,1)),p[2]-ground)
                       for pts,mat,tint in self.meshes[name] if mat==port.WOOD and tint==(.88,.84,.64)
                       for p in [tuple(sum(v[i] for v in pts)/4 for i in range(3))])
        left,top = min(x for x,z in cells),max(z for x,z in cells)
        letters = {(round((x-left)/.146),round((top-z)/.146)) for x,z in cells}
        cursor = 0
        for character in 'AQUARIUM':
            for row,pattern in enumerate(port.GLYPHS[character]):
                for col,v in enumerate(pattern):
                    self.assertEqual((cursor+col,row) in letters,v=='1')
            cursor += len(port.GLYPHS[character][0])+1

    def test_storehouse_cupola_and_wire_glass_skylights_are_above_the_pitched_roof(self):
        name = 'KWO_PortStorehouse'
        frame,depth = port.rect_frame(self.buildings[name])
        w = frame.length
        def height(x,y):
            return 50-nearest(self.meshes[name],frame.point(x,-y,50),(0,0,-1))
        self.assertAlmostEqual(height(w/2,depth/2)-height(w/2,depth*.34),2.43,delta=.06)
        self.assertGreater(height(w/2+3.30,depth/7)-height(w/2+3.3,depth/7+1.55),.10)
        eye = frame.point(w/2,1,3.64)
        self.assertGreater(nearest(self.meshes[name],eye,(-frame.n[0],-frame.n[1],0)),1.65)

    def test_shipwreck_lookout_has_a_deck_and_double_sided_flying_colors(self):
        name = 'KWO_PortShipwreck'
        z = self.buildings[name]['ground_m']
        faces = self.meshes[name]
        deck = [pts for pts,slot,_ in faces if slot==port.TIMBER and
                all(abs(p[2]-(z+18.68))<.001 for p in pts)]
        self.assertGreaterEqual(len(deck),19)
        flag = [(pts,tint) for pts,slot,tint in faces if slot=='KWQ_Canvas']
        flag = [(pts,tint) for pts,tint in flag if min(p[2] for p in pts)>z+20]
        self.assertGreaterEqual(len(flag),200)
        self.assertGreater(max(p[0] for pts,_ in flag for p in pts)-
                           min(p[0] for pts,_ in flag for p in pts),3.0)
        red = [cross(sub(pts[1],pts[0]),sub(pts[2],pts[0]))[1] for pts,tint in flag if tint[0]>.49 and tint[1]<.1]
        self.assertLess(min(red),0)
        self.assertGreater(max(red),0)
        self.assertAlmostEqual(max(p[2] for pts,_,_ in faces for p in pts)-z,22.48,delta=.01)


if __name__=='__main__':
    unittest.main()
