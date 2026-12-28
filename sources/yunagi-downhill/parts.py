import sys;sys.path.insert(0,'.')
from pose import *
body=sorted({i for f,g in zip(F,G) if g=='body' for i in f})
hv=V0[[i for i in body if V0[i][2]>1.50]];print('head bb',hv.min(0).round(3),hv.max(0).round(3))
for s in'LR':
    fv=V0[[i for i in body if V0[i][2]<.05 and (V0[i][0]>0)==(s=='L')]];print('foot',s,fv.min(0).round(3),fv.max(0).round(3))
def grid(nu,nv,fn,wrapv=True):
    P=[];C=[]
    for i in range(nu):
        for j in range(nv):
            p,c=fn(i/(nu-1),j/(nv if wrapv else nv-1));P.append(p);C.append(c)
    I=[]
    for i in range(nu-1):
        for j in range(nv if wrapv else nv-1):
            a=i*nv+j;b=i*nv+(j+1)%nv;c=a+nv;d=b+nv;I+=[a,c,b,b,c,d]
    return np.array(P,float),np.array(C,float),np.array(I)
def join(L):
    P=[];C=[];I=[];o=0
    for p,c,i in L:P.append(p);C.append(c);I.append(i+o);o+=len(p)
    return np.concatenate(P),np.concatenate(C),np.concatenate(I)
def nrm(P,I,weld=True):
    I=I.reshape(-1,3);n_=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]);N=np.zeros_like(P)
    if weld:
        _,inv=np.unique(np.round(P,5),axis=0,return_inverse=True);inv=inv.reshape(-1);M=np.zeros((inv.max()+1,3))
        for i in range(3):np.add.at(M,inv[I[:,i]],n_)
        N=M[inv]
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-12)
def orient(P,C,I,c):      # make winding face away from c(point)
    I=I.reshape(-1,3);n_=np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]]);m=P[I].mean(1)
    if ((m-c)*n_).sum()<0:I=I[:,::-1]
    return P,C,I.reshape(-1).copy()
def box(c,s,R=np.eye(3),col=(1,1,1),r=.25):   # superellipsoid block
    c=np.asarray(c,float);s=np.asarray(s,float)/2;sg=lambda v,e:np.sign(v)*abs(v)**e
    f=lambda u,v:(c+R@(s*np.array([sg(np.sin(np.pi*u),r)*sg(np.cos(2*np.pi*v),r),sg(np.sin(np.pi*u),r)*sg(np.sin(2*np.pi*v),r),sg(np.cos(np.pi*u),r)])),col)
    return orient(*grid(17,32,f),c)
hc=np.array([0,(hv[:,1].min()+.022+hv[:,1].max())/2,1.605]);ry=(hv[:,1].max()-hv[:,1].min()-.02)/2;rx=(hv[:,0].max()-hv[:,0].min())/2;top=hv[:,2].max()
rad=np.array([rx-.012+.024,ry+.022,top-hc[2]+.024]);print('helmet',hc,rad)
WH=(.80,.79,.75);DK=(.025,.027,.03);AC=(.78,.17,.05)
def helm(u,v):
    az=2*np.pi*v;y=-np.cos(az);x=np.sin(az)      # v=0 front (-y)
    back=(1+np.cos(az-np.pi))/2;side=np.sin(az)**2
    pm=np.radians(83+34*back**1.2+13*side)
    if u<.86:
        t=u/.86;ph=pm*t;r=1.
    elif u<.93:ph=pm;r=1-(u-.86)/.07*.10
    else:ph=pm*(1-(u-.93)/.07*.25);r=.88
    d=np.array([np.sin(ph)*x,np.sin(ph)*y,np.cos(ph)]);p=hc+rad*d*r*(1+.03*np.sin(ph)**4)
    col=(0,0,0)
    if u<.86:
        q=(p-hc)/rad;dent=0
        for sx in(-.42,0.,.42):            # vents
            for sy in(-.45,.12,.62):
                e=((q[0]-sx)/.085)**2+((q[1]-sy)/.20)**2
                if q[2]>.25:dent=max(dent,np.clip(1.12-e,0,1)**1.0)
        p=p-rad*d*.085*(dent*dent*(3-2*dent))
        col=(0,1-np.clip((pm-ph)*rad.mean()/.05,0,1),0)          # g: closeness to the rim
    else:col=(1,1,0)
    return p,col
