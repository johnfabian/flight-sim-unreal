"""Blender test: check actual FBX polygon-corner color data against shader inputs."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from io_scene_fbx import parse_fbx

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
from GenerateKeyWestHarbour import Batch, export_scene
from GenerateKeyWestWaterfront import prepare_export_mesh

# Dark shutters, sun-faded sage, light trim. One input value would not catch
# a broken layer active index, constant-white fallback, or accidental tint remap.
samples=((.048,.103,.078),(.41,.45,.40),(.77,.755,.684))

def build(export):
    batch=Batch()
    for x,rgb in enumerate(samples):
        batch.face([(x,0,0),(x+1,0,0),(x,0,1)],'Wood',rgb)
    for role in ('street_frontages','legacy'):
        export(role,batch,role=role,collision=False)
    return {}

def item(node,name):
    return next(c for c in node.elems if c.id==name)

def srgb(c):
    return c*12.92 if c<=.0031308 else 1.055*c**(1/2.4)-.055

with TemporaryDirectory() as folder:
    out=Path(folder)/'Exports'
    export_scene(out,{'Wood':dict(color=(1,1,1))},'color-check.blend',build,prepare_export_mesh)
    for role in ('street_frontages','legacy'):
        tree,_=parse_fbx.parse(str(out/(role+'.fbx')))
        geometry=item(item(tree,b'Objects'),b'Geometry')
        values=item(item(geometry,b'LayerElementColor'),b'Colors').props[0]
        received={tuple(values[i:i+3]) for i in range(0,len(values),4)}
        assert len(received)==len(samples),received
        for color in samples:
            expected=color if role=='street_frontages' else tuple(map(srgb,color))
            assert any(max(abs(x-y) for x,y in zip(rgb,expected))<.00015 for rgb in received),(role,color,received)
print('STREET_VERTEX_COLORS_VERIFIED')
