# Passers-by: MakeHuman (CC0) bodies in simple clothes, a reduced skeleton and baked walk / stand / phone / sit / chat clips.
import numpy as np,json,os
import mh
from mh import D
import fast_simplification as fs
OUT=os.environ.get('OUT','../../games/yunagi-downhill/assets/')
n=lambda v:np.asarray(v,float)/np.linalg.norm(v)
V00,UV,F,FT,G,B0,W=mh.load.__wrapped__() if hasattr(mh.load,'__wrapped__') else mh.load()
def base():
    V=[]
    for l in open(D+'3dobjs/base.obj'):
        if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
    return np.array(V)
RAW=base();SK=json.load(open(D+'rigs/default.mhskel'))
def tgt(V,name,w):
    for l in open(D+'targets/'+name+'.target'):
        if l[0]=='#' or not l.strip():continue
        i,x,y,z=l.split();V[int(i)]+=w*np.array([float(x),float(y),float(z)])
def body(sex,race,wt,old=0.,h=1.):
    V=RAW.copy()
    for r,w in race.items():tgt(V,f'macrodetails/{r}-{sex}-young',w*(1-old));old and tgt(V,f'macrodetails/{r}-{sex}-old',w*old)
    for k,w in wt.items():tgt(V,f'macrodetails/universal-{sex}-young-{k}',w)
    tgt(V,f'macrodetails/proportions/{sex}-young-averagemuscle-averageweight-idealproportions',.8)
    J={k:V[v].mean(0) for k,v in SK['joints'].items()};c=lambda a:np.stack([a[...,0],-a[...,2],a[...,1]],-1)*.1
    V=c(V);J={k:c(v) for k,v in J.items()}
    ft=np.unique([i for f,g in zip(F,G) if g=='body' for i in f]);z0=V[ft,2].min();H=V[ft,2].max()-z0;s=h/H
    V=(V-[0,0,z0])*s;J={k:(v-[0,0,z0])*s for k,v in J.items()};return V,J
# --- reduced skeleton
BN=['hips','spine','chest','neck','head']+[p+s for s in'LR' for p in('uarm','farm','hand','thigh','shin','foot')]
BI={b:i for i,b in enumerate(BN)}
PAR={'hips':None,'spine':'hips','chest':'spine','neck':'chest','head':'neck'}
SRC={'hips':'root','spine':'spine04','chest':'spine02','neck':'neck01','head':'head'}
for s in'LR':
    PAR.update({'uarm'+s:'chest','farm'+s:'uarm'+s,'hand'+s:'farm'+s,'thigh'+s:'hips','shin'+s:'thigh'+s,'foot'+s:'shin'+s})
    SRC.update({'uarm'+s:'upperarm01.'+s,'farm'+s:'lowerarm01.'+s,'hand'+s:'wrist.'+s,'thigh'+s:'upperleg01.'+s,'shin'+s:'lowerleg01.'+s,'foot'+s:'foot.'+s})
INV={v:k for k,v in SRC.items()};bones=SK['bones']
def owner(b):
    while b:
        if b in INV:return BI[INV[b]]
        b=bones[b]['parent']
    return 0
WM=np.zeros((len(RAW),len(BN)))
for b,l in W.items():
    o=owner(b)
    for i,w in l:WM[i,o]+=w
WM/=np.maximum(WM.sum(1,keepdims=True),1e-9)
grp={}
for f,g in zip(F,G):grp.setdefault(g,[]).append(f)
def tris(q):q=np.array(q);return np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]])
def vnorm(V,T):
    N=np.zeros_like(V);c=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])
    for k in range(3):np.add.at(N,T[:,k],c)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def compact(V,T,Wt):
    u,inv=np.unique(T,return_inverse=True);return V[u],inv.reshape(-1,3),Wt[u]
def spread(V,T,Wt,it):           # skirts and coats: let the legs share the cloth between them
    E=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0);X=Wt.copy();d=np.bincount(E.ravel(),minlength=len(V))[:,None]
    for _ in range(it):
        S=np.zeros_like(X);np.add.at(S,E[:,0],X[E[:,1]]);np.add.at(S,E[:,1],X[E[:,0]]);X=.4*X+.6*S/np.maximum(d,1)
    return X
