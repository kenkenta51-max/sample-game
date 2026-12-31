"""Clay check of the clothed bodies. usage: folkview.py <folder> <out.png> WxHxsamples n..."""
import bpy, sys, json, math, numpy as np
from mathutils import Vector
d,dst,s=sys.argv[1:4]; w,h,n=map(int,s.split('x')); ids=[int(a) for a in sys.argv[4:]]; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def mat(c): m=bpy.data.materials.new('m'); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=.8; return m
MA=dict(skin=mat((.5,.33,.25)),top=mat((.35,.42,.5)),bottom=mat((.12,.14,.2)),hair=mat((.05,.03,.02)),shoes=mat((.1,.08,.07)),extra=mat((.4,.12,.08))); x=0
for i in ids:
    for back in (0,1):
        A=np.load(f'{d}/a{i}.npz'); X=dict(np.load(f'{d}/b{i}.npz')) if __import__('os').path.exists(f'{d}/b{i}.npz') else {}
        parts={'skin':(X.get('skin_v',A['V']),X.get('skin_t',A['T']))}; [parts.__setitem__(k[:-2],(Z[k],Z[k[:-2]+'_t'])) for Z in (A,X) for k in Z if k.endswith('_v') and k!='skin_v']
        for k,(v,t) in parts.items(): me=bpy.data.meshes.new(k); me.from_pydata(v.tolist(),[],t.tolist()); me.polygons.foreach_set('use_smooth',np.ones(len(t),bool)); me.materials.append(MA.get(k,MA['extra'])); o=bpy.data.objects.new(k,me); sc.collection.objects.link(o); o.location=(x,0,0); o.rotation_euler=(0,0,math.pi+.5 if back else -.35)
        x+=.95
x-=.95; bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(mat((.3,.3,.3))); W=bpy.data.worlds.new('w'); sc.world=W; W.use_nodes=True; W.node_tree.nodes['Background'].inputs[0].default_value=(.5,.6,.75,1); W.node_tree.nodes['Background'].inputs[1].default_value=.6; l=bpy.data.lights.new('s','SUN'); l.energy=3.5; l.angle=.05; o=bpy.data.objects.new('s',l); o.rotation_euler=(.9,.0,-.9); sc.collection.objects.link(o)
c=bpy.data.cameras.new('c'); c.type='ORTHO'; c.ortho_scale=max(x+1.,1.95*w/h); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); o.location=(x/2,-8,1.3); o.rotation_euler=(Vector((x/2,0,.92))-o.location).to_track_quat('-Z','Y').to_euler(); sc.camera=o; sc.render.engine='CYCLES'; sc.cycles.samples=n; sc.cycles.use_denoising=True; sc.render.resolution_x=w; sc.render.resolution_y=h; sc.view_settings.view_transform='AgX'; sc.render.filepath=dst; bpy.ops.render.render(write_still=True)
