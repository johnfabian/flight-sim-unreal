"""Check the actual artist meshes against the runtime rig and skin atlas."""
from pathlib import Path
from statistics import median
import sys
import unittest
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWestDetail import Batch
import KeyWestPedestrians as people


class WalkingFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meshes={}
        for outfit in people.OUTFITS:
            for part in people.PARTS:
                mesh=Batch()
                people.model(part,outfit,mesh)
                cls.meshes[outfit,part]=mesh

    def test_every_joint_has_an_anchored_mesh_and_budget(self):
        for outfit in people.OUTFITS:
            triangles=0
            for part in people.PARTS:
                mesh=self.meshes[outfit,part]
                self.assertIn(people.SLOT,mesh.slots)
                self.assertTrue(set(mesh.slots)<=set(people.MATERIALS))
                z=[p[2] for p in mesh.vertices]
                self.assertLessEqual(min(z),0)
                if outfit in people.Wardrobe.LOOKS and part in ('Arm','Thigh'):
                    # The shoulder and shorts include the concealed end of
                    # these bones. Both moving limbs extend under the cuff.
                    body=self.meshes[outfit,'Body']
                    cloth=body.slots.index('KWP_'+people.Wardrobe.LOOKS[outfit])
                    cuff=[body.vertices[i][2] for f,s in zip(body.faces,body.face_slots) if s==cloth
                          for i in f if part=='Thigh' or (abs(body.vertices[i][1])>.17 and body.vertices[i][2]>.18)]
                    self.assertGreater(max(z)+(.46 if part=='Arm' else 0),min(cuff))
                else:self.assertGreater(max(z),0)
                triangles+=(1 if part=='Body' else 2)*sum(len(f)-2 for f in mesh.faces)
                if part=='Body':
                    self.assertLess(.84+max(z),1.74)
                    self.assertGreater(.84+max(z),1.63)
                if part=='Forearm':
                    self.assertTrue(-.39<min(z)<-.35)
                if part=='Shoe':
                    floor=[p for p in mesh.vertices if abs(p[2]+.074)<1e-8]
                    self.assertAlmostEqual(min(z),-.074)
                    self.assertAlmostEqual(min(p[0] for p in floor),-.077)
                    self.assertAlmostEqual(max(p[0] for p in floor),.179)
            self.assertLess(triangles,11500)

    def test_skin_triangles_retain_textured_uvs_in_their_outfit_tile(self):
        atlas_path=ROOT/'Art/KeyWestPeople/T_KeyWestFaces.png'
        with Image.open(atlas_path) as image:
            self.assertEqual(image.size,(1024,1024))
            for i,outfit in enumerate(people.OUTFITS):
                for part in ('Body','Forearm'):
                    mesh=self.meshes[outfit,part]
                    slot=mesh.slots.index(people.SKIN)
                    faces={j for j,mat in enumerate(mesh.face_slots) if mat==slot}
                    self.assertTrue(faces<=set(mesh.face_uvs))
                    self.assertGreater(len(faces),450)
                    pixels=set()
                    for j in faces:
                        uv=mesh.face_uvs[j]
                        self.assertEqual(len(uv),len(mesh.faces[j]))
                        for u,v in uv:
                            self.assertTrue(i%2*.5<=u<=(i%2+1)*.5)
                            self.assertTrue((1-i//2)*.5<=v<=(2-i//2)*.5)
                        u=sum(p[0] for p in uv)/len(uv)
                        v=sum(p[1] for p in uv)/len(uv)
                        pixels.add(image.getpixel((int(1023*u),int(1023*(1-v)))))
                    self.assertGreater(len(pixels),60, f'{outfit} {part} skin detail')

    def test_silhouettes_and_garment_coverage_differ(self):
        def signature(outfit,part):
            return frozenset(tuple(round(x,3) for x in p) for p in self.meshes[outfit,part].vertices)
        self.assertEqual(len({signature(outfit,'Body') for outfit in people.OUTFITS}),4)
        for key,expected in [('Linen',-.427),('Marina',-.427)]:
            mesh=self.meshes[key,'Thigh']
            cloth=people.OUTFITS[key][1]
            z=[mesh.vertices[i][2] for face,color in zip(mesh.faces,mesh.colors) if color==cloth for i in face]
            self.assertAlmostEqual(min(z),expected)

    def test_greene_outfits_and_actual_dyed_fabric_uvs(self):
        catalog=people.build(Batch,lambda *args,**kwargs:None)
        self.assertEqual([catalog['outfits'][i%4] for i in (18,19)],['Coral','Harbor'])
        self.assertEqual(tuple(people.OUTFITS),('Coral','Harbor','Linen','Marina'))
        for key,look in people.Wardrobe.LOOKS.items():
            base=ROOT/'Art/KeyWestPeople'
            mesh=self.meshes[key,'Body']
            cloth=mesh.slots.index('KWP_'+look)
            with Image.open(base/('T_'+look+'_Color.png')) as image,Image.open(base/('T_'+look+'_Normal.png')) as normal:
                self.assertEqual(image.size,normal.size)
                self.assertEqual(image.size,(1024,1024))
                self.assertGreater(normal.getextrema()[0][1]-normal.getextrema()[0][0],90)
                for lo,hi in ((-.14,-.052),(.15,.28)):
                    pixels=[]
                    for j,ids in enumerate(mesh.faces):
                        if mesh.face_slots[j]!=cloth: continue
                        coords=mesh.face_uvs[j]
                        self.assertEqual(len(coords),len(ids))
                        self.assertTrue(all(0<=c<=1 for pair in coords for c in pair))
                        x,y,z=(sum(mesh.vertices[i][a] for i in ids)/len(ids) for a in range(3))
                        if x<.048 or abs(y)>.068 or not lo<z<hi: continue
                        u,v=(sum(pair[a] for pair in coords)/len(coords) for a in (0,1))
                        pixels.append(image.getpixel((int(u*1023),int((1-v)*1023))))
                    self.assertGreater(len(pixels),15)
                    red,green,blue=(median(p[a] for p in pixels) for a in range(3))
                    if key=='Coral' and lo>0:self.assertGreater(red,blue+48)
                    else:self.assertGreater(blue,red+29)


if __name__=='__main__':
    unittest.main()
