# Cut the garments, skin them to the motion and drape them with cloth.c  ->  dress.npz
import numpy as np,struct,subprocess,sys,pickle,time
from pose import *;import keys
from build_util import subdiv,normals
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
t00=time.time();lap=lambda m:print(f'{time.time()-t00:5.1f}s',m,flush=True)
def armt(p):
    s='L' if p[0]>0 else 'R';a=H('upperarm01.'+s);b=H('lowerarm01.'+s);d=b-a;return np.dot(p-a,d)/np.dot(d,d)
def isarm(p):return abs(p[0])>.20 and p[2]>.9 and armt(p)>.02
tq=[f for f,g in zip(F,G) if g=='helper-tights']
# replace the body-shaped patch between the legs with a plain panel
def panel():
    global V0,Wd,tq
    rm=[q for q in tq if abs(V0[q].mean(0)[0])<.045 and .69<V0[q].mean(0)[2]<.87 and V0[q].mean(0)[1]<.06];c={}
    for q in rm:
        for i in range(4):
            a,b=q[i],q[(i+1)%4];k=(min(a,b),max(a,b));c[k]=None if k in c else (a,b)
    nx=dict(e for e in c.values() if e);l=[next(iter(nx))]
    while nx[l[-1]]!=l[0]:l.append(nx[l[-1]])
    n_=len(l);C=V0[l].mean(0);Cw=Wd[l].mean(0);V=[V0];Wm=[Wd];o=len(V0);R=[l];new=[]
    for t in(.84,.68,.52,.36,.2):V.append(C+(V0[l]-C)*t);Wm.append(Cw+(Wd[l]-Cw)*t);R.append(list(range(o,o+n_)));o+=n_
    V.append(C[None]);Wm.append(Cw[None])
    for a,b in zip(R,R[1:]):new+=[[a[i],a[(i+1)%n_],b[(i+1)%n_],b[i]] for i in range(n_)]
    new+=[[R[-1][i],R[-1][i+1],R[-1][(i+2)%n_],o] for i in range(0,n_,2)]
    k={tuple(q) for q in rm};tq=[q for q in tq if tuple(q) not in k]+new;V0=np.concatenate(V);Wd=np.concatenate(Wm).astype(np.float32)
    E,_=edges(new);A=adj(len(V0),E);f=np.arange(nbody,len(V0));d=np.asarray(A.sum(1)).ravel()[f][:,None]
    for _ in range(400):V0[f]=(A@V0)[f]/d;Wd[f]=(A@Wd)[f]/d
def edges(Q):
    Q=np.asarray(Q);E=np.sort(np.concatenate([Q[:,[i,(i+1)%4]] for i in range(4)]),1);return np.unique(E,axis=0,return_counts=True)
def adj(n,E):return coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr()
def relax(V,E,it,l=.5):
    A=adj(len(V),E);d=np.asarray(A.sum(1)).ravel()[:,None]
    for _ in range(it):V=V+l*((A@V)/d-V)
    return V
