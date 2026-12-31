"""Where light has to be known besides the atlas: corners of every small part, plants, and a lattice along the street for things that move."""
import sys, numpy as np, course as C
out=sys.argv[1]; Z=np.load(out+'/town.npz'); keep=np.load(out+'/keep.npy'); m=keep&(Z['g_Ch']<0); P,N=Z['g_P'][m],Z['g_N'][m]; c=P.mean(1,keepdims=True); q=(P+(c-P)*np.minimum(.18,.03/np.maximum(np.linalg.norm(c-P,axis=2,keepdims=True),1e-6))+N*.012).reshape(-1,3); n=N.reshape(-1,3); key=np.concatenate([np.round(q/.03),np.round(n*3)],1).astype(np.int32); key-=key.min(0); r=(key.max(0)+1).astype(np.int64); h=np.zeros(len(key),np.int64)
for i in range(6): h=h*r[i]+key[:,i]
u,first,inv=np.unique(h,return_index=True,return_inverse=True); inv=inv.ravel(); cnt=np.bincount(inv); p=np.stack([np.bincount(inv,q[:,i]) for i in range(3)],1)/cnt[:,None]; nn=np.stack([np.bincount(inv,n[:,i]) for i in range(3)],1); nn/=np.linalg.norm(nn,axis=1,keepdims=True)
G=Z['g_K'] if False else None; W=(Z['w_Ch']<0); wp,wn=Z['w_P'].mean(1)+Z['w_N'][:,0]*.05,Z['w_N'][:,0]; lp=Z['l_P'].mean(1)+np.array([0,.04,0]); ln=Z['l_N'][:,0]*.5+np.array([0,.6,0]); ln/=np.linalg.norm(ln,axis=1,keepdims=True)
D6=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float); gs=np.arange(-60,781,4.); gu=np.array([-7.6,-3.8,0,3.8,7.6]); gh=np.array([.35,1.4,3.6]); gp=[];gn=[]
for s in gs:
    h_=C.heading(s); X=np.array([np.cos(h_),0,np.sin(h_)]); F=np.array([np.sin(h_),0,-np.cos(h_)]); B=np.stack([X,np.array([0,1.,0]),F])
    for a in gh:
        for b in gu: gp+= [C.on_road(s,b,a)]*6; gn+=list(D6@B)
ss=np.arange(-60,780,.5); su=np.arange(-8.25,8.3,.5); lo=[C.on_road(s,b,a) for a in (.15,.9,1.7) for b in su for s in ss]; hi=[C.on_road(s,b,a) for a in (3.2,5.2) for b in su for s in ss]; sn=lambda k:np.repeat(C.SUN[None],k,0)
secs=dict(trim=(p,nn),glass=(wp,wn),leaf=(lp,ln),cube=(np.array(gp),np.array(gn)),sunlo=(np.array(lo),sn(len(lo)))); off={}; a=0
for k,(x,y) in secs.items(): off[k]=(a,len(x)); a+=len(x)
np.savez(out+'/points.npz',p=np.concatenate([v[0] for v in secs.values()]),n=np.concatenate([v[1] for v in secs.values()]),inv=inv,mask=m,off=np.array([off[k] for k in secs])); np.savez(out+'/points_hi.npz',p=np.array(hi),n=sn(len(hi))); print(off,'hi',len(hi),'corners',len(inv),'charts quads',int((keep&(Z['g_Ch']>=0)).sum()))
