"""Three street trees: a forking trunk grown step by step, with photographed twigs set on the outer branches."""
import sys, math, numpy as np
OUT=sys.argv[1]
def grow(seed,H=6.4,near=True):
    g=np.random.default_rng(seed); P=[];N=[];U=[];F=[];LP=[];LN=[];LU=[];LC=[]; tips=[]
    def tube(pts,rad,seg,vo):
        o=len(P); t0=pts[1]-pts[0]; a=np.cross(t0,[.3,.1,1.]); a/=np.linalg.norm(a); L=vo
        for i,p in enumerate(pts):
            t=pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]; t/=np.linalg.norm(t); a=a-t*(a@t); a/=np.linalg.norm(a); b=np.cross(t,a); L+=np.linalg.norm(p-pts[i-1]) if i else 0
            for k in range(seg+1):
                q=2*math.pi*k/seg; d=a*math.cos(q)+b*math.sin(q); w=1+.10*math.sin(3*q+i*.7)*(rad[i]>.05); P.append(p+d*rad[i]*w); N.append(d); U.append((k/seg*max(1,round(rad[0]*2*math.pi/.45)),L/.9))
        for i in range(len(pts)-1):
            for k in range(seg): A=o+i*(seg+1)+k; B=A+seg+1; F.extend([(A,A+1,B+1),(A,B+1,B)])
        return L
    def branch(p,d,r,l,lev,vo):
        n=6 if lev==0 else 4; pts=[p]; rad=[r*(1.35 if lev==0 else 1)]
        for i in range(n):
            d=d+g.normal(size=3)*(.035 if lev==0 else .17)+np.array([0,.10 if lev else 0,0]); d/=np.linalg.norm(d); p=p+d*l/n; pts.append(p); rad.append(r*(1-.42*(i+1)/n))
            if lev>=2 or (lev==1 and i>=2): tips.append((p,d,lev))
        vo=tube(np.array(pts),rad,(10,7,4,3)[lev],vo)
        if lev==3: return
        k=(5,3,3)[lev]; a0=g.random()*6.28
        for i in range(k):
            an=a0+i*2.4+g.normal()*.3; sp=(.62,.72,.8)[lev]*(.8+.4*g.random()); s=np.cross(d,[.2,.1,.97]); s/=np.linalg.norm(s); q=np.cross(d,s); nd=d*math.cos(sp)+(s*math.cos(an)+q*math.sin(an))*math.sin(sp); at=-1 if lev else (-1 if i<3 else -2); branch(pts[at],nd,rad[at]*(.66 if lev else .60)*(.85+.3*g.random()),(H*.27,H*.18,H*.12)[lev]*(.8+.4*g.random()),lev+1,vo)
    branch(np.array([0,-.12,0.]),np.array([.02,1,.01]),.115,H*.40,0,0.); T=np.array([t[0] for t in tips]); c=np.array([0,T[:,1].mean()-.35,0]); R=np.abs(T-c).max(0)
    for p,d,lev in tips:
        for j in range(5 if lev>2 else 3):
            q=p+g.normal(size=3)*.24; out=(q-c)/R; dep=min(1.,np.linalg.norm(out)); n=out/(np.linalg.norm(out)+1e-6)+np.array([0,.25,0]); n/=np.linalg.norm(n); f=n*.55+g.normal(size=3)*.55; f/=np.linalg.norm(f); e=np.cross(f,g.normal(size=3)); e/=np.linalg.norm(e); h=np.cross(f,e); s=.31*(.75+.5*g.random()); tx=.5*(g.random()<.5); k=1.55*(.60+.40*dep**1.5)*(.86+.28*g.random()); o=len(LP); warm=1+.18*(g.random()<.16)
            for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)): LP.append(q+(e*a+h*b)*s+f*(.10*s if a*b>0 else -.10*s)); LN.append(n); LU.append((tx+.5*(a>0),.5+.5*(b>0))); LC.append((k*warm,k,k*.9))
    A=lambda x,t=np.float32:np.array(x,t); q=len(LP)//4; print('tree',seed,'bark tris',len(F),'twigs',q,'top',round(float(A(LP)[:,1].max()),2),'crown',R.round(2),'lowest leaf',round(float(A(LP)[:,1].min()),2))
    return dict(P=A(P),N=A(N),U=A(U),F=A(F,np.int32),LP=A(LP).reshape(-1,4,3),LN=A(LN).reshape(-1,4,3),LU=A(LU).reshape(-1,4,2),LC=A(LC).reshape(-1,4,3))
np.savez(OUT,**{f'{k}{i}':v for i,s in enumerate((3,8,21)) for k,v in grow(s).items()})
