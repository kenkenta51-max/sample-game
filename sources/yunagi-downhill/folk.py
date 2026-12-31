"""Passers-by, step 1: a MakeHuman (CC0) body in a relaxed pose, clothes cut around it as loose shells and dropped on it as cloth.
usage: MAKEHUMAN_DATA=... <python with bpy, scipy, skimage> folk.py <out folder> <number in cast>"""
import sys, os, json, math, time, numpy as np, bpy
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
import people as P
from cast import CAST
BI=P.BI; n_=P.n; C01=lambda x:np.clip(x,0,1); ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(C01((x-a)/(b-a)))
smin=lambda a,b,k:np.minimum(a,b)-k*.25*np.maximum(k-np.abs(a-b),0)**2/k**2*1.
def rig(J): HD={b:J[P.SK['bones'][P.SRC[b]]['head']].copy() for b in P.BN}; TL={b:(HD[{'uarm':'farm','farm':'hand','thigh':'shin','shin':'foot'}[b[:-1]]+b[-1]] if b[:-1] in('uarm','farm','thigh','shin') else J[P.SK['bones'][P.SRC[b]]['tail']]).copy() for b in P.BN}; return HD,TL
def mats(R,pos,HD): M=np.zeros((len(P.BN),3,4)); [(M.__setitem__((i,slice(None),slice(0,3)),R[b]),M.__setitem__((i,slice(None),3),pos[b]-R[b]@HD[b])) for i,b in enumerate(P.BN)]; return M
def bindpose(HD,TL,sit):
    """standing with the arms a little away from the body, so that sleeves and sides stay two things"""
    if sit: return P.pose('sit',0.,HD,TL)
    I=np.eye(3); R={b:I for b in P.BN}
    for s in 'LR':
        g=1 if s=='L' else -1; R['uarm'+s]=P.align(TL['uarm'+s]-HD['uarm'+s],np.array([g*.40,-.02,-.92])); R['farm'+s]=P.align(R['uarm'+s]@(TL['farm'+s]-HD['farm'+s]),np.array([g*.24,-.20,-.95]))@R['uarm'+s]; R['hand'+s]=R['farm'+s]
    pos={'hips':HD['hips'].copy()}
    for b in P.BN[1:]: pos[b]=pos[P.PAR[b]]+R[P.PAR[b]]@(HD[b]-HD[P.PAR[b]])
    return R,pos
skin=lambda V,W,M:np.einsum('nk,kij,nj->ni',W,M,np.c_[V,np.ones(len(V))])
class Near:
    """signed distance to a piece of skin, from dense samples"""
    def __init__(s,V,T,N,whole=None,mine=None): s.w=whole; s.mine=mine; c=V[T]; w=np.array([[1,0,0],[0,1,0],[0,0,1],[1/3,1/3,1/3],[.5,.5,0],[0,.5,.5],[.5,0,.5]]); q=np.einsum('sk,tkj->tsj',w,c).reshape(-1,3); m=np.einsum('sk,tkj->tsj',w,N[T]).reshape(-1,3); s.p=q; s.n=m/np.maximum(np.linalg.norm(m,axis=1,keepdims=True),1e-9); s.k=cKDTree(q)
    def __call__(s,x):
        d,i=s.k.query(x,k=3,workers=-1); w=1/(d+1e-4)**2; w/=w.sum(1,keepdims=True); v=((x[:,None]-s.p[i])*s.n[i]).sum(2); sg=np.sign((v*w).sum(1)); near=(v*w).sum(1); r=d[:,0]; 
        if s.w is not None: j=s.w.k.query(x,workers=-1)[1]//7; return np.linalg.norm(x-s.p[i[:,0]],axis=1)*np.where((s.w(x)<0)&s.mine[j],-1,1)
        return np.where(r<.012,near,sg*r)
def cut(v,t,f):
    """keep f<0, splitting the triangles the line crosses so the rim is clean"""
    d=f(v); d=np.where(np.abs(d)<1e-5,-1e-5,d); out=[]; V=[v]; n=len(v); E={}; X=[]
    def mid(a,b):
        nonlocal n
        k=(min(a,b),max(a,b))
        if k not in E: q=d[a]/(d[a]-d[b]); X.append(v[a]+(v[b]-v[a])*q); E[k]=n; n+=1
        return E[k]
    s=d[t]<0; c=s.sum(1); out=[t[c==3]]; L=[]
    for q,m in zip(t[(c>0)&(c<3)],s[(c>0)&(c<3)]):
        while not (m[0] and not m[2]): q=np.roll(q,1); m=np.roll(m,1)
        a,b,e=q
        if m[1]: x,y=mid(b,e),mid(a,e); L+=[(a,b,x),(a,x,y)]
        else: x,y=mid(a,b),mid(a,e); L+=[(a,x,y)]
    v2=np.concatenate([v,np.array(X).reshape(-1,3)]); t2=np.concatenate([out[0],np.array(L,int).reshape(-1,3)]); u,i=np.unique(t2,return_inverse=True); return v2[u],i.reshape(-1,3)
