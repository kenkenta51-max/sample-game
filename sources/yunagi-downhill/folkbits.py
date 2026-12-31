"""Passers-by, step 2: hair, shoes, collars, bags, hats, and only the skin that can be seen. usage: folkbits.py <folder> <n>"""
import sys, numpy as np, bpy
from mathutils.bvhtree import BVHTree
from folk import *
d,i=sys.argv[1],int(sys.argv[2]); c=CAST[i]; A=np.load(f'{d}/a{i}.npz'); V,T,W=A['V'],A['T'],A['W']; J={b:A['J'][j] for j,b in enumerate(P.BN)}; E={b:A['E'][j] for j,b in enumerate(P.BN)}; N=P.vnorm(V,T); k=(V[np.unique(T),2].max())/1.7 if not c.get('sit') else c['body']['h']/1.7; out={}
top_v,top_t,bot_v,bot_t=A['top_v'],A['top_t'],A['bottom_v'],A['bottom_t']; whole=Near(V,T,N)
class B_: pass
B=B_(); B.V,B.T,B.N,B.W,B.J,B.near=V,T,N,W,J,whole
kd=lambda v,t:BVHTree.FromPolygons(v.tolist(),t.tolist())
male_=c['body']['sex']=='male'
# ---- head frame ----
hj,ht=J['head'],E['head']; hv=V[np.unique(T[(W[:,[BI['head'],BI['neck']]].sum(1)>.5)[T].all(1)])]; hz=hv[:,2].max(); yc=hv[hv[:,2]>hz-.10*k][:,1].mean(); R_=.225*k; hh=lambda p:(p[:,2]-(hz-R_))/R_; ff=lambda p:-(p[:,1]-yc)/(.10*k); out['head']=np.array([hz,yc,k])
def ngrid(sh,s,seed): return gaussian_filter(np.random.default_rng(seed).standard_normal(sh),s,mode='wrap')
def noise(p,sc,seed):
    g=noise.g.setdefault(seed,(lambda q:q/q.std())(ngrid((48,48,48),1.2,seed))); from scipy.ndimage import map_coordinates as mc; return mc(g,(np.asarray(p)*sc).T,order=1,mode='grid-wrap')
noise.g={}
# hairline: height above which there is hair, by how far forward one looks
HL=lambda f:np.interp(f,[-1.1,-.55,-.05,.12,.30,.62,.80,.97],[.10,.12,.30,.44,.50,.70,.80,.83])
er_=hv[(np.abs(hv[:,0])>np.abs(hv[:,0])[(hv[:,2]>hz-.16*k)].max()-.012*k)&(hv[:,2]>hz-.20*k)]; print(i,'ear',ff(er_).min().round(2),ff(er_).max().round(2),hh(er_).min().round(2),hh(er_).max().round(2)); EB,EF,ET=ff(er_).min()-.10,ff(er_).max()+.06,hh(er_).max()+.02
sty=c.get('hair','side'); hair=None
if sty in('side','crop','bun','mop'):
    sb=ET-.17 if male_ else ET+.02
    HL=(lambda f:np.interp(f,[-1.1,EB-.12,EB,EF,EF+.03,EF+.13,EF+.17,.62,.80,.97],[.13,.17,ET,ET,sb,sb,ET+.08,.80,.885,.91])) if sty!='mop' else (lambda f:np.interp(f,[-1.1,EB-.12,EB,EF,EF+.13,EF+.2,.62,.80,.97],[.11,.14,ET-.08,ET-.08,ET-.16,ET-.05,.66,.76,.78]))