helmet=orient(*grid(120,200,helm),hc)
def strap(s):
    a=np.array([s*(rx-.002),hc[1],1.578]);b=np.array([s*.03,hc[1]-.062,1.492])
    f=lambda u,v:(a*(1-u)+b*u+np.array([s*.012*np.sin(np.pi*u),0,0])+np.array([s*.0018*np.sin(2*np.pi*v),.008*np.cos(2*np.pi*v),0]),DK);return orient(*grid(12,8,f),(a+b)/2)
def glasses(side):
    def fn(u,v):            # one lens: u across, v over the thickness loop
        az=side*np.radians(6+u*70);k=np.cos(az);h=np.interp(u,[0,.06,.18,.5,.8,1],[.010,.0165,.0205,.0215,.0165,.006]);q_=2*np.pi*v
        r=np.array([.0905,.158-.047]);cy=-.047;zc=1.5835+.003*u-.006*max(0,.16-u)/.16
        zz=zc+h*np.sign(np.cos(q_))*abs(np.cos(q_))**.75;o=.0016*np.sin(q_);fl=.010*(1-((zz-zc)/.022)**2)*0
        p=np.array([np.sin(az)*(r[0]+o),cy-np.cos(az)*(r[1]+o+.004*np.cos(az)**3),zz]);return p,(.012,.014,.018)
    return orient(*grid(40,24,fn),np.array([0,-.05,1.58]))
def temple(s):
    f=lambda u,v:(np.array([s*(.0885+.001*np.sin(3*u)),-.075+u*.095,1.590-.010*u*u])+np.array([s*.0016*np.sin(2*np.pi*v),0,(.0048-.0015*u)*np.cos(2*np.pi*v)]),(.03,.03,.034));return orient(*grid(12,10,f),np.array([s*.088,-.03,1.588]))
bridge=box((0,-.1625,1.588),(.030,.006,.006),col=(.03,.03,.034),r=.7)
head=helmet;face=join([strap(1),strap(-1),glasses(1),glasses(-1),temple(1),temple(-1),bridge])
def shoe(s):
    a=H('foot.'+s);t=H('toe2-1.'+s);f=t-a;f[2]=0;f=n(f);r=np.cross(f,[0,0,1.]);  # r: outer/inner side
    fv=V0[[i for i in body if V0[i][2]<.06 and (V0[i][0]>0)==(s=='L')]];al=(fv-a)@f;heel=al.min()-.012;L=al.max()-al.min()+.024;mid=((fv-a)@r);mc=(mid.max()+mid.min())/2
    zb=-.014;inn=np.sign(-a[0]*r[0])
    def hw(u):return .049*np.clip(1-(1-u/.12)**2 if u<.12 else 1,0,1)**.5*(1 if u<.75 else np.sqrt(max(1-((u-.75)/.25)**2.4,0)))*(.86+.20*np.exp(-((u-.70)/.22)**2))
    def cl(u):return mc+inn*.006*np.sin(np.pi*u)
    P0=lambda u,x,z:np.array([a[0],a[1],0])+f*(heel+L*u)+r*(cl(u)+x)+np.array([0,0,z])
    def sole(u,v):
        u2=.5-.5*np.cos(np.pi*u);w=hw(u2)+.004;q=2*np.pi*v;sg=lambda x,e:np.sign(x)*abs(x)**e
        return P0(u2,w*sg(np.cos(q),.35),zb+.013+.013*sg(np.sin(q),.35)+.010*max(0,(u2-.8)/.2)**2),(.62,.60,.55) if np.sin(q)>-.8 else (.25,.16,.09)
    def upper(u,v):
        u2=.5-.5*np.cos(np.pi*u);w=hw(u2);q=np.pi*v
        h=.105-.0*u2 if u2<.30 else .105-.062*(3*((u2-.30)/.42)**2-2*((u2-.30)/.42)**3 if u2<.72 else 1.)
        h*=np.clip(np.sin(min(u2/.03,1)*np.pi/2),.0,1)**.5*np.clip(1-((u2-.86)/.14)**2 if u2>.86 else 1,0,1)**.5+1e-3
        nar=1-.30*(np.sin(q)**2)*(h/.105)
        x=w*np.sign(np.cos(q))*abs(np.cos(q))**.75*nar;z=zb+.020+h*np.sin(q)**.8
        c=(u2,(z-zb)/.15,1.)
        return P0(u2,x,z),c
    L_=[orient(*grid(40,28,sole),P0(.5,0,zb+.013)),orient(*grid(110,72,upper,False),P0(.5,0,zb))]
    for i in range(5):
        u2=.40+i*.055;h=.105-.062*(3*((u2-.30)/.42)**2-2*((u2-.30)/.42)**3)
        R=np.stack([r,f,[0,0,1]],1);L_.append(box(P0(u2,0,zb+.020+h+.001),(.046-.002*i,.007,.006),R,(.75,.74,.70),.6))
    return join(L_)
