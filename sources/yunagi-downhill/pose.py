import numpy as np
from mh import load
V0,UV,F,FT,G,B,W=load()
n=lambda v:np.asarray(v,float)/np.linalg.norm(v)
def frame(fwd,up):           # columns: right, forward, up  (up is primary)
    u=n(up);f=np.asarray(fwd,float);f=n(f-u*np.dot(f,u));return np.stack([np.cross(f,u),f,u],1)
REST=np.stack([[-1,0,0],[0,-1,0],[0,0,1]],1).astype(float)
def R_from(fwd,up):return frame(fwd,up)@REST.T
def axang(a,t):
    a=n(a);K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def logm(R):
    c=np.clip((np.trace(R)-1)/2,-1,1);t=np.arccos(c)
    if t<1e-6:return np.zeros(3)
    if t>np.pi-1e-3:
        w,v=np.linalg.eigh((R+R.T)/2);return v[:,-1]*t
    return np.array([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]])/(2*np.sin(t))*t
def slerp(A,Bm,t):
    w=logm(A.T@Bm);a=np.linalg.norm(w);return A if a<1e-8 else A@axang(w,a*t)
def two(root,target,l1,l2,pole,soft=0):
    d=target-root;L=np.linalg.norm(d);L2=min(L,(l1+l2)*.995);d=d/L
    if soft:                      # ease into full stretch so the elbow never locks
        a_=(l1+l2)*(1-soft);m_=(l1+l2)*.985
        if L>a_:L2=a_+(m_-a_)*(1-np.exp(-(L-a_)/(m_-a_)))
    a=(l1*l1-l2*l2+L2*L2)/(2*L2);h=np.sqrt(max(l1*l1-a*a,0))
    p=np.asarray(pole,float)-root;p=n(p-d*np.dot(p,d));return root+d*a+p*h,root+d*L2
def limbR(a0,b0,h0,a1,b1,h1):   # rest dir+hinge -> posed dir+hinge
    X=lambda a,b,h:(lambda d,hh:np.stack([d,hh,np.cross(d,hh)],1))(n(b-a),n(h-n(b-a)*np.dot(h,n(b-a))))
    return X(a1,b1,h1)@X(a0,b0,h0).T
H=lambda k:B[k]['head'];T=lambda k:B[k]['tail']
order=[];
def vis(k):
    if k in order:return
    if B[k]['parent']:vis(B[k]['parent'])
    order.append(k)