if sty!='bald':
    h=.0062; m_=.05 if sty=='curly' else 0; lo=np.array([-.16*k-m_,yc-.17*k-m_,hz-(.50 if sty in('long','bob') else .28)*k]); hi=np.array([.16*k+m_,yc+.19*k+m_,hz+.10*k+m_]); a,g,q=grid(lo,hi,h); sh=g.shape[:3]; D=whole(q); f,u,ax=ff(q),hh(q),np.abs(q[:,0])/(.08*k); line=HL(f)+noise(q,55,3)*.012+noise(q*[1,1,.3],26,4)*.016*ss(.3,.7,f)
    az=np.arctan2(q[:,0],-(q[:,1]-yc)); up=C01((u-line)/(.60 if sty in('side','mop','bun') else .30))**.8; edge=ss(-.01,.26 if sty in('side','crop','bun') else .16,u-line)
    if sty=='side': part_=q[:,0]/k-.030; th=.007+.022*up*(.55+.45*ss(-.05,.02,part_)*1.)+.010*ss(.75,1.,u)*C01(f+.6); th=th*edge+.0026*noise(np.c_[q[:,0]*1.6,q[:,1]*.45,q[:,2]*.6],80,5)*up-.006*np.exp(-(part_/.006)**2)*ss(.80,.9,u)*ss(-.3,.1,f)
    elif sty=='crop': th=.0045*edge+.0009*noise(q,170,5)
    elif sty=='mop': th=(.012+.030*up)*edge+.0055*noise(q*[1,1,.55],62,5)*up+.012*ss(.62,.80,u)*ss(.35,.8,f)
    elif sty=='curly': th=(.018+.040*ss(0,.5,u-line))*ss(-.02,.05,u-line)+.0085*noise(q,95,5)+.006*noise(q,45,6)
    elif sty in('bun',): th=(.008+.007*up)*edge+.0016*noise(np.c_[q[:,0]*1.3,q[:,1]*.35,q[:,2]*.7],105,5)*up
    else: th=(.012+.012*up)*edge+.0022*noise(np.c_[q[:,0]*1.5,q[:,1]*1.5,q[:,2]*.18],85,5)*up-.007*np.exp(-(q[:,0]/k/.004)**2)*ss(.8,.95,u)
    F=(D-th*k).reshape(sh); F=np.where((u<line-.02).reshape(sh),np.maximum(F,.004),F); F=np.maximum(F,(line-.015-u).reshape(sh)*R_)
    if sty in('long','bob'):       # a curtain round the back and sides, hanging clear of the shoulders
        end=hz-((.44 if sty=='long' else .285)-(.12 if sty=='long' else .03)*ss(2.1,1.35,np.abs(az)))*k; rx,ry=.092*k,.112*k; e=np.sqrt((q[:,0]/rx)**2+((q[:,1]-yc-.012*k)/ry)**2); wav=.020*noise(np.c_[np.sin(az)*.10,np.cos(az)*.10,q[:,2]*.10],70,7)+.050*noise(np.c_[q[:,0],q[:,1],q[:,2]*.05],150,8); z=q[:,2]; a0_=1.44+.20*ss(hz-.12*k,hz-.26*k,z); sp=.93+.17*ss(hz-.08*k,hz-.30*k,z); shell=(np.abs(e/sp-.985+wav*.5)-.018-.105*ss(-.05,.55,np.abs(az)-a0_)*(1-.55*ss(end+.10*k,end,z))*ss(hz-.03*k,hz-.13*k,z))*.10*k; a0_=1.44+.20*ss(hz-.12*k,hz-.26*k,z); ed=(np.abs(az)-a0_)*.09*k; C=np.maximum.reduce([shell,-ed,z-(hz-.075*k),end+.012*noise(np.c_[q[:,0],q[:,1],z*0],160,10)*k-z]); body_=whole(q); C=np.maximum(C,.003-body_); F=smin(F,C.reshape(sh),.016*k)
        if sty=='long': C2=None
    if sty=='bun': bc=np.array([0,yc+.112*k,hz-.045*k]); r=np.linalg.norm((q-bc)/[1,.85,1],axis=1); F=smin(F,(r-.036*k-.0022*noise(np.c_[np.arctan2(q[:,2]-bc[2],q[:,0])*.05,r,r*0],90,11)).reshape(sh),.012)
    v,t=iso(gaussian_filter(F,.45),a,h); t=t if (P.vnorm(v,t)*(v-[0,yc,hz-.1*k])).sum()>0 else t[:,::-1]; v,t=big(v,t,1); out['hair_v'],out['hair_t']=v,t
