# Compress the draped rider for the browser  ->  assets/rider.bin / rider.json
import numpy as np,json,pickle,os
from pose import Wd,H,order
from build_util import normals
from mathutils_free import quat
OUT=os.environ.get('OUT','../../games/yunagi-downhill/assets/');NF=__import__('keys').NF
z=np.load('dress.npz');seq=pickle.load(open('seq2.pkl','rb'))
M=lambda a:np.stack([a[...,0],a[...,2],-a[...,1]],-1)
blob=[];off=0;man={};info={}
def put(name,a):
    global off
    b=a.tobytes();b+=b'\0'*(-len(b)%4);man[name]=[off,a.size,a.dtype.name];blob.append(b);off+=len(b)
def q16(name,P):
    lo=P.reshape(-1,3).min(0);hi=P.reshape(-1,3).max(0);sc=np.maximum(hi-lo,1e-9);put(name,np.round((P-lo)/sc*65535).astype(np.uint16));man[name]+=[lo.tolist(),sc.tolist()]
def nrm(X,Q):
    N=normals(X,Q[Q[:,3]>=0] if (Q[:,3]<0).any() else Q);return N
def pca(name,X,Q,K,rest):
    nf,nv,_=X.shape;mu=X.mean(0);D=(X-mu).reshape(nf,-1);U,S,_=np.linalg.svd(D@D.T);C=U[:,:K]*np.sqrt(S[:K])
    Bk=np.linalg.lstsq(C,D,rcond=None)[0];err=np.abs(C@Bk-D);print(name,nv,'K',K,'err mm max/rms',(err.max()*1e3).round(1),(np.sqrt((err**2).mean())*1e3).round(2))
    N=np.stack([nrm(x,Q) for x in X]);A=np.c_[np.ones(nf),C];NB=np.linalg.lstsq(A,N.reshape(nf,-1),rcond=None)[0]
    s=np.abs(C).max(0);C=C/s;Bk=Bk*s[:,None];NB[1:]*=s[:,None];q16(name+'_mu',M(mu))
    bs=np.abs(Bk).max(1);put(name+'_B',np.round(M(Bk.reshape(K,nv,3))/bs[:,None,None]*32767).astype(np.int16))
    ns=np.abs(NB).max(1)+1e-9;put(name+'_NB',np.round(M(NB.reshape(K+1,nv,3))/ns[:,None,None]*127).astype(np.int8))
    put(name+'_C',C.astype(np.float32));T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]);put(name+'_I',T.astype(np.uint16 if nv<65536 else np.uint32).ravel());q16(name+'_rest',M(rest))
    info[name]=dict(nv=nv,K=K,bs=bs.tolist(),ns=ns.tolist())
def rim(X,Q,rest,ed,th=.0024,dp=.012):          # fold the cut edge under, so hems and collar have thickness
    cnt={}
    for q in Q:
        for i in range(4):
            a,b=int(q[i]),int(q[(i+1)%4]);k=(min(a,b),max(a,b));cnt[k]=None if k in cnt else (a,b)
    be=[e for e in cnt.values() if e];bv=sorted({v for e in be for v in e});ix={v:i for i,v in enumerate(bv)};bs=set(bv);inn={v:set() for v in bv}
    for q in Q:
        q=[int(v) for v in q]
        for v in q:
            if v in bs:inn[v]|={w for w in q if w not in bs}
    for v in bv:
        if not inn[v]:inn[v]={v}
    n=X.shape[1];m=len(bv);Y=[]
    def ext(P):
        N=normals(P,Q)[bv];b=P[bv];d=np.stack([P[list(inn[v])].mean(0) for v in bv])-b;d-=N*(d*N).sum(1,keepdims=True);l=np.linalg.norm(d,axis=1,keepdims=True);d/=np.maximum(l,1e-6)
        r1=b-N*th;r2=r1+d*dp-N*.0004;return np.concatenate([P,r1,r2])
    q2=[]
    for a,b in be:q2+=[(b,a,n+ix[a],n+ix[b]),(n+ix[b],n+ix[a],n+m+ix[a],n+m+ix[b])]
    r=np.concatenate([rest,rest[bv],rest[bv]]);e=np.r_[ed,np.zeros(m),np.zeros(m)];return np.stack([ext(P) for P in X]),np.concatenate([Q,np.array(q2)]),r,e
for g,K in(('jeans',28),('shirt',58)):
    X=z[g].astype(float);X=np.concatenate([X[-1:],X,X[:1]]);X=(X[:-2]+2*X[1:-1]+X[2:])/4
    X,Q,r,e=rim(X,z[g+'_q'],z[g+'_rest'],z[g+'_ed']);pca(g,X,Q,K,r);put(g+'_e',np.round(np.clip(e/.06,0,1)*255).astype(np.uint8))
W=Wd[z['body_ids']];R=z['body_rest'];bq=z['body_q'];bc=z['body'].astype(float)
hand=sum(W[:,j] for j,k in enumerate(order) if k.startswith(('wrist','finger','metacarp')))
def armt(p):
    s='L' if p[0]>0 else 'R';a=H('upperarm01.'+s);b=H('lowerarm01.'+s);return np.dot(p-a,b-a)/np.dot(b-a,b-a)
at=np.array([armt(p) if abs(p[0])>.2 and p[2]>.75 else -9 for p in R])
keep=(at>.25)|((R[:,2]>1.33)&(np.abs(R[:,0])<.12))|((R[:,2]<.36)&(R[:,2]>.05))
def sub(mask):
    q=bq[mask[bq].all(1)];ids=np.unique(q);m=np.full(len(R),-1);m[ids]=np.arange(len(ids));return ids,m[q]
ids,q=sub(keep&(hand<.8));pca('skin',bc[:,ids],q,20,R[ids])
ids,q=sub(hand>.35);G_=bc[:,ids];G_=np.stack([x+normals(x,q)*.0028 for x in G_]);pca('glove',G_,q,20,R[ids])
pt=np.load('parts.npz')
for n,k in(('helmet','head'),('face','head'),('shoeL','foot.L'),('shoeR','foot.R'),('puckL','wrist.L'),('puckR','wrist.R'),('board',None),('wheel',None)):
    o=H(k) if k else 0;P=pt[n+'_P']-o;q16(n+'_P',M(P));put(n+'_N',np.round(M(pt[n+'_N'])*127).astype(np.int8));put(n+'_Cc',np.round(np.clip(pt[n+'_C'],0,1)*255).astype(np.uint8));put(n+'_I',pt[n+'_I'].astype(np.uint16 if len(P)<65536 else np.uint32))
    if k:
        T=np.array([np.r_[M(p[k]),quat(R_[k])] for R_,p in seq],np.float32)
        for i in range(1,NF):
            if T[i,3:]@T[i-1,3:]<0:T[i,3:]*=-1
        put(n+'_T',T)
man['info']=info;open(OUT+'rider.bin','wb').write(b''.join(blob));json.dump(man,open(OUT+'rider.json','w'),separators=(',',':'));print('bytes',off)
