import sys;sys.path.insert(0,'.')
import numpy as np,json,pickle,os
from pose import B,Wd,V0,H,order,axang
from build_util import *
OUT=os.environ.get('OUT','../../games/yunagi-downhill/assets/')
z=np.load('anim.npz');WARM=int(z['WARM']);TAIL=int(z['TAIL']);NF=192
seq=pickle.load(open('seq.pkl','rb'))['seq'][WARM:WARM+NF]
M=lambda a:np.stack([a[...,0],a[...,2],-a[...,1]],-1)
blob=[];off=0;man={}
def put(name,a):
    global off
    b=a.tobytes();b+=b'\0'*(-len(b)%4);man[name]=[off,a.size,a.dtype.name];blob.append(b);off+=len(b)
def q16(name,P):
    lo=P.reshape(-1,3).min(0);hi=P.reshape(-1,3).max(0);sc=np.maximum(hi-lo,1e-9);put(name,np.round((P-lo)/sc*65535).astype(np.uint16));man[name]+=[lo.tolist(),sc.tolist()]
def topo(Q,nv):
    Q=np.asarray(Q);return np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]])
def sdf_push(P,col,colN,tree,d):
    k=tree.query(P,k=1,workers=4)[1];v=((P-col[k])*colN[k]).sum(1);m=(v<d)&(v>-.06);P=P.copy();P[m]+=colN[k][m]*(d-v[m])[:,None];return P
from scipy.spatial import cKDTree
bodyco=z['bodyfat_co'][WARM:WARM+NF].astype(float);bq=z['body_q']
info={}
def pca(name,X,Q,K,rest,extra):
    nf,nv,_=X.shape;mu=X.mean(0);D=(X-mu).reshape(nf,-1);U,S,Vt=np.linalg.svd(D@D.T);C=U[:,:K]*np.sqrt(S[:K]);  # coefs
    Bk=np.linalg.lstsq(C,D,rcond=None)[0];err=np.abs(C@Bk-D);print(name,nv,'K',K,'err mm max/rms',err.max()*1e3,np.sqrt((err**2).mean())*1e3)
    N=np.stack([normals(x,Q) for x in X]);A=np.c_[np.ones(nf),C];NB=np.linalg.lstsq(A,N.reshape(nf,-1),rcond=None)[0]
    s=np.abs(C).max(0);C=C/s;Bk=Bk*s[:,None];NB[1:]*=s[:,None]
    q16(name+'_mu',M(mu).astype(np.float32))
    bs=np.abs(Bk).max(1);put(name+'_B',np.round(M(Bk.reshape(K,nv,3))/bs[:,None,None]*32767).astype(np.int16))
    ns=np.abs(NB).max(1)+1e-9;put(name+'_NB',np.round(M(NB.reshape(K+1,nv,3))/ns[:,None,None]*127).astype(np.int8))
    put(name+'_C',C.astype(np.float32));put(name+'_I',topo(Q,nv).astype(np.uint32).ravel());q16(name+'_rest',M(rest))
    info[name]=dict(nv=nv,K=K,bs=bs.tolist(),ns=ns.tolist(),**extra);return C
def loopfix(X):
    w=np.linspace(0,1,TAIL)[:,None,None]; Y=X[WARM:WARM+NF].copy();Y[:TAIL]=X[WARM+NF:WARM+NF+TAIL]*(1-w)+Y[:TAIL]*w;return Y
def ao(P,N,occP,occT,n=40):          # hemisphere occlusion from the whole figure, embree-free
    import mathutils
    from mathutils.bvhtree import BVHTree
# garments ------------------------------------------------------------------
fin={}
tw=[cKDTree(b) for b in bodyco];bn=[normals(b,bq) for b in bodyco]
for g,K,dst in(('jeans',26,.005),('shirt',30,.006)):
    X=loopfix(np.load(g+'_sim.npy').astype(float));Q=z[g+'_q'].tolist();rest=z[g+'_rest'];Y=[];JQ=fin['jeans'][1] if g=='shirt' else None
    X=np.concatenate([X[-1:],X,X[:1]]);X=(X[:-2]+2*X[1:-1]+X[2:])/4      # light temporal filter
    for f in range(NF):
        P,_,Q2=subdiv(X[f],np.zeros((len(X[f]),1)),Q);P=smooth_in(P,Q2,2)
        P=sdf_push(P,bodyco[f],bn[f],tw[f],dst);
        if g=='shirt':
            J=fin['jeans'][0][f];jn=normals(J,JQ);pn_=normals(P,Q2);k=cKDTree(J).query(P,k=1,workers=4)[1];v=((P-J[k])*jn[k]).sum(1);near=np.linalg.norm(P-J[k],axis=1)
            w=((pn_*jn[k]).sum(1)>.35)&(v<.006)&(v>-.03)&(near<.035);D=np.zeros_like(P);D[w]=jn[k][w]*(.006-v[w])[:,None];D=smooth_in(D,Q2,5)*1.35;P=smooth_in(P+D,Q2,1)
        Y.append(P)
    r2,_,_=subdiv(rest,np.zeros((len(rest),1)),Q)
    fin[g]=(np.stack(Y),np.array(Q2));pca(g,*fin[g],K,r2,{})
# skin and gloves -----------------------------------------------------------
W=Wd[z['body_ids']];nm=order;R=z['body_rest'];bc=z['body_co'][WARM:WARM+NF].astype(float)
hand=sum(W[:,j] for j,k in enumerate(nm) if k.startswith(('wrist','finger','metacarp')))
def armt(p):
    s='L' if p[0]>0 else 'R';a=H('upperarm01.'+s);b=H('lowerarm01.'+s);return np.dot(p-a,b-a)/np.dot(b-a,b-a)
at=np.array([armt(p) if abs(p[0])>.2 and p[2]>.75 else -9 for p in R])
keep=(at>.30)|((R[:,2]>1.36)&(np.abs(R[:,0])<.14))|((R[:,2]<.36)&(R[:,2]>.05));gl=hand>.35
def sub(mask):
    q=bq[mask[bq].all(1)];ids=np.unique(q);m=np.full(len(R),-1);m[ids]=np.arange(len(ids));return ids,m[q]
ids,q=sub(keep&(hand<.8));pca('skin',bc[:,ids],q,20,R[ids],{})
ids,q=sub(gl);G_=bc[:,ids];G_=np.stack([x+normals(x,q)*.0028 for x in G_]);pca('glove',G_,q,20,R[ids],{})
# rigid pieces ---------------------------------------------------------------
pt=np.load('parts.npz');from mathutils_free import quat
for n,k in(('helmet','head'),('shoeL','foot.L'),('shoeR','foot.R'),('puckL','wrist.L'),('puckR','wrist.R'),('board',None),('wheel',None)):
    o=H(k) if k else 0;P=pt[n+'_P']-o;q16(n+'_P',M(P));put(n+'_N',np.round(M(pt[n+'_N'])*127).astype(np.int8));put(n+'_Cc',np.round(np.clip(pt[n+'_C'],0,1)*255).astype(np.uint8));put(n+'_I',pt[n+'_I'].astype(np.uint32))
    if k:
        T=np.array([np.r_[M(p[k]),quat(R_[k])] for R_,p in seq],np.float32);
        for i in range(1,NF):
            if T[i,3:]@T[i-1,3:]<0:T[i,3:]*=-1
        put(n+'_T',T)
man['info']=info;open(OUT+'rider.bin','wb').write(b''.join(blob));json.dump(man,open(OUT+'rider.json','w'),separators=(',',':'));print('bytes',off)