# ---- shoes ----
sk=c.get('bottom')=='skirt'; boot=c['kind']=='coat' and c['body']['sex']=='female'; SV=[];ST=[];o=0; SOLE=.020
if not c.get('sit'):
    for s in 'LR':
        a0,e=J['foot'+s],E['foot'+s]; pb=part(B,['foot'+s,'shin'+s],.12); low=V[(W[:,BI['foot'+s]]>.4)]; lo=low.min(0)-[.03,.035,.03]; hi=low.max(0)+[.03,.03,.02]; hi[2]=(.24 if boot else .115)*k; h=.0062; a,g,q=grid(lo,hi,h); F=gaussian_filter(pb(q).reshape(g.shape[:3]),1.4)-.0085; z=a[2]; x=q[:,1].reshape(F.shape); F=fall(F,h,z,.045,-.02); F=np.maximum(F,-(q[:,2]+SOLE).reshape(F.shape)); toe=lo[1]+.035
        F=F-.0035*ss(.004,-.004,q[:,2]-.004).reshape(F.shape); v,t=iso(gaussian_filter(F,.6),a,h); an=(.215 if boot else .088)*k; v,t=cut(v,t,lambda p:p[:,2]-an-(.0 if boot else .28*np.clip(p[:,1]-a0[1],-.045,.1))); v,t=big(v,t); SV.append(v); ST.append(t+o); o+=len(v)
else:
    for s in 'LR': pb=part(B,['foot'+s],.12); low=V[W[:,BI['foot'+s]]>.4]; lo=low.min(0)-.035; hi=low.max(0)+.03; h=.0062; a,g,q=grid(lo,hi,h); F=gaussian_filter(pb(q).reshape(g.shape[:3]),1.4)-.0085; F=fall(F,h,a[2],low[:,2].min()+.045,-.02); F=np.maximum(F,-(q[:,2]-low[:,2].min()+SOLE).reshape(F.shape)); v,t=iso(gaussian_filter(F,.6),a,h); v,t=cut(v,t,lambda p:p[:,2]-J['foot'+s][2]-.03*k-.28*np.clip(p[:,1]-J['foot'+s][1],-.045,.1)); v,t=big(v,t); SV.append(v); ST.append(t+o); o+=len(v)
out['shoes_v'],out['shoes_t']=np.concatenate(SV),np.concatenate(ST)
if c.get('bottom','trousers')=='trousers':
    if boot: bot_v,bot_t=big(*cut(bot_v,bot_t,lambda p:.198*k-p[:,2]),2)
    sh=Near(out['shoes_v'],out['shoes_t'],P.vnorm(out['shoes_v'],out['shoes_t'])); lowz=out['shoes_v'][:,2].min()
    for _ in range(2): q=bot_v[:,2]<lowz+(.26 if boot else .15); w=outside(bot_v,sh,bot_t,.010 if not boot else -.006); bot_v=np.where(q[:,None],w,bot_v) if not boot else bot_v
    out['bottom_v'],out['bottom_t']=bot_v,bot_t
# ---- collar: follows the neck opening ----
def ring(v,t,near,n=72):
    r=rim(t); r=r[np.linalg.norm(v[r]-near,axis=1)<.17*k]; r=r[v[r][:,2]>near[2]-.10*k]; p=v[r]; c0=p.mean(0); th=np.arctan2(p[:,0]-c0[0],-(p[:,1]-c0[1])); o=np.argsort(th); th=th[o]; p=p[o]; a=np.linspace(-np.pi,np.pi,n,endpoint=False); q=np.stack([np.interp(a,np.r_[th-2*np.pi,th,th+2*np.pi],np.tile(p[:,j],3)) for j in range(3)],1); return a,gaussian_filter(q,(1.5,0),mode='wrap'),c0
