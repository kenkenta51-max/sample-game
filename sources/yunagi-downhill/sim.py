import bpy,numpy as np,sys,struct,math,time
g=sys.argv[sys.argv.index('--')+1];z=np.load('anim.npz');WARM=int(z['WARM'])
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene
n=len(z['body_co']);sc.frame_start=1;sc.frame_end=n;sc.render.fps=24
def pc2(p,a):
    with open(p,'wb') as f:f.write(struct.pack('<12siiffi',b'POINTCACHE2\0',1,a.shape[1],1.0,1.0,a.shape[0]));f.write(a.astype('<f4').tobytes())
def mk(n_,co,q):
    m=bpy.data.meshes.new(n_);m.from_pydata([tuple(map(float,v)) for v in co[0]],[],[tuple(map(int,x)) for x in q]);o=bpy.data.objects.new(n_,m);sc.collection.objects.link(o)
    p=__import__('os').path.abspath(f'{g}_{n_}.pc2');pc2(p,co);c=o.modifiers.new('mc','MESH_CACHE');c.cache_format='PC2';c.filepath=p;c.frame_start=1;return o
b=mk('col',z['bodyfat_co' if g=='shirt' else 'body_co'],z['body_q']);b.modifiers.new('col','COLLISION');b.collision.thickness_outer=.004;b.collision.thickness_inner=.02;b.collision.cloth_friction=12;b.collision.damping=.3
o=mk(g,z[g+'_co'],z[g+'_q'])
o.shape_key_add(name='Basis');kb=o.shape_key_add(name='rest');kb.data.foreach_set('co',z[g+'_rest'].astype(np.float32).ravel());kb.value=0
vg=o.vertex_groups.new(name='pin');[vg.add([i],float(w),'REPLACE') for i,w in enumerate(z[g+'_pin'])]
c=o.modifiers.new('cl','CLOTH');s=c.settings;s.quality=7;s.vertex_group_mass='pin';s.pin_stiffness=1.5
J=g=='jeans'
s.mass=.4 if J else .16;s.air_damping=1.2
s.tension_stiffness=s.compression_stiffness=30 if J else 14;s.shear_stiffness=18 if J else 6;s.bending_stiffness=6. if J else .8
s.tension_damping=s.compression_damping=8;s.shear_damping=6;s.bending_damping=.6
s.time_scale=1.0;s.rest_shape_key=o.data.shape_keys.key_blocks['rest']
cs=c.collision_settings;cs.collision_quality=4;cs.distance_min=.004;cs.use_self_collision=not J;cs.self_distance_min=.003;cs.self_friction=4
c.point_cache.frame_start=1;c.point_cache.frame_end=n
# head wind in the board frame: it swings as the board turns side-on, with gusts
def emp(t,st,**k):
    bpy.ops.object.effector_add(type=t,location=(0,0,0));e=bpy.context.object;e.field.strength=st
    for a,v in k.items():setattr(e.field,a,v)
    return e
w=emp('WIND',0,noise=1.2,flow=.4);tb=emp('TURBULENCE',0,size=.22,noise=1.,flow=0)
sys.path.insert(0,'.')
FPS=24
def ease(x):x=min(max(x,0),1);return x**3*(x*(x*6-15)+10)
for f in range(0,n,4):
    t=((f-WARM)%192)/24 if f>=WARM else 0;a=ease((t-1.9)/1)*(1-ease((t-5.9)/1.1));r=ease((f-10)/30)
    # travel direction in the board frame: board nose is +x; crouch yaw 88deg, slide 12deg
    yaw=math.radians(88+(12-88)*a);d=(math.cos(math.pi/2-yaw),math.sin(math.pi/2-yaw),0)
    from mathutils import Vector
    w.rotation_euler=(-Vector(d)+Vector((0,0,.12))).to_track_quat('Z','Y').to_euler();w.keyframe_insert('rotation_euler',frame=f+1)
    w.field.strength=(260 if not J else 160)*r*.12*(1-.25*a);w.field.keyframe_insert('strength',frame=f+1)
    tb.field.strength=(9 if not J else 3)*r;tb.field.keyframe_insert('strength',frame=f+1)
    tb.location=(math.sin(f*2*math.pi/192*3)*.5,f*.06%1.,0);tb.keyframe_insert('location',frame=f+1)
out=np.zeros((n,len(o.data.vertices),3),np.float32);t0=time.time()
for f in range(n):
    sc.frame_set(f+1);e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());buf=np.empty(len(o.data.vertices)*3,np.float32);e.data.vertices.foreach_get('co',buf);out[f]=buf.reshape(-1,3)
    if f%64==0:print('F',f,round(time.time()-t0,1),float(np.abs(out[f]).max()),flush=True);np.save(g+'_sim_part.npy',out[:f+1])
np.save(g+'_sim.npy',out);print('DONE',flush=True)