for k in B:vis(k)
def solve(P):
    R={};pos={}
    Rp=R_from(*P['pelvis_rot']);Rc=R_from(*P['chest_rot']);Rh=R_from(*P['head_rot'])
    R['root']=Rp
    for i,k in enumerate(('spine05','spine04','spine03','spine02','spine01')):R[k]=slerp(Rp,Rc,(i+1)/5)
    for i,k in enumerate(('neck01','neck02','neck03')):R[k]=slerp(Rc,Rh,(i+1)/4)
    R['head']=Rh
    hip0=(H('upperleg01.L')+H('upperleg01.R'))/2
    pos['root']=np.asarray(P['pelvis'],float)+Rp@(H('root')-hip0)
    def place(k):
        p=B[k]['parent']
        if k not in pos:pos[k]=pos[p]+R[p]@(H(k)-H(p))
    def seg(k):
        if k not in R:R[k]=R[B[k]['parent']]
        place(k)
    for k in order:
        if any(s in k for s in('arm','wrist','finger','metacarp','clavicle','shoulder','leg','foot','toe')):continue
        seg(k)
    for s in 'LR':
        sg=1 if s=='L' else -1
        a=P['hand'+s];w=np.asarray(a['pos'],float)
        c='clavicle.'+s;R[c]=Rc;place(c)
        sh=pos[c]+Rc@(H('upperarm01.'+s)-H(c))
        # shoulder girdle follows the reach
        d0=n(sh-pos[c]);d1=n(d0+a.get('shrug',.35)*n(w-sh));ax=np.cross(d0,d1);an=np.linalg.norm(ax)
        if an>1e-6:R[c]=axang(ax,np.arcsin(min(an,1)))@Rc
        k='shoulder01.'+s;R[k]=R[c];place(k)
        sh=pos[k]+R[k]@(H('upperarm01.'+s)-H(k))
        l1=np.linalg.norm(H('lowerarm01.'+s)-H('upperarm01.'+s));l2=np.linalg.norm(H('wrist.'+s)-H('lowerarm01.'+s))
        el,wr=two(sh,w,l1,l2,a['pole'],a.get('soft',0))
        h0=np.cross(H('lowerarm01.'+s)-H('upperarm01.'+s),H('wrist.'+s)-H('lowerarm01.'+s));h1=np.cross(el-sh,wr-el)
        if np.linalg.norm(h1)<1e-5:h1=R[k]@h0
        Ru=limbR(H('upperarm01.'+s),H('lowerarm01.'+s),h0,sh,el,h1);Rl=limbR(H('lowerarm01.'+s),H('wrist.'+s),h0,el,wr,h1)
        # hand frame: fingers dir + palm normal
        fr=H('finger3-1.'+s)-H('wrist.'+s);ac=H('finger2-1.'+s)-H('finger5-1.'+s);pn=np.cross(fr,ac)*(-sg)
        fd=np.asarray(a['fingers'],float);Rw=limbR(np.zeros(3),fr,pn,np.zeros(3),fd,np.asarray(a['palm'],float))
        # twist split along the upper arm / forearm
        sw=R[k]@np.eye(3);u0=R[k]@n(H('lowerarm01.'+s)-H('upperarm01.'+s));u1=n(el-sh);x=np.cross(u0,u1);xn=np.linalg.norm(x)
        base=axang(x,np.arctan2(xn,np.dot(u0,u1)))@R[k] if xn>1e-6 else R[k]
        R['upperarm01.'+s]=slerp(base,Ru,.5);R['upperarm02.'+s]=Ru;R['lowerarm01.'+s]=Rl
        f0=Rl@n(H('wrist.'+s)-H('lowerarm01.'+s));w_=Rw@Rl.T;tw=logm(w_)@f0
        R['lowerarm02.'+s]=axang(f0,tw*.6)@Rl;R['wrist.'+s]=Rw
        for q in('upperarm01','upperarm02','lowerarm01','lowerarm02','wrist'):place(q+'.'+s)
        curl=a.get('curl',.3)
        for k in order:
            if not k.endswith('.'+s) or not('finger' in k or 'metacarp' in k):continue
            par=B[k]['parent']
            if 'metacarp' in k or k.startswith('finger1'):R[k]=R[par]
            else:
                axw=n(np.cross(Rw@pn,fd));R[k]=axang(axw,-curl*(1.0 if k[8]=='1' else 1.1))@R[par]
            place(k)
        g=P['foot'+s];an=np.asarray(g['pos'],float)
        for k in('pelvis.'+s,):R[k]=Rp;place(k)
        hp=pos['pelvis.'+s]+Rp@(H('upperleg01.'+s)-H('pelvis.'+s))
        l1=np.linalg.norm(H('lowerleg01.'+s)-H('upperleg01.'+s));l2=np.linalg.norm(H('foot.'+s)-H('lowerleg01.'+s))
        kn,ak=two(hp,an,l1,l2,g['pole'])
        h0=np.array([-1.,0,0]);h1=np.cross(kn-hp,ak-kn);h1=n(h1) if np.linalg.norm(h1)>1e-5 else Rp@h0
        # knee hinge in rest: thigh x shin -> body-right axis
        Ru=limbR(H('upperleg01.'+s),H('lowerleg01.'+s),-h0,hp,kn,-h1*np.sign(1)) 
        Rl=limbR(H('lowerleg01.'+s),H('foot.'+s),-h0,kn,ak,-h1)
        t0=Rp@n(H('lowerleg01.'+s)-H('upperleg01.'+s));t1=n(kn-hp);x=np.cross(t0,t1);xn=np.linalg.norm(x)
        base=axang(x,np.arctan2(xn,np.dot(t0,t1)))@Rp if xn>1e-6 else Rp
        R['upperleg01.'+s]=slerp(base,Ru,.4);R['upperleg02.'+s]=Ru;R['lowerleg01.'+s]=Rl
        Rf=R_from(g['dir'],g['up']);R['foot.'+s]=Rf;R['lowerleg02.'+s]=slerp(Rl,axang(n(ak-kn),(logm(Rf@Rl.T)@n(ak-kn))*.5)@Rl,1.)
        for q in('upperleg01','upperleg02','lowerleg01','lowerleg02','foot'):place(q+'.'+s)
        for k in order:
            if k.startswith('toe') and k.endswith('.'+s):
                R[k]=axang(np.cross(n(g['dir']),n(g['up'])),g.get('toe',0))@Rf;place(k)
        P['_err'+s]=(np.linalg.norm(wr-w),np.linalg.norm(ak-an))
    for k in order:
        if k not in R:R[k]=R[B[k]['parent']]
        place(k)
    return R,pos
idx=[np.array([i for i,_ in W[k]],int) if k in W and W[k] else np.zeros(0,int) for k in order]
wts=[np.array([w for _,w in W[k]]) if k in W and W[k] else np.zeros(0) for k in order]
tot=np.zeros(len(V0))
for i,w in zip(idx,wts):np.add.at(tot,i,w)
tot[tot==0]=1
Wd=np.zeros((len(V0),len(order)),np.float32)
for j,(i,w) in enumerate(zip(idx,wts)):Wd[i,j]=w
Wd/=tot[:,None]
def skin(P,V=None,Wm=None):
    R,p=solve(P);V=V0 if V is None else V;Wm=Wd if Wm is None else Wm
    out=np.zeros_like(V)
    for j,k in enumerate(order):
        w=Wm[:,j];m=w>0
        if m.any():out[m]+=w[m,None]*((V[m]-H(k))@R[k].T+p[k])
    return out,R,p