a,ring_,c0=ring(top_v,top_t,J['neck']); rd=ring_-c0; rd[:,2]=0; rd/=np.linalg.norm(rd,axis=1,keepdims=True); up=np.array([0,0,1.]); kind=c['kind']; prof=None; gap=0
fr=np.exp(-(a/.50)**2)
if kind in('shirt','denim'): gap=.42; ln=(.042+.022*np.exp(-((np.abs(a)-.30)/.22)**2)); prof=lambda s,m:[(0,0,-.006),(-.004,0,.012),(-.003,0,.028),(.004,0,.034),(.014,0,.026),(.024+.004*fr[m],0,.026-ln[m]*.55),(.031+.006*fr[m],0,.026-ln[m])]
elif kind in('coat','blazer'): gap=.62 if kind=='blazer' else .42; ln=np.where(np.abs(a)<1.0,.085,.062); prof=lambda s,m:[(0,0,-.010),(-.006,0,.018),(.0,0,.038),(.010,0,.040),(.020,0,.026),(.030,0,.026-ln[m]*.6),(.036,0,.026-ln[m])]
elif kind=='hoodie': prof=lambda s,m:[(0,0,-.01),(-.010,0,.016),(.0,0,.036),(.020+.035*bk[m],0,.040+.01*bk[m]),(.036+.075*bk[m],0,.020),(.032+.085*bk[m],0,-.03-.05*bk[m]),(.016+.045*bk[m],0,-.05-.10*bk[m]),(.004,0,-.05-.10*bk[m])]
else: prof=lambda s,m:[(0,0,-.012),(.0035,0,-.008),(.0035,0,.004),(.0,0,.009),(-.004,0,.004)]
bk=ss(1.2,2.6,np.abs(a)); L=len(prof(0,0)); PV=[]; idx=[]; n=len(a)
ms=[m for m in range(n) if abs(a[m])>=gap/2]; full=gap==0
for m in ms:
    for q in prof(0,m): PV.append(ring_[m]+rd[m]*q[0]*k+up*q[2]*k)
TT=[]
for x in range(len(ms) if full else len(ms)-1):
    y=(x+1)%len(ms)
    if not full and (abs(a[ms[y]]-a[ms[x]])>.2): continue
    for s in range(L-1): p0,p1,q0,q1=x*L+s,x*L+s+1,y*L+s,y*L+s+1; TT+=[(p0,q0,p1),(q0,q1,p1)]