def puck(s):
    w=H('wrist.'+s);k=H('finger3-1.'+s);fr=n(k-w);ac=n(H('finger2-1.'+s)-H('finger5-1.'+s));sg=1 if s=='L' else -1
    pn=n(np.cross(k-w,H('finger2-1.'+s)-H('finger5-1.'+s))*(-sg));c=w*.35+k*.65+pn*.026;R=np.stack([n(np.cross(fr,pn)),fr,pn],1)
    return join([box(c,(.066,.078,.016),R,(.80,.80,.77),.55),box(w-fr*.012,(.070,.040,.052),R,(.03,.032,.036),.7),box(w-fr*.012-pn*.027,(.036,.030,.006),R,AC,.5)])
# board: x nose, y toe side, z up; deck top .117
def outline(x):
    a=abs(x)/.49;return .122*np.sqrt(max(1-a**5.5,0))*(1-.10*a**2)*(.94+.06*np.cos(x*9))
def deck(u,v):
    x=(-np.cos(np.pi*u))*.49;w=outline(x);q=2*np.pi*v;sg=lambda t,e:np.sign(t)*abs(t)**e
    y=w*sg(np.cos(q),.5);con=.010*(y/.122)**2-.004*(1-(x/.49)**2)+.02*max(0,abs(x)-.38)/.11
    up=np.sin(q)>0.25;c=(.022,.022,.024) if up else (.42,.25,.12)
    if np.sin(q)<-.8:c=(.12,.33,.36) if abs(y+.02*np.sin(x*20))>.03 else (.85,.80,.68)
    return np.array([x,y,.111+con+.006*sg(np.sin(q),.45)]),c
def truck(sx):
    M=(.42,.43,.45);X=sx*.34
    ax=grid(4,14,lambda u,v:(np.array([X,(-.5+u)*.262,.036])+.0045*np.array([np.cos(2*np.pi*v),0,np.sin(2*np.pi*v)]),M))
    return join([box((X,0,.098),(.085,.058,.012),col=M,r=.4),box((X,0,.040),(.030,.150,.024),col=M,r=.6),box((X-sx*.012,0,.068),(.032,.034,.056),col=(.55,.16,.05),r=.7),box((X+sx*.026,0,.070),(.022,.026,.05),R=axang(np.array([0,1.,0]),sx*.6),col=M,r=.6),orient(*ax,np.array([X,0,.036]))])
board=join([orient(*grid(90,40,deck),np.array([0,0,.111])),truck(1),truck(-1)])
def wheel(u,v):    # axis along y, centred on the origin
    pr=[(.010,-.024),(.026,-.024),(.033,-.021),(.0355,-.012),(.0355,.012),(.033,.021),(.026,.024),(.012,.024),(.010,.010),(.0,.010)]
    r,y=pr[int(round(u*(len(pr)-1)))];q=2*np.pi*v
    c=(.86,.25,.07) if r>.022 else (.70,.70,.68)
    if r>.022 and r<.030 and int(v*24)%6<2:c=(.93,.80,.6)
    return np.array([r*np.cos(q),y,r*np.sin(q)]),c
wh=orient(*grid(10,48,wheel),np.zeros(3))
R=dict(helmet=head,face=face,shoeL=shoe('L'),shoeR=shoe('R'),puckL=puck('L'),puckR=puck('R'),board=board,wheel=wh)
np.savez('parts.npz',**{f'{k}_{a}':x for k,(p,c,i) in R.items() for a,x in(('P',p),('C',c),('I',i),('N',nrm(p,i)))})
print({k:len(v[0]) for k,v in R.items()})