nbody=len(V0);panel()
def cut(pred,sub,field):          # select, subdivide, then trim exactly along field(p)=0
    q0=[q for q in tq if pred(V0[q].mean(0))];ids=sorted({i for q in q0 for i in q});m={a:i for i,a in enumerate(ids)};V=V0[ids];Wm=Wd[ids].astype(float);Q=[[m[i] for i in q] for q in q0]
    for _ in range(sub):V,Wm,Q=subdiv(V,Wm,Q)
    Q=np.array(Q);E,c=edges(Q);bd=np.unique(E[c==1]);V0_=V.copy();V=relax(V,E,2);V[bd]=V0_[bd];Wm=relax(Wm,E,8)
    f=np.array([field(p) for p in V]);keep=(f[Q]>0).sum(1)>=2;Q=Q[keep];E,_=edges(Q);A=adj(len(V),E)
    out=f<=0;fv=f.copy()
    # vertices left outside are pulled back onto the cut line along their inside neighbours
    for i in np.nonzero(out)[0]:
        nb=A.indices[A.indptr[i]:A.indptr[i+1]];nb=nb[f[nb]>0]
        if len(nb):t=(f[i]/(f[i]-f[nb]))[:,None];V[i]=(V[i]*(1-t)+V[nb]*t).mean(0);Wm[i]=(Wm[i]*(1-t)+Wm[nb]*t).mean(0);fv[i]=0
    E,c=edges(Q);be=E[c==1]
    for i in np.unique(be):       # and inside ones on the border are pushed out to it
        if f[i]>0:
            g=np.array([field(V[i]+d*1e-3)-field(V[i]) for d in np.eye(3)])/1e-3;st=-f[i]*g/(g@g+1e-9);l=np.linalg.norm(st)
            V[i]+=st*min(1,.012/(l+1e-9))
    used=np.unique(Q);m=np.full(len(V),-1);m[used]=np.arange(len(used));V=V[used];Wm=Wm[used];Q=m[Q];E,c=edges(Q);be=E[c==1]
    Ab=adj(len(V),be);b=np.unique(be);db=np.asarray(Ab.sum(1)).ravel()[b][:,None]
    for _ in range(6):V[b]+=.5*((Ab@V)[b]/db-V[b])
    inn=np.ones(len(V),bool);inn[b]=False
    for _ in range(4):U=relax(V,E,1);V[inn]=U[inn]
    N=normals(V,Q);
    if (N[:,1]*(V[:,1]+.01)).mean()<0:Q=Q[:,::-1];N=-N
    lab=np.zeros(len(V),int);g=coo_matrix((np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1),(E[:,0],E[:,1])),(len(V),)*2);ed=dijkstra(g,directed=False,indices=b,min_only=True,limit=.06);ed=np.minimum(ed,.06)
    from scipy.sparse.csgraph import connected_components
    k,l_=connected_components(Ab);print('  loops',sorted([int((l_[b]==i).sum()) for i in np.unique(l_[b])]),'verts',len(V));return V,Wm/Wm.sum(1,keepdims=True),Q,N,E,ed
def fshirt(p):
    if isarm(p):return (.64-armt(p))*.24
    h=p[2]-(.870-.004*np.clip(p[1]/.1,0,1)+.050*np.clip(-p[1]/.09,0,1));
    if p[2]>1.30 and abs(p[0])<.13:h=min(h,(1.449+.40*p[1])-p[2])
    return min(h,.05) if abs(h)<.05 or h<0 else .05