if not full: y,x=0,len(ms)-1; TT+=[t_ for s in range(L-1) for t_ in ((x*L+s,y*L+s,x*L+s+1),(y*L+s,y*L+s+1,x*L+s+1))] if abs(abs(a[ms[0]])+abs(a[ms[-1]])-2*np.pi)<.3 else []
cv,ct=np.array(PV),np.array(TT); cv=np.concatenate([cv]); d0=whole(cv); jn=whole.k.query(cv)[1]; cv+=whole.n[jn]*np.clip(.003-d0,0,.02)[:,None]; tb=Near(top_v,top_t,P.vnorm(top_v,top_t)); s_=np.arange(len(cv))%L; dd=tb(cv); jn=tb.k.query(cv)[1]; cv+=tb.n[jn]*(np.clip(.0035-dd,0,.03)*(s_>=L-3 if L>5 else 0))[:,None]; out['collar_v'],out['collar_t']=cv,ct
# ---- what they carry ----
def surf(lo,hi,h,f): a,g,q=grid(np.array(lo,float),np.array(hi,float),h); v,t=iso(gaussian_filter(f(q).reshape(g.shape[:3]),.5),a,h); return v,t
rb=lambda p,c_,b,r:(lambda x:np.linalg.norm(np.maximum(x,0),axis=1)+np.minimum(x.max(1),0)-r)(np.abs(p-c_)-np.array(b)+r); X=[]
cl=lambda p:tb.k.query(p)
def strap(pts,w,th):
    """a band laid over the clothes along the given points"""
    pts=np.array(pts,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]; u=np.linspace(0,s[-1],56); q=np.stack([np.interp(u,s,pts[:,j]) for j in range(3)],1); q=gaussian_filter(q,(2.5,0),mode='nearest'); _,j=tb.k.query(q); dd=tb(q); q+=tb.n[j]*np.clip(.007-dd,0,.16)[:,None]; q=gaussian_filter(q,(1.2,0),mode='nearest'); _,j=tb.k.query(q); q+=tb.n[j]*np.clip(.007-tb(q),0,.08)[:,None]; nr=tb.n[j]; tg=np.gradient(q,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True); sd=np.cross(tg,nr); sd/=np.linalg.norm(sd,axis=1,keepdims=True)+1e-9; nr=np.cross(sd,tg); v=[];t=[]
    for m in range(len(q)):
        for x,y in ((-w,0),(-w,th),(w,th),(w,0)): v.append(q[m]+sd[m]*x+nr[m]*y)
    v=np.array(v); e_=v.reshape(-1,4,3); lift=np.zeros((len(q),2))
    for a_,(b0,b1) in enumerate(((0,1),(3,2))): lift[:,a_]=gaussian_filter(np.clip(.003-tb(e_[:,b0]),0,.05),1.2)*1.25; e_[:,b0]+=nr*lift[:,a_:a_+1]; e_[:,b1]+=nr*lift[:,a_:a_+1]
    v=e_.reshape(-1,3)
    for m in range(len(q)-1):
        for e in range(4): p0,p1=m*4+e,m*4+(e+1)%4; t+=[(p0,p1,p1+4),(p0,p1+4,p0+4)]
    X.append((np.array(v),np.array(t)))
bag=c.get('bag'); sl,sr=J['uarmL'],J['uarmR']; hp=J['hips']
if bag=='pack':
    bc=np.array([0,J['chest'][1]+.0,J['chest'][2]+.02*k]); yb=top_v[(np.abs(top_v[:,0])<.10)&(np.abs(top_v[:,2]-bc[2])<.2)][:,1].max(); bc[1]=yb+.055*k; f=lambda p:smin(rb(p*[1,1,1]+np.c_[0*p[:,0],.02*ss(0,.25,np.abs(p[:,2]-bc[2])),0*p[:,0]],bc,[.140*k,.070*k,.215*k],.055),rb(p,bc+[0,.070*k,-.08*k],[.105*k,.035*k,.105*k],.03),.02); X.append(surf(bc-[.2,.14,.28],bc+[.2,.18,.28],.011,f))
    for g_ in (-1,1): x=g_*.092*k; strap([[x*.9,yb,bc[2]+.17*k],[x*1.05,J['neck'][1]+.03,J['neck'][2]-.01*k],[x*1.15,J['neck'][1]-.07*k,J['chest'][2]+.12*k],[x*1.3,J['chest'][1]-.12*k,J['chest'][2]-.02*k],[x*1.75,J['chest'][1]-.03,J['chest'][2]-.13*k],[x*1.1,yb,bc[2]-.16*k]],.024*k,.007)
elif bag=='shoulder':
    bc=np.array([-(.195*k),hp[1]+.02,hp[2]-.02*k]); q_=np.abs(top_v[:,2]-bc[2])<.08; bc[0]=min(np.r_[top_v[q_&(np.abs(top_v[:,0])<.26*k),0],bot_v[np.abs(bot_v[:,2]-bc[2])<.08,0]])-.040*k; X.append(surf(bc-[.10,.20,.16],bc+[.10,.20,.16],.0085,lambda p:smin(rb(p,bc,[.038*k,.125*k,.090*k],.022),rb(p,bc+[-.022*k,0,.022*k],[.026*k,.128*k,.070*k],.014),.006)))
    strap([bc+[.01,-.10*k,.085*k],[-.13*k,J['chest'][1]-.12*k,J['chest'][2]-.05*k],[.02*k,J['chest'][1]-.13*k,J['chest'][2]+.10*k],[.085*k,J['neck'][1]-.03,J['neck'][2]-.0*k],[.080*k,J['neck'][1]+.05*k,J['neck'][2]-.03*k],[0,J['chest'][1]+.13*k,J['chest'][2]+.05*k],[-.13*k,J['chest'][1]+.10*k,J['chest'][2]-.12*k],bc+[.01,.10*k,.085*k]],.012*k,.004)