def grid(lo,hi,h): a=[np.arange(lo[i],hi[i]+h,h) for i in range(3)]; g=np.stack(np.meshgrid(*a,indexing='ij'),-1); return a,g,g.reshape(-1,3)
def iso(F,a,h):
    v,t,_,_=marching_cubes(F.astype(np.float32),0.); v=v*h+[q[0] for q in a]; c=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); return v,(t if (c*(v[t].mean(1)-v.mean(0))).sum()>0 else t[:,::-1])
def big(v,t,k=1):
    """the k largest connected pieces"""
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    e=np.concatenate([t[:,:2],t[:,1:]]); m,l=cc(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),)*2),False); c=np.bincount(l[t[:,0]],minlength=m); keep=np.isin(l[t[:,0]],np.argsort(-c)[:k]); u,i=np.unique(t[keep],return_inverse=True); return v[u],i.reshape(-1,3)
def rim(t): e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1); u,c=np.unique(e,axis=0,return_counts=True); return np.unique(u[c==1])
def even(v,t):
    """slivers out: collapse short edges, then let the corners share the space"""
    import fast_simplification as fs
    a,b=fs.simplify(v.astype(np.float32),t.astype(np.int32),target_count=int(len(t)*.62),agg=1); a=a.astype(float); r=rim(b); f=np.ones(len(a),bool); f[r]=False
    for _ in range(4): q=relax(a,b,1,.5); a=np.where(f[:,None],q,a)
    return a,b
def fall(F,h,z,z0,taper):
    """cloth hangs: below z0 no slice is narrower than the one above, less the taper"""
    for k in range(F.shape[2]-2,-1,-1):
        if z[k]<z0: F[:,:,k]=np.minimum(F[:,:,k],F[:,:,k+1]+(taper(z[k]) if callable(taper) else taper)*h)
    return F
class Body: pass
def person(c):
    V,J=P.body(**c['body']); HD,TL=rig(J); B=Body(); B.c=c; B.sit=c.get('sit',0)
    for t,w in c.get('face',{}).items():
        for sd in (('l-','r-') if t.startswith('*') else ('',)): P.tgt  # shape targets are applied inside body()
    R,pos=bindpose(HD,TL,B.sit); M=mats(R,pos,HD); M[:,2,3]-=0; B.M=M; B.HD,B.TL=HD,TL; B.V=skin(V,P.WM,M); B.W=P.WM
    T=P.tris(P.grp['body']); ft=np.unique(T); B.z=B.V[ft,2].min(); B.V[:,2]-=B.z; B.M[:,2,3]-=B.z; B.T=T; B.N=P.vnorm(B.V,T); B.own=P.WM.argmax(1); B.J={b:B.M[BI[b],:,:3]@HD[b]+B.M[BI[b],:,3] for b in P.BN}; B.E={b:B.M[BI[b],:,:3]@TL[b]+B.M[BI[b],:,3] for b in P.BN}; B.H=B.V[ft,2].max(); B.k=B.H/1.7; return B