smooth=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def make(spec):
    V,J=body(**spec['body']);H=V[grp['body'],2].max();k=H/1.7;parts=[]
    def add(T,code,off=None,target=None,Wt=None,VV=None):
        VV=V if VV is None else VV;v,t,w=compact(VV,T,WM if Wt is None else Wt);nn=vnorm(v,t)
        if off is not None:v=v+nn*off(v,nn)[:,None]
        parts.append([v,t,w,code,target])
    B=np.array(grp['body']);T=np.array(grp['helper-tights']);cB=V[B].mean(1);cT=V[T].mean(1)
    head=J[SK['bones']['neck01']['head']];chin=J[SK['bones']['head']['head']]
    hd=WM[B].mean(1)[:,[BI['head'],BI['neck']]].sum(1)>.35
    bv=np.unique(B[hd]);hv=V[bv];hz1=hv[:,2].max();yc=J[SK['bones']['head']['tail']][1];
    hh=lambda v:(v[:,2]-(hz1-.225*k))/(.225*k);ff=lambda v:-(v[:,1]-yc)/(.10*k)
    line=lambda v:np.interp(ff(v),[-1,-.4,.15,.5,.95],[.02,.22,.50,.72,.80])+spec.get('bald',0)
    hair=hd&(hh(cB)>line(cB))&(np.abs(cB[:,0])<.085*k)
    add(tris(B[hd]),0,target=1500)
    sty=spec.get('hair','short')
    vol={'short':.010,'crop':.004,'long':.016,'bun':.010}[sty]
    add(tris(B[hair]),1,lambda v,nn:vol*smooth(0,.12,hh(v)-line(v)+.02)+.0015,500)
    if sty=='long':
        q=np.array(grp['helper-hair']);c=V[q].mean(1);q=q[(c[:,2]>spec.get('hairz',1.36)*k)&(ff(c)<.55)];add(tris(q),1,lambda v,nn:np.full(len(v),.004))
    if sty=='bun':
        a=np.linspace(0,2*np.pi,11);u=np.linspace(0,np.pi,7);P=[];TT=[];ctr=np.array([0,yc+.095*k,hz1-.055*k])
        for i in u:
            for j in a[:-1]:P.append(ctr+.038*k*np.array([np.sin(i)*np.cos(j),np.sin(i)*np.sin(j)*.8,np.cos(i)]))
        for i in range(6):
            for j in range(10):x=i*10+j;y=i*10+(j+1)%10;TT+=[[x,x+10,y],[y,x+10,y+10]]
        w=np.zeros((len(P),len(BN)));w[:,BI['head']]=1;parts.append([np.array(P),np.array(TT),w,1,None])
    if spec.get('hat'):
        P=[];TT=[];ctr=np.array([0,yc-.004,hz1-.098*k]);pr=[(.1,.105),(.094,.08),(.088,.095),(.066,.107),(.0,.112)] if spec['hat']=='cap' else [(.150,.055),(.152,.062),(.100,.068),(.094,.12),(.082,.150),(.03,.146),(0,.140)]
        m=20
        for r,z in pr:
            for j in range(m):
                A=2*np.pi*j/m;q=np.array([r*np.sin(A)*.90,-r*np.cos(A)*1.12,z])*k
                if spec['hat']=='cap' and z==.105 :q=np.array([.094*np.sin(A)*.9,-(.094+.07*max(np.cos(A),0)**1.5)*np.cos(A)*1.12,.062])*k
                P.append(ctr+q)
        for i in range(len(pr)-1):
            for j in range(m):x=i*m+j;y=i*m+(j+1)%m;TT+=[[x,y,x+m],[y,y+m,x+m]]
        w=np.zeros((len(P),len(BN)));w[:,BI['head']]=1;parts.append([np.array(P),np.array(TT),w,5,None])
    hand=WM[B].mean(1)[:,[BI['handL'],BI['handR']]].sum(1)>.5;add(tris(B[hand]),0,target=560)
    zw=J[SK['bones']['root']['head']][2]+.05*k;arm=WM[T].mean(1)[:,[BI['uarmL'],BI['uarmR'],BI['farmL'],BI['farmR'],BI['handL'],BI['handR']]].sum(1)>.5;hnd=WM[T].mean(1)[:,[BI['handL'],BI['handR']]].sum(1)>.4
    foot=cT[:,2]<.085*k;az=abs(cT[:,0]);el=abs(J[SK['bones']['lowerarm01.L']['head']][0])
    sl=spec.get('sleeve','long');slv=~arm|(az<{'long':9,'short':el-.05*k}[sl]);up=(cT[:,2]>zw-.10*k)|arm;top=up&slv&~hnd&(cT[:,2]<head[2]+.045*k)
    o=spec.get('fit',.016)
    def offt(v,nn):return o+.012*smooth(zw+.16*k,zw-.02*k,v[:,2])*(np.abs(v[:,0])<.25*k)
    add(tris(T[top]),2,offt,1700)
    if sl=='short':add(tris(T[arm&~slv&~hnd]),0,target=500)
    leg=~up&~foot;bt=spec.get('bottom','trousers');kn=J[SK['bones']['lowerleg01.L']['head']][2]
    if bt=='trousers':add(tris(T[leg|(foot&(cT[:,2]>.055*k))]),3,lambda v,nn:.012+.014*smooth(kn+.1,.10,v[:,2])*spec.get('flare',1.)+.004*smooth(kn+.2,kn+.35,v[:,2]),1500)
    elif bt=='shorts':
        add(tris(T[leg&(cT[:,2]>kn+.06*k)]),3,lambda v,nn:.014+.018*smooth(kn+.4,kn+.05,v[:,2]),900);add(tris(T[leg&(cT[:,2]<kn+.12*k)]),0,target=700)
    else:
        add(tris(T[leg]),spec.get('legs',0),lambda v,nn:np.full(len(v),.002),900)
    if bt=='skirt' or spec.get('coat'):
        S=np.array(grp['helper-skirt']);c=V[S].mean(1);lo=spec.get('hemz',.52)*k;S=S[c[:,2]>lo];Ws=spread(V,tris(S),WM,60)
        add(tris(S),2 if spec.get('coat') else 3,lambda v,nn:np.full(len(v),.020 if spec.get('coat') else .006),Wt=Ws)
    # shoes
    def sh(v,nn):return .007+0*v[:,2]
    add(tris(T[foot]),4,sh,700);v=parts[-1][0];v[:,2]=np.maximum(v[:,2]-.004,.0);v[:,2]=np.where(v[:,2]<.018,0,v[:,2])
    if spec.get('bag'):
        c=np.array([-.21*k,.02,zw+.03*k]);P=np.array([[x,y,z] for x in(-.035,.035) for y in(-.14,.14) for z in(-.12,.12)])*k;P[:,1]*=np.where(P[:,2]>0,.85,1);TT=np.array([[0,1,3],[0,3,2],[4,6,7],[4,7,5],[0,4,5],[0,5,1],[2,3,7],[2,7,6],[1,5,7],[1,7,3],[0,2,6],[0,6,4]]);P=P[TT.ravel()]+c;w=np.zeros((36,len(BN)));w[:,BI['hips']]=.6;w[:,BI['spine']]=.4;parts.append([P,np.arange(36).reshape(-1,3),w,5,None])
    PO=[];NO=[];IO=[];CO=[];WO=[];b=0
    from scipy.spatial import cKDTree
    for v,t,w,code,target in parts:
        if target and len(t)>target:
            v2,t2=fs.simplify(v.astype(np.float32),t.astype(np.int32),1-target/len(t));d,i=cKDTree(v).query(v2,k=3);a=1/(d+1e-5);a/=a.sum(1,keepdims=True);w=(w[i]*a[...,None]).sum(1);v,t=v2.astype(float),t2
        PO.append(v);NO.append(vnorm(v,t));IO.append(t+b);CO.append(np.full(len(v),code));WO.append(w);b+=len(v)
    P=np.concatenate(PO);N=np.concatenate(NO);I=np.concatenate(IO);C=np.concatenate(CO);Wt=np.concatenate(WO)
    ix=np.argsort(-Wt,1)[:,:3];ww=np.take_along_axis(Wt,ix,1);ww/=ww.sum(1,keepdims=True)
    HD={b:J[SK['bones'][SRC[b]]['head']] for b in BN};TL={b:J[SK['bones'][{'uarm':'upperarm02.','farm':'lowerarm02.','hand':'wrist.','thigh':'upperleg02.','shin':'lowerleg02.','foot':'foot.'}[b[:-1]]+b[-1]]['tail']] for b in BN if b[-1] in'LR'}
    fc=np.array([hz1-.225*k,yc,k,0]);return P,N,I,C,ix,ww,HD,TL,fc