elif bag=='tote':
    ho=E['handL'] if 0 else J['handL']; bc=ho+np.array([.012,-.01,-.40*k]); X.append(surf(bc-[.10,.24,.24],bc+[.10,.24,.24],.0095,lambda p:rb(p+np.c_[.012*np.sin(p[:,1]*17+p[:,2]*9),0*p[:,0],0*p[:,0]],bc,[.045*k,.175*k,.170*k],.020)))
    for g_ in (-1,1):
        pts=np.array([bc+[g_*.030,-.075*k,.16*k],bc+[g_*.022,-.045*k,.27*k],ho+[g_*.004,-.005,-.085*k],bc+[g_*.022,.045*k,.27*k],bc+[g_*.030,.075*k,.16*k]]); s=np.linspace(0,1,24); q=gaussian_filter(np.stack([np.interp(s,np.linspace(0,1,5),pts[:,j]) for j in range(3)],1),(1.6,0),mode='nearest'); v=[];t=[]
        for m in range(24): v+=[q[m]+[0,-.009,0],q[m]+[.004,0,0],q[m]+[0,.009,0],q[m]+[-.004,0,0]]
        for m in range(23):
            for e in range(4): p0,p1=m*4+e,m*4+(e+1)%4; t+=[(p0,p1,p1+4),(p0,p1+4,p0+4)]
        X.append((np.array(v),np.array(t)))
if X: o=0;v=[];t=[]; [(v.append(a_),t.append(b_+sum(len(z) for z in v[:-1]))) for a_,b_ in X]; out['bag_v'],out['bag_t']=np.concatenate(v),np.concatenate(t)
if c.get('hat')=='flat':
    q0=np.array([0,yc,hz]); tilt=lambda p:p[:,2]-hz+.016+.20*(p[:,1]-yc)
    def f(p): z=tilt(p); r=np.sqrt((p[:,0]/(.108*k))**2+((p[:,1]-yc+.012*k)/(.135*k))**2); dome=smax_(r-1.,(z-.030*k+.022*k*r*r)/(.10*k),.25)*.1*k; dome=np.maximum(dome,-(z+.040*k)); fr_=(p[:,1]-yc+.10*k); brim=np.maximum(np.abs(z+.036*k+.35*np.maximum(-fr_-.02*k,0)+.9*p[:,0]**2/k)-.0045,np.maximum(np.sqrt((p[:,0]/(.088*k))**2+((p[:,1]-yc+.075*k)/(.105*k))**2)-1.,(p[:,1]-yc+.06*k)/(.1*k))*.09*k); return np.minimum(dome,brim)
    smax_=lambda a,b,q:np.maximum(a,b)+q*.25*np.maximum(q-np.abs(a-b),0)**2/q**2; v,t=surf([-.16*k,yc-.24*k,hz-.14*k],[.16*k,yc+.18*k,hz+.08*k],.0062,f); v,t=cut(v,t,lambda p:-(whole(p)+.012)); out['hat_v'],out['hat_t']=big(v,t)