def part(B,names,th=.15): ix=[BI[n] for n in names]; m=B.W[:,ix].sum(1)[B.T].min(1)>th; B.near=getattr(B,'near',None) or Near(B.V,B.T,B.N); return Near(B.V,B.T[m],B.N,B.near,m)
ALL=lambda *q:[a+s for a in q for s in 'LR']
def top(B,h=.0125):
    c=B.c; k=B.k; ch=B.J['chest']; nk=B.J['neck']; hem=c.get('hem',.90)*k if not B.sit else B.J['hips'][2]-.02*k; ez=c.get('ease',.016); lo=np.array([-.52,-.32,hem-.03])*[k,k,1]; hi=np.array([.52,.30,nk[2]+.09]); lo[1]+=nk[1]; hi[1]+=nk[1]
    if B.sit: lo[1]-=.25
    a,g,q=grid(lo,hi,h); body=['hips','spine','chest','neck']+(ALL('thigh') if hem<B.J['thighL'][2] and not B.sit else [])+(ALL('shin') if hem<B.J['shinL'][2]+.05 else []); D=part(B,body)(q).reshape(g.shape[:3]); z=a[2]
    bust=B.J['uarmL'][2]-.13*k; D=gaussian_filter(D,1.6)-ez; D=fall(D,h,z,bust,(lambda zz:c.get('taper',.10) if zz>B.J['hips'][2]+.02 else c.get('flare',.0)) if not B.sit else .10); F=D
    for s in 'LR':
        A=gaussian_filter(part(B,['uarm'+s,'farm'+s])(q).reshape(D.shape),1.2); e,w,u=B.J['farm'+s],B.J['hand'+s],B.J['uarm'+s]; l=(q-e)@n_(w-e)/np.linalg.norm(w-e); m=(q-u)@n_(e-u)/np.linalg.norm(e-u); A=A-(ez*.9+c.get('slv',.004)*np.clip(m,0,2)).reshape(D.shape); long=c.get('sleeve','long')=='long'; en=((l-1.0)*np.linalg.norm(w-e) if long else (m-c.get('slen',.62))*np.linalg.norm(e-u)).reshape(D.shape); F=smin(F,np.maximum(A,en),.035*k)
    F=gaussian_filter(F,.8); v,t=iso(F,a,h); ny=nk[1]; nz=nk[2]+c.get('neckz',.022)*k
    v,t=cut(v,t,lambda p:p[:,2]-(nz+.42*(p[:,1]-ny)+c.get('scoop',0)*np.minimum(p[:,1]-ny,0)*1.) if 1 else 0)
    ar,tr=part(B,ALL('uarm','farm','hand')),part(B,body); v,t=cut(v,t,lambda p:np.where((np.abs(p[:,0])>.10*k)&(ar.k.query(p)[0]<tr.k.query(p)[0]),-1,hem-p[:,2]+(.085*k*ss(-.02,-.13,p[:,1]-B.J['hips'][1]) if B.sit else 0)))
    for s in 'LR':
        e,w,u=B.J['farm'+s],B.J['hand'+s],B.J['uarm'+s]; sg=1 if s=='L' else -1
        o,ax,n=(e,n_(w-e),np.linalg.norm(w-e)-h*.9) if c.get('sleeve','long')=='long' else (u,n_(e-u),np.linalg.norm(e-u)*c.get('slen',.62)-h*.9)
        def f(p,o=o,ax=ax,n=n): l=(p-o)@ax; r=np.linalg.norm(p-o-l[:,None]*ax,axis=1); return np.where((r<(.075 if n>.2 and c.get('sleeve','long')=='long' else .115)*k+ez)&(l>n-.05),l-n,-1)
        v,t=cut(v,t,f)
    v,t=big(v,t); return even(v,t)
def bottom(B,h=.0125):
    c=B.c; k=B.k; kind=c.get('bottom','trousers'); wz=B.J['hips'][2]+.075*k; ez=c.get('lease',.012); end={'trousers':c.get('cuff',.045)*k,'shorts':B.J['shinL'][2]+c.get('bz',.04)*k,'skirt':c.get('bz',.50)*k}[kind]
    if B.sit: L=np.array([B.J['footL'],B.J['hips'],B.J['shinL'],B.J['shinR']]); lo=L.min(0)-[.16,.16,.12]; hi=np.maximum(L.max(0)+[.16,.18,.16],[0,0,wz+.02]); hi[0]=max(hi[0],.24); lo[0]=-hi[0]
    else: lo=np.array([-.34*k,B.J['hips'][1]-.34*k,end-.02]); hi=np.array([.34*k,B.J['hips'][1]+.30*k,wz+.02])
    a,g,q=grid(lo,hi,h); z=a[2]; tp=c.get('ltaper',.05); F=None
    hip=part(B,['hips','spine'])(q).reshape(g.shape[:3])
    if kind=='skirt':
        F=np.minimum(hip,np.minimum(part(B,ALL('thigh','shin')[::2],.1)(q),part(B,ALL('thigh','shin')[1::2],.1)(q)).reshape(hip.shape)); F=gaussian_filter(F,2.)-ez; F=fall(F,h,z,B.J['thighL'][2]+.02,c.get('flare',-.05)) if not B.sit else F
    else:
        for i,s in enumerate('LR'):
            A=part(B,['thigh'+s,'shin'+s],.3)(q).reshape(hip.shape); A=gaussian_filter(A,1.2)-ez
            if not B.sit: A=fall(A,h,z,B.J['thighL'][2]-.16*k,tp)
            F=A if F is None else np.minimum(F,A)
        F=smin(F,gaussian_filter(hip,1.2)-ez*.7,.05)
    F=gaussian_filter(F,.8)+(ez-.003)*ss(wz-.10,wz-.02,z)[None,None,:]; v,t=iso(F,a,h); v,t=cut(v,t,lambda p:p[:,2]-wz+.10*(p[:,1]-B.J['hips'][1]))
    if B.sit:
        if kind=='trousers': v,t=cut(v,t,lambda p:end+.05*k-p[:,2])
        else: v,t=cut(v,t,lambda p:np.where(p[:,2]<B.J['hips'][2]+.03,np.interp(end/k,[.40,.62],[1.05,.60])*(B.J['shinL'][1]-B.J['hips'][1])+B.J['hips'][1]-p[:,1],-1))
    else: v,t=cut(v,t,lambda p:end-p[:,2])
    v,t=big(v,t); return even(v,t)