fj=lambda p:min(p[2]-.083,.978-p[2],.05)
S=cut(lambda p:(armt(p)<.95 if isarm(p) else (p[2]>.80 and p[2]<1.49)),2,fshirt)
J=cut(lambda p:not isarm(p) and .05<p[2]<1.02,2,fj);J=(J[0],relax(J[1],J[4],70),*J[2:])
wz=np.clip((1.16-S[0][:,2])/.12,0,1)[:,None];S=(S[0],S[1]*(1-wz)+relax(S[1],S[4],110)*wz,*S[2:])   # the hem hangs from the hips as one piece
def offs(V,N,Q,E,o):V=relax(V+N*o[:,None],E,1);return V,normals(V,Q)
V,Wm,Q,N,E,ed=S;z=V[:,2];ar=np.array([armt(p) if isarm(p) else -1 for p in V])
o=.008+.017*np.clip((1.34-z)/.38,0,1);o=np.where(ar>0,.008+.013*np.clip(ar/.6,0,1),o);o=np.where((z>1.39)&(ar<0),.0045,o);o=relax(o[:,None],E,12)[:,0]
Vs,Ns=offs(V,N,Q,E,o);S=dict(V=Vs,W=Wm,Q=Q,N=Ns,E=E,ed=ed)
nk=np.clip((z-1.30)/.12,0,1)*(ar<0)
S['reach']=relax((np.where(ar>0,.012+.050*np.clip((ar-.1)/.5,0,1),.026+.045*np.clip((1.22-z)/.34,0,1))*(1-nk)+.005*nk)[:,None],E,10)[:,0]
S['reach']*=1-.6*np.clip(-V[:,1]/.06,0,1)*np.clip((1.05-z)/.1,0,1)
S['off']=np.interp(z,[.90,1.05],[.009,.0045])
V,Wm,Q,N,E,ed=J
# tailored front and seat: the cloth spans the crotch instead of following the body
cr=np.clip(1-np.abs(V[:,0])/.085,0,1)*np.clip((V[:,2]-.70)/.06,0,1)*np.clip((.95-V[:,2])/.05,0,1);cr=np.clip(cr*2.2,0,1)[:,None]
for _ in range(40):V=V+cr*(relax(V,E,1,.7)-V)
N=normals(V,Q);z=V[:,2];o=.006+.007*np.clip((.95-z)/.1,0,1)+.012*np.clip((.52-z)/.25,0,1);Vj,Nj=offs(V,N,Q,E,o);J=dict(V=Vj,W=Wm,Q=Q,N=Nj,E=E,ed=ed)
J['reach']=relax(np.interp(z,[.10,.20,.42,.50,.62,.90,.96],[.020,.030,.026,.016,.022,.018,.003])[:,None],E,10)[:,0];kx=np.clip((.085-np.abs(V[:,0]))/.03,0,1)*np.clip((z-.68)/.03,0,1)*np.clip((.90-z)/.03,0,1);J['reach']=J['reach']*(1-kx)+.0012*kx
kx0=kx;J['off']=(1-2*kx)*np.interp(z,[.1,.3,.6,.98],[.008,.007,.005,.004])
lap(f"shirt {len(Vs)} jeans {len(Vj)}")
# the motion -----------------------------------------------------------------
WARM=20;TAIL=16;NF=keys.NF;Ps=[];worst=0
for i in range(NF):
    P=keys.at(i/24);Ps.append(solve(P));worst=max(worst,*P['_errL'],*P['_errR'])
print('  reach error max mm',round(worst*1e3,1));seq=[Ps[0]]*WARM+Ps+Ps[:TAIL]
def sk(V,Wm):
    out=[]
    for R,p in seq:
        M=np.stack([R[k] for k in order]);t=np.stack([p[k]-R[k]@H(k) for k in order]);out.append(np.einsum('vab,vb->va',np.einsum('vj,jab->vab',Wm,M),V)+Wm@t)
    return np.stack(out).astype(np.float32)
bq=[f for f,g in zip(F,G) if g=='body'];ids=sorted({i for q in bq for i in q});m={a:i for i,a in enumerate(ids)};bq=np.array([[m[i] for i in q] for q in bq]);Vb=V0[ids]
nb=normals(Vb,bq);
if (nb[:,1]*Vb[:,1]).mean()<0:bq=bq[:,::-1];nb=-nb
B_=sk(Vb,Wd[ids].astype(float));lap('skinned body')
Bn=np.stack([normals(x,bq) for x in B_]).astype(np.float32)
def mush(X,V,Q,E,it):          # delta mush: smooth out joint collapse, then put the rest-pose shape back
    n=len(V);A=adj(n,E).astype(np.float32);d=np.asarray(A.sum(1)).ravel()[:,None].astype(np.float32);nb=np.array([A.indices[A.indptr[i]] for i in range(n)])
    def sm(Y):
        for _ in range(it):Y=Y+.6*((A@Y)/d-Y)
        return Y
    def fr(Y):
        N=normals(Y,Q);t=Y[nb]-Y;t-=N*(t*N).sum(1,keepdims=True);t/=np.linalg.norm(t,axis=1,keepdims=True)+1e-9;return np.stack([t,np.cross(N,t),N],2)
    V=V.astype(np.float32);S=sm(V);D=np.einsum('nba,nb->na',fr(S),V-S);k=len(X);Y=sm(X.transpose(1,0,2).reshape(n,-1)).reshape(n,k,3).transpose(1,0,2)
    return np.stack([y+np.einsum('nab,nb->na',fr(y),D) for y in Y]).astype(np.float32)