if c.get('glasses'):
    el=V[np.unique([x for f_ in P.grp['helper-l-eye'] for x in f_])]; er=V[np.unique([x for f_ in P.grp['helper-r-eye'] for x in f_])]; pts=[]; v=[];t=[]
    def tube(q,r):
        o=sum(len(a_) for a_ in v); tg=np.gradient(q,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True)+1e-9; s1=np.cross(tg,[0,1,.01]); s1/=np.linalg.norm(s1,axis=1,keepdims=True)+1e-9; s2=np.cross(tg,s1); v.append(np.concatenate([q[m]+r*(np.outer(np.cos(b),s1[m])+np.outer(np.sin(b),s2[m])) for m in range(len(q)) for b in [np.arange(4)*np.pi/2]])); t.append(np.array([x for m in range(len(q)-1) for e in range(4) for x in ((o+m*4+e,o+m*4+(e+1)%4,o+m*4+4+(e+1)%4),(o+m*4+e,o+m*4+4+(e+1)%4,o+m*4+4+e))]))
    for eye in (el,er): ce=eye.mean(0)+[0,-.026*k,-.002]; b=np.linspace(0,2*np.pi,25); tube(np.stack([ce[0]+.0245*k*np.cos(b),ce[1]+.10*(ce[0]*0+.0245*k*np.cos(b))**2*20,ce[2]+.0185*k*np.sin(b)],1),.0016); sg=np.sign(ce[0]); tube(np.array([[ce[0]+sg*.0245*k,ce[1],ce[2]+.006],[ce[0]+sg*.034*k,ce[1]+.02*k,ce[2]+.006],[ce[0]+sg*.040*k,ce[1]+.075*k,ce[2]+.004]]),.0016)
    m0,m1=el.mean(0)+[0,-.026*k,0],er.mean(0)+[0,-.026*k,0]; s=np.sign(m0[0]); tube(np.array([m0-[s*.0245*k,0,-.004],(m0+m1)/2+[0,-.003,.007],m1+[s*.0245*k,0,.004]]),.0016); out['glasses_v'],out['glasses_t']=np.concatenate(v),np.concatenate(t)
# ---- eyes and the skin that shows ----
ey=P.tris(P.grp['helper-l-eye']+P.grp['helper-r-eye']); u,q=np.unique(ey,return_inverse=True); out['eyes_v'],out['eyes_t']=V[u],q.reshape(-1,3); out['eyec']=np.stack([V[np.unique(np.array(P.grp[f'helper-{s}-eye']))].mean(0) for s in 'lr'])
cov=[kd(top_v,top_t),kd(bot_v,bot_t),kd(out['shoes_v'],out['shoes_t'])]; vis=np.ones(len(V),bool); use=np.unique(T); mn=whole
for x in use:
    p,n=V[x],N[x]
    for b_,L_ in zip(cov,(.10,.10,.05)):
        if b_.ray_cast((p+n*1e-4).tolist(),n.tolist(),L_)[0] is not None: vis[x]=False; break
for _ in range(2): q=vis[T].any(1); w=np.zeros(len(V),bool); w[T[q]]=True; vis=w

if not c.get('sit'):        # nothing of the legs above the hem: it would only poke through the cloth
    leg_=W[:,[BI[b] for b in ('hips','spine','chest','thighL','thighR','shinL','shinR')]].sum(1)>.5; vis&=~(leg_&(V[:,2]>bot_v[:,2].min()+.045)&(V[:,2]<J['chest'][2]))
for s_ in 'LR':
    u_,e_,w_=J['uarm'+s_],J['farm'+s_],J['hand'+s_]; am_=(W[:,BI['uarm'+s_]]+W[:,BI['farm'+s_]])>.5; far_=(V-e_)@(w_-e_)/((w_-e_)@(w_-e_)); near_=(V-u_)@(e_-u_)/((e_-u_)@(e_-u_)); vis&=~(am_&((far_<.88) if c.get('sleeve','long')=='long' else (near_<c['slen']-.12)))
keep=vis[T].all(1)&(np.linalg.norm(V[T].mean(1)*0,axis=1)==0); u,q=np.unique(T[keep],return_inverse=True); out['skin_v'],out['skin_t'],out['skin_i']=V[u],q.reshape(-1,3),u
np.savez(f'{d}/b{i}.npz',**{k_:np.asarray(v_) for k_,v_ in out.items()}); print(i,{k_[:-2]:len(v_) for k_,v_ in out.items() if k_.endswith('_t')})
