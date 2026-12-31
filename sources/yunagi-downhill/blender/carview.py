"""Studio check of the vehicles under the evening sky.
usage: carview.py <cars> <tex> <sky> <out.png> '[[type,x,z,turn],...]' WxHxsamples '[eye xyz, target xyz, lens]' [clay]"""
import bpy, sys, math, numpy as np, json
from mathutils import Vector
import view
CAR,TEX,SKY,DST=sys.argv[1:5]; WH=json.loads(sys.argv[5]); w,h,n=map(int,sys.argv[6].split('x')); view_=json.loads(sys.argv[7]); clay=len(sys.argv)>8; bpy.ops.wm.read_factory_settings(use_empty=True); T=json.load(open(CAR+'/cars.json')) if __import__('os').path.exists(CAR+'/cars.json') else None; WD=np.load(CAR+'/wheels.npz'); COL=[(.10,.012,.012),(.36,.37,.38),(.05,.10,.12),(.012,.014,.016),(.62,.60,.54),(.02,.09,.07)]
def quads(P,N,U,I): return [a[I][:,[0,1,2,2]] if a is not None else None for a in (P,N,U)]
def tri(name,P,N,I,U=None,col=None,mat=None):
    me=bpy.data.meshes.new(name); V=view.b(P); me.from_pydata(V.tolist(),[],I.tolist()); me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    if U is not None: u=me.uv_layers.new(name='UVMap'); li=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',li); u.data.foreach_set('uv',U[li].astype(np.float32).ravel())
    if col is not None: a=me.color_attributes.new('c','FLOAT_COLOR','POINT'); a.data.foreach_set('color',np.c_[col,np.ones(len(col))].astype(np.float32).ravel())
    me.normals_split_custom_set_from_vertices(view.b(N).tolist()); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); me.materials.append(mat); return o
def skin(i,col):
    m=bpy.data.materials.new('car'); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links.new; b=N['Principled BSDF']
    def I(f,c): q=N.new('ShaderNodeTexImage'); q.image=bpy.data.images.load(f); q.image.colorspace_settings.name=c; return q
    a=I(f'{CAR}/car{i}.png','sRGB'); k=I(f'{CAR}/car{i}_a.png','Non-Color'); g=I(f'{CAR}/car{i}_m.png','Non-Color'); d=I(f'{CAR}/car{i}_n.png','Non-Color'); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[7].default_value=(*col,1); L(k.outputs[0],x.inputs[0]); L(a.outputs[0],x.inputs[6]); L(x.outputs[2],b.inputs['Base Color']); s=N.new('ShaderNodeSeparateColor'); L(g.outputs[0],s.inputs[0]); L(s.outputs[1],b.inputs['Roughness']); L(k.outputs[0],b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value=.03
    sp=N.new('ShaderNodeSeparateColor'); L(d.outputs[0],sp.inputs[0]); cm=N.new('ShaderNodeCombineXYZ'); f=lambda s_,sg:(lambda q:(setattr(q,'operation','MULTIPLY_ADD'),q.inputs[1].__setattr__('default_value',2*sg),q.inputs[2].__setattr__('default_value',-sg),L(s_,q.inputs[0]),q.outputs[0])[-1])(N.new('ShaderNodeMath')); X,Y,Z=f(sp.outputs[0],1),f(sp.outputs[1],1),f(sp.outputs[2],1)
    e=np.array(view.b(np.eye(3)));  # where picture axes go
    for j in range(3): r=int(np.argmax(np.abs(e[j]))); q=N.new('ShaderNodeMath'); q.operation='MULTIPLY'; q.inputs[1].default_value=float(e[j][r]); L((X,Y,Z)[j],q.inputs[0]); L(q.outputs[0],cm.inputs[r])
    vt=N.new('ShaderNodeVectorTransform'); vt.vector_type='VECTOR'; vt.convert_from='OBJECT'; vt.convert_to='WORLD'; L(cm.outputs[0],vt.inputs[0]); ge=N.new('ShaderNodeNewGeometry'); ad=N.new('ShaderNodeVectorMath'); L(ge.outputs['Normal'],ad.inputs[0]); L(vt.outputs[0],ad.inputs[1]); no=N.new('ShaderNodeVectorMath'); no.operation='NORMALIZE'; L(ad.outputs[0],no.inputs[0]); L(no.outputs[0],b.inputs['Normal']); L(no.outputs[0],b.inputs['Coat Normal']); return m
def plain(c,r,coat=0,m=0): q=bpy.data.materials.new('p'); q.use_nodes=True; b=q.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*c,1); b.inputs['Roughness'].default_value=r; b.inputs['Coat Weight'].default_value=coat; b.inputs['Metallic'].default_value=m; return q
wm=bpy.data.materials.new('w'); wm.use_nodes=True; at=wm.node_tree.nodes.new('ShaderNodeAttribute'); at.attribute_name='c'; wm.node_tree.links.new(at.outputs[0],wm.node_tree.nodes['Principled BSDF'].inputs['Base Color']); wm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.4; gc=plain((.4,.4,.4),.35)
from mathutils import Matrix
for j,(i,X,Z,yaw) in enumerate(WH):
    D=np.load(f'{CAR}/car{i}.npz'); P,N,U,I=[D[a+__import__('os').environ.get('LV','0')] for a in 'PNUI']; col=COL[(i+j)%6]; t=T[i]; c=U[I[:,0],0]; obs=[]
    for sel,mt in ((c>-.5,skin(i,col)),(c==-1,plain(col,.3,1)),(c==-2,plain((.02,.02,.02),.45)),(c==-3,plain((.004,.004,.004),.9)),(c==-4,plain((.7,.7,.7),.02,0,1))):
        if sel.any(): u,q=np.unique(I[sel],return_inverse=True); obs.append(tri('b',P[u],N[u],q.reshape(-1,3),U[u],None,gc if clay else mt))
    for x in t['wh']:
        for sd in (-1,1): k=str(i%3) if i<5 else '1'; Pw=WD['P'+k]*[sd,t['wr'],t['wr']]+[sd*(t['W']/2-.155 if i<5 else t['W']/2-.2),t['wr'],x-t['L']/2]; Nw=WD['N'+k]*[sd,1,1]; Iw=WD['I'+k]; obs.append(tri('w',Pw,Nw,Iw if sd>0 else Iw[:,::-1],None,WD['K'+k][:,:3],gc if clay else wm))
    for o in obs: o.rotation_euler=(0,0,yaw); o.location=Vector(view.b(np.array([X,0,Z],float)))
g=np.array([[[-30,0,30],[30,0,30],[30,0,-30],[-30,0,-30]]],np.float32); view.mesh('floor',g,None,dict(UVMap=np.array([[[0,0],[23,0],[23,23],[0,23]]],np.float32)),dict(tint=(np.array([[.4,.4,.4]]),'POINT'),em=(np.zeros((1,3)),'POINT')),view.surf('a',TEX,'asphalt'))
view.sky_sun(SKY); c=bpy.data.cameras.new('c'); c.lens=view_[6]; o=bpy.data.objects.new('c',c); bpy.context.scene.collection.objects.link(o); p=Vector(view.b(np.array(view_[:3]))); q=Vector(view.b(np.array(view_[3:6]))); o.location=p; o.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.camera=o; view.cycles(w,h,n); bpy.context.scene.view_settings.exposure=1.2; bpy.context.scene.render.filepath=DST; bpy.ops.render.render(write_still=True)
