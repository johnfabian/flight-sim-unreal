"""background Blender --python Art/KeyWestAirportExport.py"""
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'Art'))
import bpy
from GenerateKeyWestDetail import Batch
from GenerateKeyWestHarbour import export_scene
import KeyWestAirport as airport


def generate():
    geographic_python=ROOT/'Tools/KeyWestPython/Scripts/python.exe'
    if not geographic_python.exists():
        geographic_python=ROOT/'Tools/KeyWestPython/bin/python'
    # Blender's bundled Python does not ship GEOS. Use the project's established
    # geographic toolchain to make a watertight, non-overlapping paved surface.
    prep=subprocess.run([str(geographic_python),str(ROOT/'Art/KeyWestAirportSurfaces.py')],
                        check=True,capture_output=True,text=True)
    triangulated=json.loads(prep.stdout)
    art=ROOT/'Art/KeyWestAirport'
    scene=json.loads((ROOT/'Art/KeyWest/Data/scene.json').read_text())
    def preview(mesh,role):
        for mat in mesh.materials:
            if mat.use_nodes: continue
            mat.use_nodes=True
            spec=airport.MATERIALS[mat.name]
            bsdf=mat.node_tree.nodes.get('Principled BSDF')
            bsdf.inputs['Base Color'].default_value=(*spec['color'],1.)
            bsdf.inputs['Roughness'].default_value=spec['roughness']
            bsdf.inputs['Metallic'].default_value=spec['metallic']
            if mat.name=='KWA_Glass':
                bsdf.inputs['Transmission Weight'].default_value=.48
            if mat.name=='KWA_Signs':
                tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
                tex.image=bpy.data.images.load(str(art/'EYW_Signs.png'))
                tex.image.pack()
                mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
    total=export_scene(art/'Exports',airport.MATERIALS,'KeyWestAirport.blend',
                       lambda export:airport.build(scene,triangulated,Batch,export),preview)
    print('AERONAUT_AIRPORT_ART_READY',total)


if __name__=='__main__':
    generate()
