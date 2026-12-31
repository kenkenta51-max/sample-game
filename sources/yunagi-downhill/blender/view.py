"""Load the generated town into Blender with real materials and sun, for test renders, the .blend file and the light bakes."""
import bpy, sys, json, math, numpy as np
import course as C
from geo import LAYERS
SKY,SUN_E,EV=1.7,3.7,1.45
def b(P): P=np.asarray(P,np.float32); return np.stack([P[...,0],-P[...,2],P[...,1]],-1)       # y-up -> z-up
def mesh(name,P,N=None,uv=None,cols=None,mat=None,smooth=True):
    n=len(P); tri=np.linalg.norm(P[:,2]-P[:,3],axis=1)<1e-6; me=bpy.data.meshes.new(name); V=b(P).reshape(-1,3); me.vertices.add(n*4); me.vertices.foreach_set('co',V.ravel()); cnt=np.where(tri,3,4); st=np.concatenate([[0],np.cumsum(cnt)[:-1]]); keep=np.ones((n,4),bool); keep[tri,3]=False; loops=np.arange(n*4).reshape(n,4)[keep]
    me.loops.add(len(loops)); me.loops.foreach_set('vertex_index',loops.astype(np.int32)); me.polygons.add(n); me.polygons.foreach_set('loop_start',st.astype(np.int32)); me.update(calc_edges=True)
    for k,u in (uv or {}).items(): l=me.uv_layers.new(name=k); l.data.foreach_set('uv',u.reshape(-1,2)[loops].astype(np.float32).ravel())
    for k,(c,dom) in (cols or {}).items():
        a=me.attributes.new(k,'FLOAT_COLOR',dom); d=np.repeat(c,4,0) if dom=='POINT' and len(c)==n else c; d=np.concatenate([d,np.ones((len(d),1))],1) if d.shape[1]==3 else d; a.data.foreach_set('color',d.astype(np.float32).ravel())
    if N is not None: me.normals_split_custom_set(b(N).reshape(-1,3)[loops].tolist())
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
class X:
    """a number inside a material, so that sums can be written as sums"""
    def __init__(s,t,v): s.t,s.v=t,v
    def op(s,o,*a):
        n=s.t.nodes.new('ShaderNodeMath'); n.operation=o
        for i,q in enumerate((s,)+a): q=q.v if isinstance(q,X) else q; (s.t.links.new(q,n.inputs[i]) if hasattr(q,'node') else setattr(n.inputs[i],'default_value',float(q)))
        return X(s.t,n.outputs[0])
    __add__=__radd__=lambda s,o:s.op('ADD',o); __mul__=__rmul__=lambda s,o:s.op('MULTIPLY',o); __sub__=lambda s,o:s.op('SUBTRACT',o); __rsub__=lambda s,o:(s*-1.)+o; __truediv__=lambda s,o:s.op('DIVIDE',o)
    def __rtruediv__(s,o): return X(s.t,o).op('DIVIDE',s)
    def gt(s,o): return s.op('GREATER_THAN',o)
    def mod1(s): return s.op('FRACT')
    def lo(s,o): return s.op('MINIMUM',o)
    def hi(s,o): return s.op('MAXIMUM',o)
    def mix(s,a,b): return s*(b-a)+a if isinstance(b,X) or isinstance(a,X) else s*(b-a)+a
    def step(s,a,b): k=((s-a)/(b-a)).hi(0).lo(1); return k*k*(3-2*k)
def part(t,sock,n=3):
    q=t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(sock,q.inputs[0]); return [X(t,q.outputs[i]) for i in range(3)]
def join(t,a,b,c):
    q=t.nodes.new('ShaderNodeCombineXYZ')
    for i,v in enumerate((a,b,c)): (t.links.new(v.v,q.inputs[i]) if isinstance(v,X) and hasattr(v.v,'node') else setattr(q.inputs[i],'default_value',v.v if isinstance(v,X) else v))
    return q.outputs[0]
