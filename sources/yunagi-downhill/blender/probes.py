"""Panoramas down the middle of the street: what windows, car paint and wet asphalt reflect.
usage: probes.py <out> <tex> <sky> <cars> <trees> <bark> <dst> <samples> <a> <b>"""
import bpy, sys, math, numpy as np, view, course as C
out,tex,sky,car,tree,bark,dst,spp,a,b=sys.argv[1:11]; O=view.build(out,tex,sky,plain=True,extra=dict(trees=tree,bark=bark,cars=car)); sc=bpy.context.scene; view.cycles(512,256,int(spp)); O['sun'].data.angle=.03
sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='16'; sc.cycles.sample_clamp_indirect=4
c=bpy.data.cameras.new('pano'); c.type='PANO'; c.panorama_type='EQUIRECTANGULAR'; o=bpy.data.objects.new('pano',c); sc.collection.objects.link(o); sc.camera=o
from mathutils import Matrix
for i in range(int(a),int(b)):                            # centre of the picture looks along +x
    s=-20+25*i; p=view.b(C.on_road(min(s,755),0,1.7)); R=Matrix(((0,0,-1),(-1,0,0),(0,1,0))).to_4x4(); R.translation=p.tolist(); o.matrix_world=R; sc.render.filepath=f'{dst}/p{i}.exr'; bpy.ops.render.render(write_still=True); print('probe',i,flush=True)
