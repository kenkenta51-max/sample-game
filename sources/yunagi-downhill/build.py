import sys;sys.path.insert(0,'.')
from pose import *;import keys,pickle
def subdiv(V,Wm,Q):
    e={};V=list(V);Wl=list(Wm);Q2=[]
    def mid(a,b):
        k=(min(a,b),max(a,b))
        if k not in e:e[k]=len(V);V.append((V[a]+V[b])/2);Wl.append((Wl[a]+Wl[b])/2)
        return e[k]
    for q in Q:
        m=[mid(q[i],q[(i+1)%4]) for i in range(4)];c=len(V);V.append(sum(V[i] for i in q)/4);Wl.append(sum(Wl[i] for i in q)/4)
        for i in range(4):Q2.append([q[i],m[i],c,m[i-1]])
    return np.array(V),np.array(Wl),Q2
def normals(V,Q):
    Q=np.array(Q);nn=np.cross(V[Q[:,2]]-V[Q[:,0]],V[Q[:,3]]-V[Q[:,1]]);N=np.zeros_like(V)
    for i in range(4):np.add.at(N,Q[:,i],nn)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
def smooth(V,Q,it,l=.5,fixb=False):
    Q=np.array(Q);E=np.concatenate([Q[:,[i,(i+1)%4]] for i in range(4)]);E=np.unique(np.sort(E,1),axis=0)
    c=np.zeros(len(V));np.add.at(c,E[:,0],1);np.add.at(c,E[:,1],1)
    for _ in range(it):
        S=np.zeros_like(V);np.add.at(S,E[:,0],V[E[:,1]]);np.add.at(S,E[:,1],V[E[:,0]]);V=V+l*(S/c[:,None]-V)
    return V
tq=[f for f,g in zip(F,G) if g=='helper-tights'];TV=V0
cen=lambda q:TV[q].mean(0)
def armt(p):
    s='L' if p[0]>0 else 'R';a=H('upperarm01.'+s);b=H('lowerarm01.'+s);d=b-a;return np.dot(p-a,d)/np.dot(d,d)
def isarm(p):
    s='L' if p[0]>0 else 'R';a=H('upperarm01.'+s);return abs(p[0])>.17 and p[2]>.9 and armt(p)>0.02 and abs(p[0])>.2+ (a[2]-p[2])*.0
shirt=[];jeans=[]
for q in tq:
    p=cen(q)
    if isarm(p):
        if armt(p)<.66:shirt.append(q)
        continue
    neck=np.hypot(p[0],p[1]+.012)
    if p[2]>.868 and not(p[2]>1.40 and neck<.074) and p[2]<1.455:shirt.append(q)
    if .085<p[2]<.985:jeans.append(q)
def garment(Q,sub):
    ids=sorted({i for q in Q for i in q});m={a:i for i,a in enumerate(ids)};Vg=TV[ids];Wg=Wd[ids].astype(float);Q=[[m[i] for i in q] for q in Q]
    for _ in range(sub):Vg,Wg,Q=subdiv(Vg,Wg,Q)
    return Vg,Wg,Q
out={}
Vs,Ws,Qs=garment(shirt,1);Vs=smooth(Vs,Qs,1);N=normals(Vs,Qs)
if (N[:,1]*(Vs[:,1]-.0)).mean()<0:Qs=[q[::-1] for q in Qs];N=-N
z=Vs[:,2];at_=np.array([armt(p) if isarm(p) else -1 for p in Vs])
off=.010+.030*np.clip((1.32-z)/.35,0,1);off=np.where(at_>0,.010+.017*np.clip(at_/.6,0,1),off);off[z>1.38]=.006
Vs=smooth(Vs+N*off[:,None],Qs,1)
def hem(V,Q,sel,axis=2):      # even out the cut edges, loop by loop
    from collections import defaultdict
    c=defaultdict(int)
    for q in Q:
        for i in range(4):c[tuple(sorted((q[i],q[(i+1)%4])))]+=1
    E=[e for e,k in c.items() if k==1];ad=defaultdict(list)
    for a,b in E:ad[a].append(b);ad[b].append(a)
    ks=list(ad);
    for _ in range(40):
        U={k:V[k]*.5+.5*sum(V[j] for j in ad[k])/len(ad[k]) for k in ks if sel(V[k])}
        for k,v in U.items():V[k,2]=v[2]
        if _<4:
            for k,v in U.items():V[k]=v
    print('boundary',len(ks),'max degree',max(len(v) for v in ad.values()));return V
