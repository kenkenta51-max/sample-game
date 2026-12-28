import bpy,numpy as np
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='ph/models/namaqualand_cliff_02/namaqualand_cliff_02.gltf')
o=[x for x in bpy.data.objects if x.type=='MESH'][0];bpy.context.view_layer.objects.active=o
for nm,r in(('hi',.30),('lo',.06)):
    d=o.modifiers.new('d','DECIMATE');d.ratio=r;d.use_collapse_triangulate=True
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();m.calc_normals_split()
    nl=len(m.loops);vi=np.empty(nl,int);m.loops.foreach_get('vertex_index',vi);co=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('co',co);co=co.reshape(-1,3)
    uv=np.empty(nl*2,np.float32);m.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2);vn=np.empty(len(m.vertices)*3,np.float32);m.vertices.foreach_get('normal',vn);vn=vn.reshape(-1,3)
    t=np.empty(len(m.loop_triangles)*3,int);m.loop_triangles.foreach_get('loops',t)
    key=np.concatenate([vi[:,None],np.round(uv*16384).astype(int)],1);u,ix,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.reshape(-1)
    P=co[vi[ix]];N=vn[vi[ix]];U=uv[ix];I=inv[t]
    M=lambda a:np.stack([a[:,0],a[:,2],-a[:,1]],1)
    np.savez('cliff_'+nm+'.npz',P=M(P),N=M(N),U=U,I=I);print('CL',nm,len(P),len(I)//3,P.min(0),P.max(0))
    e.to_mesh_clear();o.modifiers.clear()
