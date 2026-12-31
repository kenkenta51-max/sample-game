"""Drop every face that can never be seen from the road (tops of high mouldings, backs of roofs, parts smaller than a pixel)."""
import sys, numpy as np, course as C
OUT=sys.argv[1]; Z=np.load(OUT+'/town.npz'); P=Z['g_P']; La=Z['g_La']; from geo import L
ss=np.arange(-14,772,4.); cam=np.array([[C.on_road(s,u,h) for u in (-5.3,0,5.3) for h in (.5,2.4,4.6)] for s in ss]).reshape(-1,3).astype(np.float32); cs=np.repeat(ss,9)
c=P.mean(1); n=np.cross(P[:,2]-P[:,0],P[:,3]-P[:,1]); area=np.linalg.norm(n,axis=1)/2; n/=np.maximum(area[:,None]*2,1e-12); keep=np.zeros(len(P),bool); road=np.array([C.on_road(s,0) for s in ss],np.float32); D=np.linalg.norm(road[None,:,::2]-c[::1,None,::2][:0],axis=2) if False else None
e=np.sort(np.stack([np.linalg.norm(P[:,1]-P[:,0],axis=1),np.linalg.norm(P[:,2]-P[:,1],axis=1),np.linalg.norm(P[:,3]-P[:,2],axis=1),np.linalg.norm(P[:,0]-P[:,3],axis=1)],1),1); thin=e[:,1]
step=60000
for i in range(0,len(P),step):
    q=slice(i,i+step); lo,hi=c[q].min(0)-170,c[q].max(0)+170; m=((cam[:,0]>lo[0])&(cam[:,0]<hi[0])&(cam[:,2]>lo[2])&(cam[:,2]<hi[2])); K=cam[m]
    a=n[q]@K.T-np.einsum('ij,ij->i',n[q],c[q])[:,None]; d2=((c[q]**2).sum(1)[:,None]+(K**2).sum(1)[None]-2*c[q]@K.T); vis=(a>.0)&(d2<200**2); dist=np.sqrt(np.where(vis,d2,1e9).min(1)); px=1100*thin[q]/np.maximum(dist,2.5)*np.sqrt(np.clip(np.where(vis,a/np.sqrt(np.maximum(d2,1)),0).max(1),.02,1)); keep[q]=vis.any(1)&(px>.55)
keep&=La!=L['props']; det=Z['g_Det']; print('quads',len(P),'without props',int((La!=L['props']).sum()),'kept',int(keep.sum()),'near only',int((keep&(det>0)).sum())); np.save(OUT+'/keep.npy',keep)