def shade3(t,ty,a,b,f=1.):
    m=t.nodes.new('ShaderNodeMix'); m.data_type='RGBA'; m.blend_type=ty
    for i,v in ((6,a),(7,b),(0,f)): v=v.v if isinstance(v,X) else v; (t.links.new(v,m.inputs[i]) if hasattr(v,'node') else setattr(m.inputs[i],'default_value',v))
    return m.outputs[2]
def pic(t,f,cs='Non-Color'): q=t.nodes.new('ShaderNodeTexImage'); q.image=f if not isinstance(f,str) else bpy.data.images.load(f,check_existing=True); q.image.colorspace_settings.name=cs; return q
def panes(mat,rooms):
    """rooms behind the glass, seen through each pane from wherever the camera is"""
    S=np.zeros((14*256,512,4),np.float32); S[...,3]=1
    for i in range(14): a=np.load(f'{rooms}/room_{i}.npy').astype(np.float32); a=a*(.22/np.median(a.mean(2)))**.75; a=a/(1+np.maximum(a.max(2,keepdims=True)-.6,0)*.6); a=a[::max(1,a.shape[0]//256),::max(1,a.shape[1]//512)][:256,:512]; S[i*256:i*256+256,:,:3]=a[::-1]
    im=bpy.data.images.new('rooms',512,14*256,float_buffer=True); im.pixels.foreach_set(S.ravel()); im.pack(); t=mat.node_tree; L=t.links.new; bs=t.nodes['Principled BSDF']; at={}
    for k in 'AB': a=t.nodes.new('ShaderNodeAttribute'); a.attribute_name='d'+k; at[k]=part(t,a.outputs[1])
    uv=t.nodes.new('ShaderNodeUVMap'); uv.uv_map='UVMap'; ux,uy,_=part(t,uv.outputs[0]); g=t.nodes.new('ShaderNodeNewGeometry'); n=part(t,g.outputs['Normal']); V=part(t,g.outputs['Incoming']); on,room,sd=at['A']; w,h,_=at['B']; shop=on.gt(.75); num=lambda v:X(t,v)
    dx=(V[0]*n[1]-V[1]*n[0]); dy=V[2]*-1.; dz=((V[0]*n[0]+V[1]*n[1]+V[2]*n[2])*-1.).lo(-.02); sx=shop.mix(4.,(w+.3).hi(7.)); sy=shop.mix(2.6,3.1); sz=shop.mix(4.,5.5); px=ux+(sx-w)*shop.mix(sd,.5)-sx*.5; py=(uy+shop.mix(.78,.42)).lo(sy-.02)
    dx=dx+1e-5; dy=dy+1e-5; tx=((dx.gt(0)-.5)*sx-px)/dx; ty=(dy.gt(0)*sy-py)/dy; tz=sz*-1./dz; k=tx.lo(ty).lo(tz); qx=(px+dx*k)*shop.mix(4.,7.)/sx; qy=py+dy*k-sy*.5; qz=dz*k+sz*.42; ln=(qx*qx+qy*qy+qz*qz).op('SQRT'); U=(qx.op('ARCTAN2',qz*-1.)/(2*math.pi)+.5).hi(.002).lo(.998); W_=((qy/ln).op('ARCSINE')/math.pi+.5).hi(.004).lo(.996)
    p=pic(t,im); L(join(t,U,(W_+room)/14.,0.),p.inputs[0]); lit=shop.mix(on.gt(.25).mix(.03,.62),1.05)
    e=(sd*7.13).mod1(); o=(sd*13.7).mod1()*.20+.10; x=ux/w; y=uy/h; fold=((x+(y*4.+sd*9.).op('SINE')*.02)*w*46.+sd*30.).op('SINE')*.28+.72; side=(x-(1.-y)*.03).step(o+.012,o).hi((x+(1.-y)*.03).step(1.-o-.012,1.-o))*(.62-e).gt(0); blind=(y-((sd*17.).mod1()*.5+.35)).step(0.,.006)*e.gt(.80); cur=side.hi(blind)*(1.-shop); fold=blind.mix(fold,.95)
    cl=shade3(t,'MIX',(.62,.57,.48,1),shade3(t,'MIX',(.50,.52,.50,1),(.36,.20,.15,1),(sd*31.).mod1().gt(.6)),(sd*5.3).mod1()); sc=lambda c,f:(lambda q:(q.__setattr__('operation','SCALE'),L(c,q.inputs[0]),L(f.v,q.inputs['Scale']),q.outputs[0])[-1])(t.nodes.new('ShaderNodeVectorMath'))
    c=shade3(t,'MULTIPLY',sc(cl,fold*on.gt(.25).mix(.35,1.)),(.14,.105,.075,1)); [t.links.remove(l) for l in list(t.links) if l.to_socket==bs.inputs['Emission Color']]; L(shade3(t,'MIX',sc(p.outputs[0],lit),c,cur),bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value=.95; bs.inputs['Roughness'].default_value=.015
def wet(mat,shade,kind):
    """puddles, damp and road paint from the same sheet the game reads"""
    t=mat.node_tree; L=t.links.new; bs=t.nodes['Principled BSDF']; src={k:bs.inputs[k].links[0].from_socket for k in ('Base Color','Roughness','Normal')}; nm=src['Normal'].node; uv=t.nodes.new('ShaderNodeUVMap'); uv.uv_map='light'; s=pic(t,shade); L(uv.outputs[0],s.inputs[0]); _,w,line=part(t,s.outputs[0]); r_,g_,b_=part(t,src['Base Color']); lum=(r_+g_+b_)/3.; rough=X(t,src['Roughness']); geo=t.nodes.new('ShaderNodeNewGeometry')
    def cloud(k): q=t.nodes.new('ShaderNodeTexNoise'); q.inputs['Scale'].default_value=k; q.inputs['Detail'].default_value=4; L(geo.outputs['Position'],q.inputs['Vector']); return X(t,q.outputs[0])
    big,mid=cloud(.23),cloud(1.7); f=(big*.55+mid*.22+.66); col=shade3(t,'MULTIPLY',src['Base Color'],join(t,f,f,f))
    if kind: p=line.step(.47,.53)*((mid*.75+lum*.9).step(.30,.62)*.65+.30); a=lum*.9+.7; col=shade3(t,'MIX',col,join(t,a*.50,a*.49,a*.46),p); rough=(p*.6).mix(rough,.6)
    damp=w.step(.02,.45); pud=(w+(lum-.2)*(-.55 if kind==1 else -.12)+(mid-.5)*.22).step(.50,.82)*(.75 if kind==1 else 1.); d=1.-damp*.45; col=shade3(t,'MULTIPLY',col,join(t,d,d,d)); L(col,bs.inputs['Base Color']); L(pud.mix((damp*.8).mix(rough,.42),.03).v,bs.inputs['Roughness']); L((1.-pud*.97).v,nm.inputs[0])
def surf(name,tex,k,plain=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; t=m.node_tree; N,Lk=t.nodes,t.links.new; bs=N['Principled BSDF']; at=N.new('ShaderNodeAttribute'); at.attribute_name='tint'; im=N.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(f'{tex}/{k}.jpg',check_existing=True); mix=N.new('ShaderNodeMix'); mix.data_type='RGBA'; mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1
    if k=='signs': q=N.new('ShaderNodeTexImage'); q.image=bpy.data.images.load(f'{tex}/signs_t.png',check_existing=True); q.image.colorspace_settings.name='Non-Color'; Lk(q.outputs[0],mix.inputs[0])
    Lk(im.outputs[0],mix.inputs[6]); Lk(at.outputs[0],mix.inputs[7]); Lk(mix.outputs[2],bs.inputs['Base Color']); nr=N.new('ShaderNodeTexImage'); nr.image=bpy.data.images.load(f'{tex}/{k}_n.jpg',check_existing=True); nr.image.colorspace_settings.name='Non-Color'; sp=N.new('ShaderNodeSeparateColor'); Lk(nr.outputs[0],sp.inputs[0]); Lk(sp.outputs[2],bs.inputs['Roughness']); cb=N.new('ShaderNodeCombineColor'); Lk(sp.outputs[0],cb.inputs[0]); Lk(sp.outputs[1],cb.inputs[1]); cb.inputs[2].default_value=.95; nm=N.new('ShaderNodeNormalMap'); nm.inputs[0].default_value=.9; Lk(cb.outputs[0],nm.inputs[1])
    if not plain: Lk(nm.outputs[0],bs.inputs['Normal'])
    e=N.new('ShaderNodeAttribute'); e.attribute_name='em'; mu=N.new('ShaderNodeMath'); mu.operation='MULTIPLY'; mu.inputs[1].default_value=1; Lk(e.outputs[2],mu.inputs[0]); Lk(mix.outputs[2],bs.inputs['Emission Color']); Lk(mu.outputs[0],bs.inputs['Emission Strength'])
    if k=='metal': bs.inputs['Metallic'].default_value=.55
    return m
def sky_sun(sky):
    wd=bpy.data.worlds.new('sky'); bpy.context.scene.world=wd; wd.use_nodes=True; t=wd.node_tree; e=t.nodes.new('ShaderNodeTexEnvironment'); im=bpy.data.images.load(sky); W_,H_=im.size; px=np.array(im.pixels[:],np.float32).reshape(H_,W_,4); lum=px[...,:3].mean(2); iy,ix=np.unravel_index(np.argmax(lum),lum.shape)
    az=(ix+.5)/W_*2*math.pi-math.pi; sd=b(np.array(C.SUN)); have=math.atan2(math.sin(-az),-math.cos(-az)) if False else None
    d0=np.array([math.cos(-az),math.sin(-az)]); rot=math.atan2(sd[1],sd[0])-math.atan2(d0[1],d0[0]); px[...,:3]=np.minimum(px[...,:3],6.)      # the sun itself is a lamp, so take it out of the picture
    im2=bpy.data.images.new('sky',W_,H_,float_buffer=True); im2.pixels.foreach_set(px.ravel()); im2.pack(); e.image=im2; tc=t.nodes.new('ShaderNodeTexCoord'); mp=t.nodes.new('ShaderNodeMapping'); mp.vector_type='POINT'; mp.inputs['Rotation'].default_value=(0,0,-rot); t.links.new(tc.outputs['Generated'],mp.inputs[0]); t.links.new(mp.outputs[0],e.inputs[0]); t.links.new(e.outputs[0],t.nodes['Background'].inputs[0]); t.nodes['Background'].inputs[1].default_value=SKY
    print('sky mean',px[...,:3].mean((0,1)),'sun at',ix/W_,iy/H_,'peak',lum.max(),'elev',math.degrees((iy+.5)/H_*math.pi-math.pi/2),'want',math.degrees(math.asin(sd[2])))
    s=bpy.data.lights.new('sun','SUN'); s.angle=.012; s.energy=SUN_E; s.color=(1.,.80,.50); so=bpy.data.objects.new('sun',s); bpy.context.scene.collection.objects.link(so); from mathutils import Vector; so.rotation_euler=Vector(b(np.array(C.SUN))).to_track_quat('Z','Y').to_euler()
    return so
def leaf_glow(t,bs,mx,im):
    bs.inputs['Roughness'].default_value=.55; o=t.nodes['Material Output']; tr=t.nodes.new('ShaderNodeBsdfTranslucent'); a=t.nodes.new('ShaderNodeAddShader'); sc=t.nodes.new('ShaderNodeMix'); sc.data_type='RGBA'; sc.blend_type='MULTIPLY'; sc.inputs[0].default_value=1; sc.inputs[7].default_value=(.9,1.,.35,1); t.links.new(mx.outputs[2],sc.inputs[6]); t.links.new(sc.outputs[2],tr.inputs[0]); tp=t.nodes.new('ShaderNodeBsdfTransparent'); ms=t.nodes.new('ShaderNodeMixShader'); t.links.new(im.outputs[1],ms.inputs[0]); t.links.new(tp.outputs[0],ms.inputs[1]); t.links.new(tr.outputs[0],a.inputs[0]); t.links.new(bs.outputs[0],a.inputs[1]); m2=t.nodes.new('ShaderNodeMixShader'); m2.inputs[0].default_value=.42; t.links.new(bs.outputs[0],m2.inputs[1]); t.links.new(tr.outputs[0],m2.inputs[2]); t.links.new(m2.outputs[0],ms.inputs[2]); [t.links.remove(l) for l in list(t.links) if l.to_socket==bs.inputs['Alpha']]; t.links.new(ms.outputs[0],o.inputs[0])
def placed(src,p,yaw,k,pitch=0.):
    from mathutils import Matrix,Vector
    out=[]
    for m in src: o=bpy.data.objects.new(m.name,m); o.matrix_world=Matrix.Translation(Vector(b(np.array(p,float))))@Matrix.Rotation(yaw,4,'Z')@Matrix.Rotation(pitch,4,'X')@Matrix.Scale(k,4); bpy.context.scene.collection.objects.link(o); out.append(o)
    return out
def trees(out,npz,tex,bark):
    D=np.load(npz); lay=json.load(open(out+'/layout.json')); M=[]; res=[]
    bm=bpy.data.materials.new('bark'); bm.use_nodes=True; t=bm.node_tree; im=t.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(bark); t.links.new(im.outputs[0],t.nodes['Principled BSDF'].inputs['Base Color']); t.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9
    lm=bpy.data.materials['leaf']
    for i in range(3):
        F=D[f'F{i}']; f=np.concatenate([F,F[:,2:]],1); a=mesh(f'bark{i}',D[f'P{i}'][f],D[f'N{i}'][f],dict(UVMap=D[f'U{i}'][f]),None,bm); c=mesh(f'crown{i}',D[f'LP{i}'],D[f'LN{i}'],dict(UVMap=D[f'LU{i}']),dict(tint=(D[f'LC{i}'].reshape(-1,3),'POINT')),lm); M.append([a.data,c.data]); [bpy.data.objects.remove(q) for q in (a,c)]
    for j,(x,y,z,yaw,k,s) in enumerate(lay['trees']): res+=placed(M[j%3],(x,y,z),yaw,k)
    return res
def parked(out,car,lod=True):
    T=json.load(open(car+'/cars.json')); WD=np.load(car+'/wheels.npz'); M=[]; res=[]
    for i,t in enumerate(T):
        D=np.load(f'{car}/car{i}.npz'); P,N,U=[D[a+'0'][D['I0'][:,[0,1,2,2]]] for a in 'PNU']; k=np.round(U[:,0,0]); k=np.where(U[:,0,0]>-.5,0,k); ms=[]
        for sel,mm in ((k==0,carmat(car,i)),(k==-1,flat((.2,.2,.2),.34,1)),(k==-2,flat((.03,.03,.03),.4)),(k==-3,flat((.004,.004,.004),.9)),(k==-4,flat((.7,.7,.7),.05))):
            if sel.any(): o=mesh(f'car{i}',P[sel],N[sel],dict(UVMap=U[sel]),None,mm); ms.append(o.data); bpy.data.objects.remove(o)
        Wp=[];Wn=[];Wc=[]; q=str(i%3) if i<5 else '1'; I=WD['I'+q][:,[0,1,2,2]]; J=WD['I'+q][:,[2,1,0,0]]; w_=t['W']/2-(.155 if i<5 else .2)
        for x in t['wh']:
            for sd in (-1,1): A=(WD['P'+q]*np.array([sd,t['wr'],t['wr']])+np.array([sd*w_,t['wr'],x-t['L']/2]))[I if sd>0 else J]; B=(WD['N'+q]*np.array([sd,1,1]))[I if sd>0 else J]; Wp.append(A); Wn.append(B); Wc.append(WD['K'+q][:,:3][I if sd>0 else J])
        w=mesh(f'wheels{i}',np.concatenate(Wp).astype(np.float32),np.concatenate(Wn),None,dict(c=(np.concatenate(Wc).reshape(-1,3),'POINT')),attr('c')); ms.append(w.data); bpy.data.objects.remove(w); M.append(ms)
    for c in json.load(open(out+'/parked.json')): res+=placed(M[c['type']],c['p'],-C.heading(c['s'])+(math.pi if c['dir']<0 else 0)+c['yaw'],1.,(-1 if c['dir']>0 else 1)*math.atan(C.slope(c['s'])))
    for o in res: q=(hash((round(o.location.x,2),round(o.location.y,2)))%1000)/1000; o.color=(*[(.20,.21,.215),(.012,.015,.018),(.20,.014,.013),(.014,.036,.078),(.54,.51,.45),(.078,.10,.07),(.27,.32,.36),(.028,.115,.145)][int(q*8)],1)
    return res
def flat(c,r,coat=0): q=bpy.data.materials.new('p'); q.use_nodes=True; b_=q.node_tree.nodes['Principled BSDF']; b_.inputs['Base Color'].default_value=(*c,1); b_.inputs['Roughness'].default_value=r; b_.inputs['Coat Weight'].default_value=coat; (coat and ob(q.node_tree,b_)); return q
def ob(t,b_): i=t.nodes.new('ShaderNodeObjectInfo'); t.links.new(i.outputs['Color'],b_.inputs['Base Color'])
def attr(n): m=bpy.data.materials.new('w'); m.use_nodes=True; at=m.node_tree.nodes.new('ShaderNodeAttribute'); at.attribute_name=n; b_=m.node_tree.nodes['Principled BSDF']; m.node_tree.links.new(at.outputs[0],b_.inputs['Base Color']); b_.inputs['Roughness'].default_value=.45; return m
def carmat(car,i):
    m=bpy.data.materials.new('car'); m.use_nodes=True; t=m.node_tree; N=t.nodes; L=t.links.new; bs=N['Principled BSDF']; I=lambda f,c:(lambda q:(setattr(q,'image',bpy.data.images.load(f,check_existing=True)),setattr(q.image.colorspace_settings,'name',c),q)[2])(N.new('ShaderNodeTexImage')); a=I(f'{car}/car{i}.png','sRGB'); k=I(f'{car}/car{i}_a.png','Non-Color'); g=I(f'{car}/car{i}_m.png','Non-Color'); x=N.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; oi=N.new('ShaderNodeObjectInfo'); L(oi.outputs['Color'],x.inputs[7]); L(k.outputs[0],x.inputs[0]); L(a.outputs[0],x.inputs[6]); L(x.outputs[2],bs.inputs['Base Color']); s=N.new('ShaderNodeSeparateColor'); L(g.outputs[0],s.inputs[0]); L(s.outputs[1],bs.inputs['Roughness']); L(k.outputs[0],bs.inputs['Coat Weight']); return m
def build(out,tex,sky,plain=False,only=None,extra=None,fine=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; Z=np.load(out+'/town.npz'); g={k[2:]:Z[k] for k in Z.files if k[0]=='g'}; w={k[2:]:Z[k] for k in Z.files if k[0]=='w'}; l={k[2:]:Z[k] for k in Z.files if k[0]=='l'}; O={}
    for i,k in enumerate(LAYERS):
        m=g['La']==i
        if only is not None: m&=np.isin(g['K'],only)
        if m.any(): O[k]=mesh('town_'+k,g['P'][m],g['N'][m],dict(UVMap=g['U'][m],light=g['A'][m]),dict(tint=(g['T'][m],'POINT'),em=(np.repeat(g['em'][m][:,None],3,1),'POINT')),surf(k,tex,k,plain))
    gm=bpy.data.materials.new('glass'); gm.use_nodes=True; t=gm.node_tree; bs=t.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value=.04; bs.inputs['Base Color'].default_value=(.015,.017,.018,1); a=t.nodes.new('ShaderNodeAttribute'); a.attribute_name='lit'; t.links.new(a.outputs[0],bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value=1.
    lit=np.where(w['D'][:,:1]>.75,1.,np.where(w['D'][:,:1]>.25,.6,0.))*np.array([.17,.105,.060]); m=np.ones(len(lit),bool) if only is None else np.isin(w['K'],only); O['glass']=mesh('glass',w['P'][m],w['N'][m],dict(UVMap=w['U'][m]),dict(lit=(lit[m],'POINT'),dA=(w['D'][m][:,:3],'POINT'),dB=(np.pad(w['D'][m][:,3:5],((0,0),(0,1))),'POINT')),gm)
    if fine: panes(gm,fine[0]); [wet(O[k].data.materials[0],fine[1],v) for k,v in dict(asphalt=2,cobble=1,pave=0).items() if k in O]
    lm=bpy.data.materials.new('leaf'); lm.use_nodes=True; t=lm.node_tree; bs=t.nodes['Principled BSDF']; im=t.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load(tex+'/leaves.png'); at=t.nodes.new('ShaderNodeAttribute'); at.attribute_name='tint'; mx=t.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'; mx.blend_type='MULTIPLY'; mx.inputs[0].default_value=1; t.links.new(im.outputs[0],mx.inputs[6]); t.links.new(at.outputs[0],mx.inputs[7]); t.links.new(mx.outputs[2],bs.inputs['Base Color']); t.links.new(im.outputs[1],bs.inputs['Alpha']); leaf_glow(t,bs,mx,im)
    m=np.ones(len(l['P']),bool) if only is None else np.isin(l['K'],only); O['leaf']=mesh('leaves',l['P'][m],None if fine else l['N'][m],dict(UVMap=l['U'][m]),dict(tint=(l['T'][m],'POINT')),lm)
    if fine:                                                  # mortar behind the kerb stones
        q=[]; K,S=C.KERB,C.SIDE; cut=[-52]+[x for j in C.JUNCTIONS for x in (j-S,j+S)]+[768]; rows=lambda A:[q.extend(np.array([A[i][k],A[i+1][k],A[i+1][k+1],A[i][k+1]]) for k in (0,1)) for i in range(len(A)-1)]
        for sd in (-1,1):
            for a,b_ in zip(cut[::2],cut[1::2]): rows([[C.on_road(x,sd*u,h) for u,h in ((K+.022,-.1),(K+.022,.052),(K+.18,.06))] for x in np.linspace(a,b_,int((b_-a)/1.6)+2)])
            for j in C.JUNCTIONS: [rows([[C.frame(j,e*v,sd*u)+np.array([0,h,0]) for v,h in ((S+.024,-.1),(S+.024,.05),(S+.18,.06))] for u in np.arange(5.4,62,2)]) for e in (-1,1)]
        O['mortar']=mesh('mortar',np.array(q,np.float32),mat=flat((.03,.028,.025),.95))
    if extra: O['trees']=trees(out,extra['trees'],tex,extra['bark']); O['cars']=parked(out,extra['cars'])
    O['sun']=sky_sun(sky)
    return O
def camera(s,u,h,s2,u2,h2,lens=32):
    from mathutils import Vector
    c=bpy.data.cameras.new('cam'); c.lens=lens; o=bpy.data.objects.new('cam',c); bpy.context.scene.collection.objects.link(o); p=Vector(b(C.on_road(s,u,h))); q=Vector(b(C.on_road(s2,u2,h2))); o.location=p; o.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.camera=o; return o
def cycles(w,h,n):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; c=sc.cycles; c.samples=n; c.use_denoising=True; c.max_bounces=6; c.diffuse_bounces=4; c.device='CPU'; c.transparent_max_bounces=40; sc.render.resolution_x=w; sc.render.resolution_y=h; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.render.image_settings.file_format='PNG'; sc.render.use_persistent_data=True
if __name__=='__main__':
    out,tex,sky,car,tree,bark,dst=sys.argv[1:8]; views=json.loads(sys.argv[8]); w,h,n=map(int,sys.argv[9].split('x')); build(out,tex,sky,extra=dict(trees=tree,bark=bark,cars=car),fine=sys.argv[10:12] if len(sys.argv)>11 else None); cycles(w,h,n); bpy.context.scene.view_settings.exposure=EV+.55
    if dst.endswith('.blend'): camera(*views[0]); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=dst,compress=True); sys.exit()
    for i,v in enumerate(views): bpy.context.scene.view_settings.exposure=EV+(v[7] if len(v)>7 else .4); camera(*v[:7]); bpy.context.scene.render.filepath=f'{dst}_{i}.png'; bpy.ops.render.render(write_still=True)