Vs=hem(Vs,Qs,lambda p:True)
z=Vs[:,2];pin=np.where((z>1.41)&(np.abs(Vs[:,0])<.12),1.,np.where(at_>0,.05,.02+.10*np.clip((z-1.25)/.15,0,1)))
out['shirt']=dict(V=Vs,W=Ws,Q=Qs,pin=pin)
Vj,Wj,Qj=garment(jeans,1);Vj=smooth(Vj,Qj,1);N=normals(Vj,Qj)
if (N[:,1]*Vj[:,1]).mean()<0:Qj=[q[::-1] for q in Qj];N=-N
z=Vj[:,2];off=.006+.008*np.clip((.95-z)/.1,0,1)+.013*np.clip((.52-z)/.25,0,1)
Vj=smooth(Vj+N*off[:,None],Qj,1);pin=np.where(z>.955,1.,.10+.25*np.clip((z-.80)/.15,0,1)+.45*np.clip((.42-z)/.12,0,1))
out['jeans']=dict(V=Vj,W=Wj,Q=Qj,pin=pin)
for k,o in out.items():print(k,len(o['V']),len(o['Q']),'pins',o['pin'].sum(),o['V'].min(0).round(2),o['V'].max(0).round(2))
# collider = the helper body without hands' detail: real body faces
bq=[f for f,g in zip(F,G) if g=='body'];ids=sorted({i for q in bq for i in q});m={a:i for i,a in enumerate(ids)};Bq=[[m[i] for i in q] for q in bq]
Vb=V0[ids];Wb=Wd[ids]
# frames: warm-up from the A pose to frame 0, then the 8 s loop (plus a tail for the cross-fade)
WARM=32;TAIL=16
RP=dict()
restR={k:np.eye(3) for k in order};restp={k:H(k) for k in order}
Ps=[solve(keys.at(i/keys.FPS)) for i in range(keys.NF)]
def blend(a):
    R,p=Ps[0];R2={k:slerp(np.eye(3),R[k],a) for k in order};p2={}
    root=H('root')*(1-a)+p['root']*a
    for k in order:
        par=B[k]['parent'];p2[k]=root if par is None else p2[par]+R2[par]@(H(k)-H(par))
    return R2,p2
seq=[Ps[0]]*WARM+Ps+Ps[:TAIL]
def sk(V,Wm,R,p):
    A=np.zeros((len(V),3,3));t=np.zeros((len(V),3))
    M=np.stack([R[k] for k in order]);o=np.stack([p[k]-R[k]@H(k) for k in order])
    A=np.einsum('vj,jab->vab',Wm,M);t=Wm@o;return np.einsum('vab,vb->va',A,V)+t
anim={k:np.stack([sk(o['V'],o['W'],*s) for s in seq]).astype(np.float32) for k,o in out.items()}
anim['body']=np.stack([sk(Vb,Wb,*s) for s in seq]).astype(np.float32)
NB=normals(Vb,Bq);
if (NB[:,1]*Vb[:,1]).mean()<0:Bq=[q[::-1] for q in Bq];NB=-NB
hip=np.clip((1.0-Vb[:,2])/.03,0,1)*(Vb[:,2]>.5)
anim['bodyfat']=np.stack([a+normals(a,Bq)*(.012*hip)[:,None] for a in anim['body']]).astype(np.float32)
np.savez('anim.npz',**{k+'_co':v for k,v in anim.items()},shirt_q=np.array(out['shirt']['Q']),jeans_q=np.array(out['jeans']['Q']),body_q=np.array(Bq),shirt_pin=out['shirt']['pin'],jeans_pin=out['jeans']['pin'],body_ids=np.array(ids),shirt_rest=Vs,jeans_rest=Vj,body_rest=Vb,WARM=WARM,TAIL=TAIL)
pickle.dump(dict(seq=seq,WARM=WARM),open('seq.pkl','wb'))
pl=anim['body'];print('min z over loop',pl[WARM:WARM+192].min((1,2)).min(),pl.shape)
