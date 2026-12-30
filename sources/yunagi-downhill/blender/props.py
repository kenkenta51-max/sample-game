"""Street furniture from scanned/handmade CC0 models: thinned out, given one shared texture sheet, saved as plain arrays."""
import bpy, sys, os, numpy as np
from PIL import Image
SRC,TEX,OUT=sys.argv[1:4]; N=1024; C=N//4
SLOT=dict(chair=(0,0,2),leaves=(2,0,2),lamp=(0,2,1),table=(1,2,1),planter=(2,2,1),pot=(3,2,1),can=(0,3,1),frame=(1,3,1),manhole=(2,3,1),board=(3,3,1))
FILES=dict(chair='outdoor_table_chair_set_01/textures/outdoor_table_chair_set_01_chair',table='outdoor_table_chair_set_01/textures/outdoor_table_chair_set_01_table',leaves='potted_plant_02/textures/potted_plant_02_leaves',pot='potted_plant_02/textures/potted_plant_02_pot',lamp='street_lamp_01/textures/street_lamp_01',planter='planter_box_02/textures/planter_box_02',can='metal_trash_can/textures/metal_trash_can',frame='standing_chalkboard_01/textures/standing_chalkboard_01_frame',board='standing_chalkboard_01/textures/standing_chalkboard_01_board',manhole='water_manhole_cover/textures/water_manhole_cover')
col=np.zeros((N,N,3),np.uint8); nr=np.zeros((N,N,3),np.uint8); nr[...]=(128,128,200)
for n,(x,y,k) in SLOT.items():
    s=C*k; rd=lambda e,m='RGB':np.asarray(Image.open(f'{SRC}/{FILES[n]}_{e}_1k.jpg').convert(m).resize((s,s),Image.LANCZOS))
    col[y*C:y*C+s,x*C:x*C+s]=rd('diff'); m=rd('nor_gl').copy(); m[...,2]=rd('arm')[...,1] if os.path.exists(f'{SRC}/{FILES[n]}_arm_1k.jpg') else rd('rough','L'); nr[y*C:y*C+s,x*C:x*C+s]=m
Image.fromarray(col).save(f'{TEX}/props.jpg',quality=88,subsampling=0); Image.fromarray(nr).save(f'{TEX}/props_n.jpg',quality=88,subsampling=0); Image.fromarray(np.full((N,N),128,np.uint8)).save(f'{TEX}/props_h.png')
out={}
def load(m):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{SRC}/{m}/{m}.gltf'); L=[o for o in bpy.context.scene.objects if o.type=='MESH']
    bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); N=[]
    for o in L:                                   # freeze rigs so that thinning works on the posed shape
        q=bpy.data.objects.new(o.name+'_',bpy.data.meshes.new_from_object(o.evaluated_get(dg))); q.matrix_world=o.matrix_world.copy(); bpy.context.scene.collection.objects.link(q); N.append((o.name,q))
    for (n,q),o in zip(N,L): o.name='x_'+n; q.name=n; o.hide_render=True
    bpy.context.view_layer.update(); return [q for _,q in N]
def take(name,obs,tris,slot):
    P=[];NN=[];U=[];F=[];b=0
    for o in obs:
        sl=slot(o) if callable(slot) else slot; mats=[s.material.name if s.material else '' for s in o.material_slots]
        bpy.context.view_layer.objects.active=o; n=sum(len(p.vertices)-2 for p in o.data.polygons); t=tris(o) if callable(tris) else tris
        if t<n: d=o.modifiers.new('d','DECIMATE'); d.ratio=t/n; d.use_collapse_triangulate=True
        me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); me.calc_loop_triangles(); M=np.array(o.matrix_world); uv=me.uv_layers.active.data; cn=me.corner_normals
        for t3 in me.loop_triangles:
            s=sl(mats[t3.material_index]) if callable(sl) else sl; x,y,k=SLOT[s]
            for l in t3.loops:
                v=M@np.array([*me.vertices[me.loops[l].vertex_index].co,1.]); q=M[:3,:3]@np.array(cn[l].vector); u=uv[l].uv; P.append((v[0],v[2],-v[1])); NN.append((q[0],q[2],-q[1])); U.append(((x+min(.995,max(.005,u[0]%1.0 if not 0<=u[0]<=1 else u[0]))*k)/4,1-(y+(1-min(.995,max(.005,u[1]%1.0 if not 0<=u[1]<=1 else u[1])))*k)/4))
            F.append((b,b+1,b+2)); b+=3
    P,NN,U=np.array(P,np.float32),np.array(NN,np.float32),np.array(U,np.float32); NN/=np.linalg.norm(NN,axis=1,keepdims=True)+1e-9
    out.update({f'{name}_V':P,f'{name}_N':NN,f'{name}_U':U,f'{name}_F':np.array(F,np.int32)}); print(name,len(F),P.min(0).round(2),P.max(0).round(2))
o=load('street_lamp_01'); take('lamp',o,1500,'lamp')
o=load('outdoor_table_chair_set_01')
for x in o: print(x.name,[round(v,2) for v in x.matrix_world.translation])
take('set',o,lambda x:700 if 'table' in x.name else 1100,lambda x:'table' if 'table' in x.name else 'chair')
o=load('potted_plant_02'); take('plant',[x for x in o if 'dirt' not in x.name],lambda x:900 if 'leaves' in x.name else 260,lambda x:'leaves' if 'leaves' in x.name else 'pot')
take_=load('planter_box_02'); take('planter',take_,320,'planter')
o=load('metal_trash_can'); take('can',[x for x in o if 'rust' not in x.name],lambda x:420 if x.name=='metal_trash_can' else 90,'can')
o=load('standing_chalkboard_01'); take('board',o,10**9,lambda x:(lambda m:'board' if 'board' in m.split('standing_chalkboard_01')[-1] else 'frame'))
o=load('water_manhole_cover'); take('manhole',o,150,'manhole')
np.savez(OUT,**out)
