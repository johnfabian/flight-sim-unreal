"""Verify the commercial frontage geometry in its world-space renderer contract."""
from pathlib import Path
import unittest
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'Art'),str(ROOT/'Tests')]
from KeyWestArchitecture import _Facade, _Geometry
import KeyWestCommercialStreets as shops
from waterfront_block import cross, dot, nearest, sub


def frontage(kind='retail',zone='old_town',width=14,height=4.5,reach=1.5,
             key=1,detail=1,pitched=False,q=(24.,16.),r=None):
    geometry=_Geometry()
    facade=_Facade(geometry,q,r or (q[0]+width,q[1]))
    facade.clearance_m=reach
    building={'kind':'yes','zone':zone}
    model={'ground':2.,'top':lambda p:2.+height,'pitched':pitched,'street_use':kind}
    family=shops.decorate(geometry,building,model,facade,key,detail)
    return geometry,facade,family


class CommercialStreetTests(unittest.TestCase):
    def test_types_match_tagged_use_and_district(self):
        for args,expected in [({},'duval_shop'),({'pitched':True},'timber_shop'),
                              ({'zone':'new_town','width':26.},'shopping_arcade'),
                              ({'kind':'hotel','height':10.},'lodging_gallery'),
                              ({'kind':'industrial'},'service_bays')]:
            self.assertEqual(frontage(**args)[2],expected)
        self.assertEqual(frontage(width=3.5)[0].faces,[])
        self.assertEqual(frontage(height=2.2)[0].faces,[])
        self.assertEqual(frontage(reach=.28)[0].faces,[])

    def test_actual_vertices_fit_clearance_rotated_frontages_and_material_catalog(self):
        allowed={shops.WOOD,shops.STUCCO,shops.CLOTH,shops.GLASS,shops.METAL,shops.ROOM,shops.SIGN}
        for reach in (.32,1.0,2.1):
            for options in [{},{'kind':'hotel','height':11.},{'kind':'warehouse','height':3.2},
                            {'pitched':True},{'zone':'new_town'}]:
                g,f,_=frontage(q=(12.,-9.),r=(-2.,9.),reach=reach,**options)
                self.assertGreater(g.triangles,20)
                self.assertLess(g.triangles,2100)
                for face,mat,col in g.faces:
                    self.assertIn(mat,allowed)
                    self.assertTrue(all(0<c<=1 for c in col))
                    for p in face:
                        xy=(p[0]-f.q[0],p[1]-f.q[1])
                        along=sum(a*b for a,b in zip(xy,f.u))
                        out=sum(a*b for a,b in zip(xy,f.n))
                        self.assertTrue(.15<=along<=f.length-.15)
                        self.assertTrue(.05<=out<=reach+.0001,(mat,out,reach))
                        self.assertGreaterEqual(p[2],1.999)
                    for b,c in zip(face[1:-1],face[2:]):
                        n=cross(sub(b,face[0]),sub(c,face[0]))
                        self.assertGreater(dot(n,n),1e-14)

    def test_display_glass_recesses_and_clerestories_survive_from_the_street(self):
        g,f,_=frontage(pitched=True,key=3,detail=1)
        windows=[face for face in g.faces if face[1] in (shops.GLASS,shops.ROOM)]
        self.assertGreaterEqual(sum(mat==shops.ROOM for _,mat,_ in windows),2)
        for face,_,_ in windows:
            normal=cross(sub(face[1],face[0]),sub(face[2],face[0]))
            self.assertGreater(dot(normal,(*f.n,0)),0)
        # Look through a framed display clear of its center mullions. Rays
        # still meet real glass at 81 mm, behind the projected trim at 270 mm.
        lower=next(face for face,_,_ in windows if max(p[0] for p in face)-min(p[0] for p in face)>2)
        pt=tuple(lower[0][i]*.80+lower[2][i]*.20 for i in range(3))
        self.assertAlmostEqual(nearest(g.faces,tuple(pt[i]+(*f.n,0)[i] for i in range(3)),
                                      (-f.n[0],-f.n[1],0)),1.,places=5)
        canopy=[face for face in g.faces if face[1]==shops.CLOTH]
        self.assertTrue(canopy)
        self.assertTrue(any(cross(sub(p[1],p[0]),sub(p[2],p[0]))[2]>.1 for p,_,_ in canopy))
        self.assertTrue(any(cross(sub(p[1],p[0]),sub(p[2],p[0]))[2]<-.1 for p,_,_ in canopy))

    def test_detail_budget_scales_and_geometry_repeats(self):
        for options in [dict(kind='hotel',height=12),dict(kind='retail',zone='new_town'),
                        dict(kind='industrial')]:
            args=dict(width=35,**options)
            a=frontage(**args,detail=0)[0]
            b=frontage(**args,detail=2)[0]
            self.assertLess(a.triangles,b.triangles)
            self.assertEqual(b.faces,frontage(**args,detail=2)[0].faces)

    def test_merchandise_is_visible_through_framed_glass(self):
        # Three adjacent tenancies sell different goods. Trace actual geometry
        # from the sidewalk, checking the opaque backing, display and mullion.
        for key in range(3):
            g=_Geometry()
            f=_Facade(g,(0.,0.),(5.,0.))
            front=.205
            rear=.081
            bounds=shops._reveal(f,.40,4.60,.40,2.80,front,rear,shops.CREAM,shops.GLAZING[0],3,True)
            old=len(g.faces)
            shops._display(f,bounds,rear,front,3,key,2)
            added=g.faces[old:]
            colors={col for _,_,col in added}
            self.assertGreaterEqual(len(colors.intersection(shops.GOODS)),1)
            self.assertTrue(all(rear < -p[1] < front-.016 for face,_,_ in added for p in face))
            self.assertTrue(all(bounds[0] < p[0] < bounds[1] and bounds[2] < p[2] < bounds[3]
                                for face,_,_ in added for p in face))
            # A coated surface faces the observer and stays in front of the
            # glass. Enough of the pane remains open to read its room reflection.
            visible=0
            glass=0
            for i in range(32):
                for j in range(15):
                    x=bounds[0]+(i+.5)*(bounds[1]-bounds[0])/32
                    z=bounds[2]+(j+.5)*(bounds[3]-bounds[2])/15
                    hit=nearest(g.faces,(x,-1.,z),(0.,1.,0.))
                    if abs(hit-(1-rear))<1.e-5:
                        glass+=1
                    elif hit>1-front+.016 and hit<1-rear-.002:
                        visible+=1
            self.assertGreater(visible,18,(key,visible))
            self.assertGreater(glass,200,(key,glass))
            self.assertLess(sum(len(pts)-2 for pts,_,_ in added),475)

    def test_one_photo_room_spans_each_transom_and_all_mullions(self):
        for width in (1.2,3.6,10.5):
            for k in range(12):
                g=_Geometry()
                f=_Facade(g,(0.,0.),(width+1.,0.))
                shops._reveal(f,0.,width,.45,2.8,.23,.081,shops.CREAM,shops.GLAZING[0],3,True,k)
                room,=[face for face in g.faces if face[1]==shops.ROOM]
                points,_,(w,h,view)=room
                self.assertEqual(len(points),4)
                self.assertAlmostEqual(w*24.,points[1][0]-points[0][0])
                self.assertAlmostEqual(h*6.,points[2][2]-points[0][2])
                self.assertEqual(int(view*8)//4,int(k%3==1))
                self.assertFalse(any(mat==shops.GLASS for _,mat,_ in g.faces))

    def test_wall_signs_match_the_display_and_fit_above_the_canopy(self):
        for key in range(15):
            g,f,_=frontage(width=7.,height=4.8,key=key)
            sign,=[(points,tint) for points,slot,tint in g.faces if slot==shops.SIGN]
            points,(_,_,encoded)=sign
            self.assertEqual(int(encoded*16)%3,key%3)
            self.assertAlmostEqual(points[1][0]-points[0][0],4*(points[2][2]-points[0][2]))
            self.assertLess(max(p[2] for p in points),6.8)
            self.assertGreater(min(p[2] for p in points),5.)
        g,_,_=frontage(height=2.8,width=6.)
        self.assertFalse(any(slot==shops.SIGN for _,slot,_ in g.faces))


if __name__=='__main__':
    unittest.main()