def drape(g,D,col,colN,restC,restN,par,ks,near,slack=1.,sub=10):
    cap=None
    V,Q,E=D['V'],np.asarray(D['Q']),D['E'];X=mush(sk(V,D['W']),V,Q,E,120 if near is None else 30);n=len(V);lap(g+' mushed')
    # where the bend squeezes the cloth, keep it on the body instead of letting it bunch up and pop out
    l0=np.linalg.norm(V[E[:,0]]-V[E[:,1]],axis=1);sq=np.ones(n)
    for x in X[::6]:
        r_=np.linalg.norm(x[E[:,0]]-x[E[:,1]],axis=1)/l0;m_=np.zeros(n);k_=np.zeros(n);np.add.at(m_,E.ravel(),np.repeat(r_,2));np.add.at(k_,E.ravel(),1);nn=normals(x,Q);c_=np.zeros(n);np.add.at(c_,E.ravel(),np.repeat((nn[E[:,0]]*nn[E[:,1]]).sum(1),2));sq=np.minimum(sq,np.minimum(relax((m_/k_)[:,None],E,3)[:,0],relax((c_/k_)[:,None],E,3)[:,0]-.05))
    lo,hi=(.62,.85) if near is None else (.40,.65);kz=relax(np.clip((sq-lo)/(hi-lo),0,1)[:,None],E,8)[:,0];D=dict(D);D['reach']=D['reach']*kz+.0015*(1-kz);D['off']=np.where(kz<.5,-.03,D['off']);print('  held',int((kz<.5).sum()),'of',n)
    A=adj(n,E);nbs=[A.indices[A.indptr[i]:A.indptr[i+1]] for i in range(n)]
    C=[(a,b,ks[0],ks[1]) for a,b in E];C+=[(a,b,ks[2],ks[2]*.5) for q in Q for a,b in((q[0],q[2]),(q[1],q[3]))]
    # opposite neighbours across a vertex: resist folding at two scales, which sets the size of the wrinkles
    def across(step):
        r=[]
        for i in range(n):
            for a in nbs[i]:
                prev,cur=i,a
                for _ in range(step-1):
                    best=None
                    for c in nbs[cur]:
                        if c==prev or c==i:continue
                        u=V[cur]-V[prev];w=V[c]-V[cur];d=u@w/(np.linalg.norm(u)*np.linalg.norm(w)+1e-9)
                        if d>.80 and(best is None or d>best[0]):best=(d,c)
                    if best is None:cur=None;break
                    prev,cur=cur,best[1]
                if cur is not None and cur>i:r.append((i,cur))
        return r
    C+=[(a,b,0.,ks[3]) for a,b in across(2)]+[(a,b,0.,ks[4]) for a,b in across(4)]
    I=np.array([(a,b) for a,b,_,_ in C],np.int32);r=np.linalg.norm(V[I[:,0]]-V[I[:,1]],axis=1).astype(np.float32)*slack;k=np.array([(s,c) for _,_,s,c in C],np.float32)
    rng=np.random.default_rng(1).permutation(len(I));I,r,k=I[rng],r[rng],k[rng]
    tr=cKDTree(restC);K=16 if near is None else 420;cd=tr.query(V,k=60)[1];cn=np.full((n,K),-1,np.int32)
    if near is not None:ntr=cKDTree(restC[near])
    for i in range(n):
        c=cd[i][(restN[cd[i]]@D['N'][i])>.25][:K];c=c[:16] if len(c) else cd[i][:1]
        if near is not None and V[i,2]<1.10:        # the hem also meets the lap when the hips fold
            e=np.array([j for j in ntr.query_ball_point(V[i],.30) if restN[near[j]]@D['N'][i]>.0],int);e=near[e] if len(e) else e;c=np.r_[c,np.setdiff1d(e[np.random.default_rng(i).permutation(len(e))[:K-len(c)]],c)]
        cn[i,:len(c)]=c
    # wind seen from the board, which swings as the board turns side-on
    wd=[]
    for f in range(len(seq)):
        a=float(keys.amt(((f-WARM)%NF)/24)) if f>=WARM else float(keys.amt(0));y=np.radians(88+(12-88)*a);d=np.array([np.cos(np.pi/2-y),np.sin(np.pi/2-y),0]);wd.append(-d+[0,0,.10])
    with open(g+'.in','wb') as f:
        f.write(np.array([len(seq),n,col.shape[1],K,len(I),len(Q),0 if cap is None else cap.shape[1],sub],np.int32).tobytes()+np.array(par+[0]*(8-len(par)),np.float32).tobytes())
        for a in(X,col.astype(np.float32),colN.astype(np.float32),cn,D['off'].astype(np.float32),D['reach'].astype(np.float32),I,r,k[:,0].copy(),k[:,1].copy(),Q.astype(np.int32),(np.zeros((len(seq),1,8)) if cap is None else cap).astype(np.float32),np.array(wd,np.float32)):f.write(a.tobytes())
    lap(f'{g}: {len(I)} constraints');subprocess.run(['./cloth',g+'.in',g+'.out'],check=True);Y=np.fromfile(g+'.out',np.float32).reshape(X.shape);lap(g+' draped');return X,Y
