"""Offline registration, source priority and Shader Model 5 checks for the local water."""
import ast
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
import KeyWestOldTownWater as water


class OldTownWater(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads((water.OUT/'water-optics.json').read_bytes())
        cls.array=np.asarray(Image.open(water.OUT/water.ATLAS))

    def pixel(self,n,e):
        s,w,N,E=self.data['bounds_ne_m']
        return self.array[int((N-n)/water.PIXEL),int((e-w)/water.PIXEL)]/255

    def test_offline_repeat_and_provenance(self):
        with tempfile.TemporaryDirectory() as temporary:
            temp=Path(temporary)
            shutil.copyfile(water.OUT/water.CHART,temp/water.CHART)
            self.assertEqual(self.data,water.generate(temp))
        self.assertEqual(self.data['chart_cells'],['US5FL4DR.000'])
        self.assertGreater(self.data['chart_coverage_wet_pixels']/self.data['wet_pixels'],.95)
        self.assertGreater(self.data['eligible_aerial_pixels']/self.data['wet_pixels'],.88)
        self.assertEqual(self.array.shape,(1024,1024,4))

    def test_chart_depth_shelter_and_land_registration(self):
        exposed=self.pixel(-620,-4060)
        lee=self.pixel(-805,-3855)
        self.assertEqual(exposed[3],1)
        self.assertEqual(lee[3],1)
        self.assertGreater(12*exposed[0],8)
        self.assertTrue(1.8<12*lee[0]<3.6)
        self.assertGreater(lee[2]-exposed[2],.3)
        # Inside the actual Custom House footprint, chart blending must be absent.
        self.assertEqual(self.pixel(-737,-3742)[3],0)
        spread=self.data['optical_bottom_percentiles']
        self.assertGreater(spread[2]-spread[0],.32)

    def test_previous_survey_priority(self):
        prev=ROOT/'Art/KeyWestWaterfront/Data'
        old=json.loads((prev/'waterfront-traffic.json').read_bytes())['depth']
        source=np.asarray(Image.open(prev/'WaterfrontSurveyMask.png'))
        # Check exact unit conversion on interior samples, independent of land
        # edge differences between the two raster grids.
        source_valid=source[:,:,1]==255
        for dy,dx in [(0,1),(0,-1),(-1,0),(1,0)]:
            source_valid &= np.roll(source[:,:,1],(dy,dx),axis=(0,1))==255
        iy,ix=np.where(source_valid)
        self.assertGreater(len(ix),150)
        s,w,n,e=old['local_bounds_ne']
        for y,x in zip(iy[::4],ix[::4]):
            pixel=self.pixel(n-(y+.5)*(n-s)/256,w+(x+.5)*(e-w)/256)
            self.assertEqual(pixel[3],1)
            self.assertAlmostEqual(pixel[0]*12,source[y,x,0]*7./255,delta=.028)

    def test_sm5_water_expressions(self):
        sdk=Path(os.environ.get('ProgramFiles(x86)',''))/'Windows Kits/10/bin'
        candidates=sorted(sdk.glob('*/x64/fxc.exe'),reverse=True)
        if not candidates:
            self.skipTest('Microsoft Shader Model 5 compiler is unavailable')
        tree=ast.parse((ROOT/'Scripts/oldtown_water.py').read_text())
        # Unreal inserts each Custom node body in a helper function. Compile
        # those exact bodies for the same shader model as the packaged GPU path.
        specs={
            'palette':('float4','float3 Atlas,float Valid,float2 UV,float3 Old','v.xyz,v.w,v.xy,v.xyz'),
            'localized':('float3','float4 Q,float3 P,float Time,float3 Old,float Patch','v,v.xyz,v.w,v.xyz,v.x'),
            'pigment':('float3','float4 Q,float3 Old,float3 Wave','v,v.xyz,v.yzw'),
            'roughness':('float','float4 Q,float Old','v,v.w'),
            'volume_scatter':('float3','float4 Q,float3 Old','v,v.xyz'),
            'volume_absorb':('float3','float4 Q,float3 Old','v,v.xyz'),
            'background':('float3','float4 Q','v'),
        }
        bodies={}
        for item in ast.walk(tree):
            if isinstance(item,ast.Assign) and isinstance(item.targets[0],ast.Name):
                name=item.targets[0].id
                if name in specs and isinstance(item.value,ast.Call):
                    bodies[name]=ast.literal_eval(item.value.args[1])
        self.assertEqual(set(bodies),set(specs))
        with tempfile.TemporaryDirectory() as temporary:
            for name,(kind,args,call) in specs.items():
                file=Path(temporary)/f'{name}.hlsl'
                file.write_text(f'{kind} optics({args}){{{bodies[name]}}}\n'
                    f'float4 main(float4 v:SV_Position):SV_Target{{return optics({call}).xxxx;}}')
                result=subprocess.run([str(candidates[0]),'/nologo','/T','ps_5_0','/E','main',
                    '/Fo',str(file.with_suffix('.cso')),str(file)],capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)


if __name__=='__main__':
    unittest.main()