Rx=lambda a:np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]])
Ry=lambda a:np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])
Rz=lambda a:np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
def align(a,b):
    a=n(a);b=n(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c)
rad=np.radians;NF=24;CL=['walk','stand','phone','sit','chat']
def pose(cl,p,HD,TL):
    w=2*np.pi*p;R={};s1=lambda k,a=0:np.sin(k*w+a);dz=0;walk=cl=='walk';lean=0
    R['hips']=Rz(rad(5)*np.cos(w) if walk else rad(3)*s1(1))@Ry(rad(2.5)*np.sin(w) if walk else rad(3+1.5*s1(1)))
    R['spine']=Rx(rad(2 if walk else 1.))@Rz(0);R['chest']=Rz(-rad(6)*np.cos(w) if walk else rad(2)*s1(1,1))@Rx(rad(3+.6*s1(2) if walk else 2+.8*s1(1)))
    hd={'walk':(4,2*s1(1)),'stand':(3,14*s1(1,.6)),'phone':(26,3*s1(1)),'sit':(6,16*s1(1)),'chat':(4+3*s1(2),10*s1(1,2))}[cl]
    R['neck']=Rz(rad(hd[1]*.4))@Rx(rad(hd[0]*.45));R['head']=Rz(rad(hd[1]))@Rx(rad(hd[0]))
    if cl=='sit':R['chest']=R['chest']@Rx(rad(-4))
    for s in'LR':
        sg=1 if s=='L' else -1;q=(p+(0 if s=='L' else .5))%1
        if walk:
            hip=4+25*np.cos(2*np.pi*q);knee=6+13*np.exp(-((q-.13)/.07)**2)+56*np.exp(-((q-.73)/.11)**2);ft=np.interp(q,[0,.09,.38,.5,.6,.75,.9,1],[16,0,0,-16,-40,-12,12,16])
        elif cl=='sit':hip,knee,ft=84,88+(8 if s=='L' else -6),0
        else:hip,knee,ft=(3,5,0) if s=='L' else (5,9,0)
        R['thigh'+s]=R['hips']@Rx(-rad(hip))@Ry(-sg*rad(2 if walk else 5)) if cl!='sit' else Rx(-rad(hip))@Ry(0)@Rz(sg*rad(5))
        R['shin'+s]=(R['hips'] if cl!='sit' else np.eye(3))@Rx(rad(knee-hip));R['foot'+s]=Rx(-rad(ft))@Rz(sg*rad(7))
        sw=-22*np.cos(2*np.pi*q) if walk else 2*s1(1);ab=9;eb=16-12*np.cos(2*np.pi*q) if walk else 14
        ua=np.array([sg*np.sin(rad(ab)),-np.sin(rad(sw)),-np.cos(rad(sw))]);fa=np.array([sg*.02,-np.sin(rad(sw+eb)),-np.cos(rad(sw+eb))])
        if cl=='phone' and s=='R' or cl=='sit':
            ua=np.array([sg*.22,-.30,-.93]);fa=np.array([-sg*.42,-.80,.42 if cl=='phone' else -.02])
        if cl=='chat':
            g=.5+.5*s1(1,0 if s=='L' else 2.4);ua=np.array([sg*.26,-.12-.18*g,-.94]);fa=np.array([-sg*.1+sg*.2*g,-.75,-.45+.75*g])
        ur=TL['uarm'+s]-HD['uarm'+s];fr=TL['farm'+s]-HD['farm'+s];Cc=R['chest'];R['uarm'+s]=align(ur,Cc@ua);R['farm'+s]=align(R['uarm'+s]@fr,Cc@fa)@R['uarm'+s];R['hand'+s]=R['farm'+s]
    pos={'hips':HD['hips'].copy()}
    for b in BN[1:]:pos[b]=pos[PAR[b]]+R[PAR[b]]@(HD[b]-HD[PAR[b]])
    return R,pos