def loop(X):
    w=np.linspace(0,1,TAIL)[:,None,None];Y=X[WARM:WARM+NF].copy();Y[:TAIL]=X[WARM+NF:]*(1-w)+Y[:TAIL]*w;return Y
cfg=dict(jp=[7.,10.,2.5,.6,.5],jk=(.9,.45,.35,.30,.22),sp=[8.,15.,1.4,.04,.9],sk=(.9,.75,.25,.14,.06))
soft=~((np.abs(Vb[:,0])<.062)&(Vb[:,2]>.70)&(Vb[:,2]<.93));kb=np.nonzero(soft)[0]
Xj,Yj=drape('jeans',J,B_[:,kb],Bn[:,kb],Vb[kb],nb[kb],cfg['jp'],cfg['jk'],None,1.02)
JN=np.stack([normals(x,J['Q']) for x in Yj]).astype(np.float32)
up=np.nonzero(Vb[:,2]>.965)[0];col=np.concatenate([B_[:,up],Yj],1);cN=np.concatenate([Bn[:,up],JN],1)
Xs,Ys=drape('shirt',S,col,cN,np.concatenate([Vb[up],J['V']]),np.concatenate([nb[up],J['N']]),cfg['sp'],cfg['sk'],len(up)+np.nonzero((J['V'][:,2]>.55)&(np.arange(len(J['V']))%3==0))[0],1.045)
np.savez('dress.npz',shirt=loop(Ys),jeans=loop(Yj),shirt_sk=loop(Xs),jeans_sk=loop(Xj),shirt_q=S['Q'],jeans_q=J['Q'],shirt_rest=S['V'],jeans_rest=J['V'],shirt_ed=S['ed'],jeans_ed=J['ed'],body=loop(B_),body_q=bq,body_rest=Vb,body_ids=np.array(ids))
pickle.dump(Ps,open('seq2.pkl','wb'));lap('saved')
from metric import folds
for g in('jeans','shirt'):
    X=loop(Ys if g=='shirt' else Yj);print(g,{f:int((folds(X[f],(S if g=='shirt' else J)['Q'])[1]<0).sum()) for f in(24,95,150,216,240,262)})
