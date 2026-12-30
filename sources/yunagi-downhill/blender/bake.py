"""Everything heavy about light is worked out here once. Proxies that no ray can see are laid over the street and Cycles writes down what reaches them.
usage: bake.py <out> <tex> <sky> <cars> <trees> <bark> <mode> <samples>    mode: sky (bounced + sky light) or sun (is the sun visible), + _at atlas / _pt points / _hi upper lattice / _lat lower lattice without the parked cars, which would swallow some of its points"""
import bpy, sys, json, math, numpy as np, time
import view, course as C
out,tex,sky,car,tree,bark,mode,spp=sys.argv[1:9]; spp=int(spp); sun='sun' in mode; atlas=mode.endswith('_at'); high=mode.endswith('_hi'); lat=mode.endswith('_lat')
O=view.build(out,tex,sky,plain=True,extra=dict(trees=tree,bark=bark,cars=car)); sc=bpy.context.scene; view.cycles(64,64,spp); sc.cycles.use_denoising=False
if lat:
    for o in O['cars']: bpy.data.objects.remove(o)
if high:
    for o in O['trees']: bpy.data.objects.remove(o)
if atlas:
    ch=json.load(open(out+'/charts.json')); W,H=(4096,2048) if sun else (2048,1024); P=[];U=[]
    def grid(c,at,nu,nv):
        a=np.linspace(0,c['w'],nu+1); b_=np.linspace(0,c['h'],nv+1); Q=np.array([[at(x,y) for y in b_] for x in a]); u=(c['x']+a/c['w']*c['pw'])/4096; v=(c['y']+b_/c['h']*c['ph'])/2048
        for i in range(nu):
            for j in range(nv): q=[Q[i,j],Q[i+1,j],Q[i+1,j+1],Q[i,j+1]]; w=[(u[i],v[j]),(u[i+1],v[j]),(u[i+1],v[j+1]),(u[i],v[j+1])]; P.append(q); U.append(w)
    for c in ch:
        k=c['info']; o,ex,ey=(np.array(c[q]) for q in('o','ex','ey'))
        if c['kind']=='wall': z=np.array(k['z']); grid(c,lambda x,y:o+ex*x+ey*y+z*.014,max(1,int(c['w']/3)),max(1,int(c['h']/3)))
        elif c['kind']=='main': grid(c,lambda x,y:C.on_road(k['s0']+x,y-9.2,(C.crown(y-9.2)+.022 if abs(y-9.2)<C.KERB else .072+.012*(abs(y-9.2)-C.KERB)+.012 if min(abs(k['s0']+x-j) for j in C.JUNCTIONS)>C.SIDE else C.crown(5.4)+.022)),int(c['w']/.8),46)
        elif c['kind']=='side': grid(c,lambda x,y:C.frame(k['j'],y-6.2,k['sd']*(x+C.KERB))+np.array([0,(.02+C.crown(5.4) if abs(y-6.2)<3.4 else .086),0]),50,31)
        else: grid(c,lambda x,y:C.quay_at(y,x-100,.03),40,6)
    P=np.array(P,np.float32); U=np.array(U,np.float32); n=np.cross(P[:,1]-P[:,0],P[:,3]-P[:,0])
    for i in range(len(P)):                               # wind every proxy so that it looks away from the wall / up
        pass
    kinds=np.concatenate([[c['kind']!='wall']*(1) for c in ch]) if False else None
    flip=np.zeros(len(P),bool); a=0
    for c in ch:
        m=(max(1,int(c['w']/3))*max(1,int(c['h']/3))) if c['kind']=='wall' else int(c['w']/.8)*46 if c['kind']=='main' else 50*31 if c['kind']=='side' else 240; w=np.array(c['info']['z']) if c['kind']=='wall' else np.array([0,1.,0]); flip[a:a+m]=(n[a:a+m]@w)<0; a+=m
    assert a==len(P); P[flip]=P[flip][:,[1,0,3,2]]; U[flip]=U[flip][:,[1,0,3,2]]; N=None
else:
    S=np.load(out+f'/{"points_hi" if high else "points"}.npz'); p,nn=S['p'],S['n']; q_=S['off'] if lat else None; k_=slice(0,None) if not lat else slice(q_[4,0],q_[4,0]+q_[4,1]) if sun else slice(q_[3,0],q_[3,0]+q_[3,1]); p,nn=p[k_],nn[k_]; W=2048; H=int(math.ceil(len(p)/W)); h=np.array([0.,1.,0.]); e=np.cross(nn,np.where(np.abs(nn[:,1:2])<.9,h,[1.,0,0])); e/=np.linalg.norm(e,axis=1,keepdims=True); f=np.cross(nn,e); r=.004; P=np.stack([p-e*r-f*r,p+e*r-f*r,p+e*r+f*r,p-e*r+f*r],1).astype(np.float32); q=np.cross(P[:,1]-P[:,0],P[:,3]-P[:,0]); fl=(q*nn).sum(1)<0; P[fl]=P[fl][:,[1,0,3,2]]; i=np.arange(len(p)); x,y=i%W,i//W; U=np.stack([np.stack([x/W,y/H],1),np.stack([(x+1)/W,y/H],1),np.stack([(x+1)/W,(y+1)/H],1),np.stack([x/W,(y+1)/H],1)],1).astype(np.float32); U[fl]=U[fl][:,[1,0,3,2]]
im=bpy.data.images.new('bake',W,H,float_buffer=True); m=bpy.data.materials.new('proxy'); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(1,1,1,1); b.inputs['Roughness'].default_value=1; b.inputs['Specular IOR Level'].default_value=0; ti=t.nodes.new('ShaderNodeTexImage'); ti.image=im; t.nodes.active=ti
o=view.mesh('proxy',P,None,dict(UVMap=U),None,m); s=O['sun'].data
for a in ('camera','diffuse','glossy','transmission','volume_scatter','shadow'): setattr(o,'visible_'+a,False)
if sun:
    sc.world.node_tree.nodes['Background'].inputs[1].default_value=0; s.energy=math.pi; s.color=(1,1,1); sc.cycles.max_bounces=0
    for q in bpy.data.materials:
        if q.node_tree and 'Principled BSDF' in q.node_tree.nodes: x=q.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; [q.node_tree.links.remove(l) for l in list(x.links)]; x.default_value=0
else:                                                     # the sun's own light is added in the game; keep only what bounces off other things
    col=bpy.data.collections.new('lit'); [col.objects.link(q) for q in sc.objects if q!=o and q.type=='MESH']; O['sun'].light_linking.receiver_collection=col
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active=o; sc.render.bake.use_clear=True; sc.render.bake.margin=0; t0=time.time(); print('proxies',len(P),'image',W,H,flush=True)
bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=0)
a=np.array(im.pixels[:],np.float32).reshape(H,W,4); np.save(f'{out}/bake_{mode}.npy',a.astype(np.float16)); k=a[...,3]>0; print(mode,'%.0fs'%(time.time()-t0),'covered %.2f'%k.mean(),'mean',a[k][:,:3].mean(0).round(4),'max',a[...,:3].max().round(2),flush=True)