def bake(P,ix,ww,C,HD,TL):
    out=np.zeros((len(CL),NF,len(BN),3,4));C3=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
    for a,cl in enumerate(CL):
        for f in range(NF):
            R,pos=pose(cl,f/NF,HD,TL);M=np.zeros((len(BN),3,4))
            for i,b in enumerate(BN):M[i,:,:3]=R[b];M[i,:,3]=pos[b]-R[b]@HD[b]
            sh=C==4;q=np.einsum('nk,nkij,nj->ni',ww[sh],M[ix[sh]],np.c_[P[sh],np.ones(sh.sum())]);M[:,2,3]-=q[:,2].min()
            for i in range(len(BN)):out[a,f,i,:,:3]=C3@M[i,:,:3]@C3.T;out[a,f,i,:,3]=C3@M[i,:,3]
    return out
AV='averagemuscle-averageweight';MN='averagemuscle-minweight';MX='averagemuscle-maxweight'
CAST=[
 dict(body=dict(sex='male',race={'caucasian':1.},wt={AV:.8,MN:.2},h=1.80),hair='short',fit=.018),
 dict(body=dict(sex='female',race={'caucasian':.6,'asian':.4},wt={AV:.7,MN:.3},h=1.67),hair='long',bottom='skirt',hemz=.60,fit=.008,sleeve='short',bag=1),
 dict(body=dict(sex='male',race={'african':1.},wt={AV:1.},h=1.83),hair='crop',sleeve='short',bottom='shorts',fit=.016),
 dict(body=dict(sex='female',race={'african':.5,'caucasian':.5},wt={AV:1.},h=1.70),hair='bun',fit=.010,flare=1.4,bag=1),
 dict(body=dict(sex='male',race={'caucasian':1.},wt={AV:.5,MX:.5},old=.8,h=1.74),hair='crop',hat='brim',coat=1,hemz=.62,fit=.020),
 dict(body=dict(sex='female',race={'caucasian':1.},wt={AV:.8,MN:.2},h=1.72),hair='long',hairz=1.42,coat=1,hemz=.48,fit=.014,flare=.5),
]
if __name__=='__main__':
    blob=bytearray();m={}
    def put(k,a,t,*x):
        a=np.ascontiguousarray(a).astype(t)
        while len(blob)%4:blob.append(0)
        m[k]=[len(blob),a.size,t,*x];blob.extend(a.tobytes())
    Y=lambda v:np.stack([v[:,0],v[:,2],-v[:,1]],1);faces=[]
    for i,s in enumerate(CAST):
        P,N,I,C,ix,ww,HD,TL,fc=make(s);A=bake(P,ix,ww,C,HD,TL);faces.append([fc[0],-fc[1],fc[2]])
        p=Y(P);lo=p.min(0);sc=p.max(0)-lo;put(f'p{i}_P',(p-lo)/sc*65535,'uint16',lo.tolist(),sc.tolist());put(f'p{i}_N',Y(N)*127,'int8');put(f'p{i}_I',I,'uint16');put(f'p{i}_C',C,'uint8');put(f'p{i}_J',ix,'uint8');put(f'p{i}_W',np.round(ww*255),'uint8');put(f'p{i}_A',A,'float32')
        print(i,len(P),len(I),'walk step',np.ptp((A[0,:,BI['footL']]@np.append(Y(HD['footL'][None])[0],1))[:,2]).round(2))
    m['info']=dict(n=len(CAST),bones=len(BN),frames=NF,clips=CL,face=faces);open(OUT+'people.bin','wb').write(blob);json.dump(m,open(OUT+'people.json','w'));print(len(blob))