# ---- cloth -----------------------------------------------------------------
def obj(name,v,t): me=bpy.data.meshes.new(name); me.from_pydata(v.tolist(),[],t.tolist()); o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o); return o
def drape(v,t,solids,pin,grow=.04,stiff=8.,mass=.25,frames=42,bend=.4,sew=0):
    """drop a shell cut a little too large on what is already there"""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; sc.frame_end=frames+2; o=obj('c',v,t); g=o.vertex_groups.new(name='pin'); w=pin(v)
    for i in np.nonzero(w>.01)[0]: g.add([int(i)],float(w[i]),'REPLACE')
    for j,(a,b) in enumerate(solids): s=obj(f's{j}',a,b); m=s.modifiers.new('k','COLLISION'); s.collision.thickness_outer=.0022; s.collision.thickness_inner=.02; s.collision.cloth_friction=12; s.collision.damping=.3
    m=o.modifiers.new('cloth','CLOTH'); q=m.settings; q.quality=5; q.mass=mass; q.tension_stiffness=q.compression_stiffness=stiff; q.shear_stiffness=stiff*.5; q.bending_stiffness=bend; q.tension_damping=q.compression_damping=6; q.air_damping=2.; q.vertex_group_mass='pin'; q.pin_stiffness=1.; q.shrink_min=-grow; q.shrink_max=-grow; k=m.collision_settings; k.distance_min=.0022; k.collision_quality=2; k.use_self_collision=False; m.point_cache.frame_start=1; m.point_cache.frame_end=frames+2
    for f in range(1,frames+1): sc.frame_set(f)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); x=np.zeros(len(e.vertices)*3); e.vertices.foreach_get('co',x); x=x.reshape(-1,3); r=rim(t); q=relax(x,t,1,.45); q[r]=x[r]; return q
def outside(v,B_,t,gap):
    """push what sank into the thing below back out"""
    d=B_(v); i,j=B_.k.query(v); q=B_.n[j]*np.clip(gap-d,0,.03)[:,None]; return v+np.where(np.abs(q)>0,relax(q,t,2),0)*1.05
def relax(v,t,it,k=.5):
    E=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0); d=np.bincount(E.ravel(),minlength=len(v))[:,None]
    for _ in range(it): S=np.zeros_like(v); np.add.at(S,E[:,0],v[E[:,1]]); np.add.at(S,E[:,1],v[E[:,0]]); v=(1-k)*v+k*S/np.maximum(d,1)
    return v
if __name__=='__main__':
    out,i=sys.argv[1],int(sys.argv[2]); c=CAST[i]; t0=time.time(); B=person(c); S={}; say=lambda *a:print(f'{i} {time.time()-t0:.1f}s',*a,flush=True); sk=(B.V,B.T); K=B.k; body=Near(B.V,B.T,B.N)
    v,t=bottom(B); say('bottom',len(v)); wz=v[:,2].max(); v0=v
    x=drape(v,t,[sk],lambda p:ss(wz-.05,wz-.03,p[:,2]),c.get('lgrow',.035)); x=outside(x,body,t,.0035); S['bottom']=(x,t); say('draped')
    v,t=top(B); say('top',len(v)); nz=B.J['neck']; leg=Near(x,S['bottom'][1],P.vnorm(x,S['bottom'][1]))
    y=drape(v,t,[sk,S['bottom']],lambda p:ss(.030,.012,(nz[2]+c.get('neckz',.022)*K+.42*(p[:,1]-nz[1]))-p[:,2]),c.get('grow',.045),stiff=c.get('stiff',8.),mass=c.get('mass',.25),bend=c.get('bend',.4)); y=outside(y,body,t,.0045); y=np.where((np.abs(y[:,:1])<.24)&(y[:,2:]<wz+.02),outside(y,leg,t,.004),y); r=rim(t); w_=ss(.055,.02,np.abs(y[:,2]-wz+.01))[:,None]; w_[r]=0; y=y+(relax(y,t,7)-y)*w_ if not c.get('sit') else y; S['top']=(y,t); say('draped')
    np.savez(f'{out}/a{i}.npz',V=B.V,T=B.T,N=B.N,M=B.M,W=B.W,HD=np.array([B.HD[b] for b in P.BN]),TL=np.array([B.TL[b] for b in P.BN]),J=np.array([B.J[b] for b in P.BN]),E=np.array([B.E[b] for b in P.BN]),**{f'{k}_{e}':a for k,q in S.items() for e,a in zip('vt',q)})
