"""The whole street: houses, ground, furniture, quay. Writes the meshes, the light atlas layout and what the game needs to know."""
import sys, json, math, numpy as np
import course as C, facade as F
from geo import *
from facade import R, WHITE, IRON, STONE, ZINC, LEAD
OUT,PROPS=sys.argv[1],sys.argv[2]
r=R(2024); G=Geo(); GL=Glass(); LF=Geo(); PR=np.load(PROPS); layout=dict(shops=[],cafes=[],lamps=[],trees=[],seats=[],glows=[],props=[]); flowers=[]
CH=70; chunk=lambda s:int(math.floor(s/CH))
AW=[lin(x) for x in (0x7c2a24,0x1f473f,0x25365a,0x9c7430,0x59283a,0x2f3b34)]
def chart(w,h,d,at,kind,info): c=Chart(w,h,d,at,kind,info); c.id=len(G.charts); G.charts.append(c); return c
sgn=[0]
def house(A,B,y,drop,corner,want,s,D=9.,up=0,fall=0.,dens=10.5,seed=None):
    v=np.array([B[0]-A[0],0,B[2]-A[2]]); W0=np.linalg.norm(v); v/=W0; z=np.array([-v[2],0,v[0]]); o=np.array([A[0],y,A[2]]); S=F.style(r); G.chunk=chunk(s); g0=r.u(3.55,3.95); H=g0+S['floors']*S['fh']; y0=-drop
    shop=want and r()<.72; sign=sgn[0]%16 if shop else 0; sgn[0]+=shop
    ct=chart(W0,H+.9-y0,dens,lambda a,b,o=o,v=v:o+v*a+UP*(b+y0),'wall',dict(y0=y0,z=z,H=H,seed=r()*99)); w=Wall(G,GL,o,v,z,ct,r()*9)
    F.facade(w,W0,S,r,dict(ground=g0,drop=drop,up=up,fall=fall,shop=shop,sign=sign,aw=r.pick(AW) if shop and r()<.6 else None,flowers=flowers))
    for x,d in ((0.,-1),(W0,1)):
        if corner==d:
            o2=w.p(x,0,0 if d>0 else -D); x2=-z if d>0 else z; z2=v if d>0 else -v; y2=-drop-.4; ct2=chart(D,H+.9-y2,dens*.8,lambda a,b,o=o2,v=x2,y2=y2:o+v*a+UP*(b+y2),'wall',dict(y0=y2,z=z2,H=H,seed=r()*99)); w2=Wall(G,GL,o2,x2,z2,ct2,r()*9); F.facade(w2,D,S,r,dict(ground=g0,drop=drop+.4,nodoor=True,shop=False,up=0,fall=0,flowers=flowers))
        else: w.sx(S['k'] if S['brick'] else 'brick_a',x,-drop-2,H+.1,-D,0,d,S['col'] if S['brick'] else WHITE*.8)
    F.roof(w,W0,H,D,S,r); return w,W0,S,shop,sign,H
# ---- both sides of the street ----
J=C.JUNCTIONS; edges=[-52]+[q for j in J for q in (j-C.CORNER,j+C.CORNER)]+[768]
for sd in (-1,1):
    for e in range(0,len(edges),2):
        s,end=edges[e],edges[e+1]; first0=True
        while s<end-.1:
            L_=r.u(6.4,10.8)
            if end-s-L_<5.5: L_=(end-s)/2 if end-s>11.5 else end-s
            s1=s+L_; a,b=C.on_road(s,sd*C.FRONT),C.on_road(s1,sd*C.FRONT); hA=a[1]+C.pave_h(-999,C.FRONT); hB=b[1]+C.pave_h(-999,C.FRONT); y=max(hA,hB)+.02; first=first0 and e>0; last=s1>=end-.1; gap=abs(hA-hB)
            q=house(b,a,y,gap+.5,1 if first else -1 if last else 0,True,(s+s1)/2,9.,1,gap) if sd>0 else house(a,b,y,gap+.5,-1 if first else 1 if last else 0,True,(s+s1)/2,9.,-1,gap)
            if q[3]: layout['shops'].append(dict(s=round((s+s1)/2,3),L=round(L_,3),sd=sd,sign=q[4]))
            s=s1; first0=False
# ---- side streets ----
for j in J:
    for sd in (-1,1):
        for q in (-1,1):
            u=C.FRONT+9
            while u<62:
                L_=r.u(7,11); a,b=C.frame(j,q*C.CORNER,sd*u),C.frame(j,q*C.CORNER,sd*(u+L_)); f=sd*q>0; house(a if f else b,b if f else a,a[1]+.1,.5,0,r()<.5,j,7.,dens=5.); u+=L_
        a,b=C.frame(j,14,sd*72),C.frame(j,-14,sd*72); house(*((a,b) if sd>0 else (b,a)),a[1]+.1,1.,0,True,j,8.,dens=5.)
# ---- ground: every texel of road and pavement has its own light, wear, water and paint ----
nk=0
def strip(ss,us,hf,at,layer_of,tintf,cid,s0,u0,uvf=None):
    """a ribbon of quads; hf(s,u) height, at(s,u,h) point"""
    P=np.array([[at(s,u,hf(s,u)) for u in us] for s in ss]); Nn=np.zeros_like(P); ds=np.gradient(P,axis=0); du=np.gradient(P,axis=1) if len(us)>1 else None; Nn=np.cross(du,ds); Nn/=np.linalg.norm(Nn,axis=2,keepdims=True)+1e-12; Nn*=np.sign(Nn[...,1:2]+1e-9)
    for i in range(len(ss)-1):
        sm=(ss[i]+ss[i+1])/2; G.chunk=chunk(sm) if cid is None or G.charts[cid].kind=='main' else G.chunk
        for k in range(len(us)-1):
            um=(us[k]+us[k+1])/2; la=layer_of(sm,um)
            if la is None: continue
            idx=[(i,k),(i,k+1),(i+1,k+1),(i+1,k)]; Q=[P[a] for a in idx]; N=np.array([Nn[a] for a in idx]); sf=np.cross(Q[1]-Q[0],Q[2]-Q[0]); steep=abs(sf[1])<.6*np.linalg.norm(sf)
            if steep: n=sf/np.linalg.norm(sf); N=np.array([n]*4)
            m=METRES[la]; U=[(us[b]/m,ss[a]/m) if la!='pave' else (ss[a]/m,us[b]/m) for a,b in idx]; lm=[(ss[a]-s0,us[b]-u0) for a,b in idx] if cid is not None else None
            if sf[1]<0 and not steep: Q=[Q[1],Q[0],Q[3],Q[2]]; N=N[[1,0,3,2]]; U=[U[1],U[0],U[3],U[2]]; lm=lm and [lm[1],lm[0],lm[3],lm[2]]
            G.quad(la,Q,N,U,tintf(sm,um,la),-1 if cid is None else cid,lm)
def road_layer(s,u):
    a=abs(u)
    if a>3.6 and min(abs(s-j) for j in J)>9: return 'cobble'
    if a>3.42 and min(abs(s-j) for j in J)>9: return 'trim'
    return 'asphalt'
rough=lambda s,u:float(.010*(C.noise(s*.3,u)-.5))
def road_tint(s,u,la): return WHITE*(.40 if la=='asphalt' else .62) if la!='trim' else lin(0x5d5a54)
S_=np.linspace(-56,768,5)
for q in range(4):
    a,b=S_[q],S_[q+1]; cm=chart(b-a,18.4,14.,lambda x,y,a=a:C.on_road(a+x,y-9.2,0),'main',dict(s0=a,u0=-9.2)); ss=np.arange(a,b+.01,(b-a)/round((b-a)/1.6)); us=[-5.45,-4.5,-3.6,-3.42,-1.7,0,1.7,3.42,3.6,4.5,5.45]
    strip(ss,us,lambda s,u:C.crown(u)+rough(s,u),C.on_road,road_layer,road_tint,cm.id,a,-9.2)
    for sd in (-1,1):
        for e0,e1 in zip([-52]+[j+C.SIDE for j in J],[j-C.SIDE for j in J]+[768]):
            lo,hi=max(a,e0),min(b,e1)
            if hi-lo<.05: continue
            n=max(1,round((hi-lo)/1.6)); ps=[KU*sd for KU in (C.KERB+.17,6.6,7.5,C.FRONT+.6)]; ss2=np.linspace(lo,hi,n+1)
            strip(ss2,ps if sd>0 else ps[::-1],lambda s,u:.072+.012*(abs(u)-C.KERB),C.on_road,lambda s,u:'pave',lambda s,u,l:np.array([1.25,1.22,1.2]),cm.id,a,-9.2)
            m=max(1,round((hi-lo)/.92))                                  # kerb stones, each a little different
            for i in range(m):
                s0=lo+(hi-lo)*i/m+.006; s1=lo+(hi-lo)*(i+1)/m-.006; t=STONE*r.u(.62,.95); dh=r.u(-.006,.004); G.chunk=chunk(s0); pr=[(C.KERB+r.u(-.006,.004),-.10),(C.KERB,.045+dh),(C.KERB+.012,.064+dh),(C.KERB+.03,.071+dh),(C.KERB+.17,.073+dh)]
                for (u0,h0),(u1,h1) in zip(pr[:-1],pr[1:]):
                    A,B,C1,D1=C.on_road(s0,sd*u0,h0),C.on_road(s1,sd*u0,h0),C.on_road(s1,sd*u1,h1),C.on_road(s0,sd*u1,h1); P=[A,B,C1,D1] if sd<0 else [B,A,D1,C1]; n=np.cross(P[1]-P[0],P[2]-P[0]); n/=np.linalg.norm(n)
                    if (n@(C.on_road(s0,0)-A)<0 if abs(n[1])<.3 else n[1]<0): P=[P[1],P[0],P[3],P[2]]; n=-n
                    G.quad('trim',P,n,[(s0/2.1,h0+u0),(s1/2.1,h0+u0),(s1/2.1,h1+u1),(s0/2.1,h1+u1)],t)
for j in J:
    for sd in (-1,1):
        G.chunk=chunk(j); cs=chart(70,12.4,8.,lambda x,y,j=j,sd=sd:C.frame(j,y-6.2,sd*(x+C.KERB)),'side',dict(j=j,sd=sd)); us=np.array([5.4,8,12,18,25,32,40,50,60,75.3]); at=lambda u,v,h,j=j,sd=sd:C.frame(j,v,sd*u)+UP*h; gc=G.chunk
        strip(us,[-3.45,-1.7,0,1.7,3.45],lambda u,v:C.crown(5.4)-.003,at,lambda u,v:'asphalt',lambda *a:WHITE*.40,cs.id,C.KERB,-6.2)
        for q in (-1,1):
            vs=[C.SIDE+.17,4.6,C.CORNER+.15]; vs=[q*x for x in vs]; ug=np.array([5.57,8.45,12,18,25,32,40,50,60,75.3]); strip(ug,vs if q>0 else vs[::-1],lambda u,v:.074+.008*(abs(v)-3.4),at,lambda u,v:'pave',lambda *a:np.array([1.25,1.22,1.2]),cs.id,C.KERB,-6.2)
            for u0 in np.arange(5.4,60,1.0):
                t=STONE*r.u(.62,.95); pr=[(3.4,-.1),(3.4,.045),(3.412,.066),(3.43,.072),(3.57,.075)]
                for (v0,h0),(v1,h1) in zip(pr[:-1],pr[1:]):
                    A,B,C1,D1=at(u0+.006,q*v0,h0),at(u0+.99,q*v0,h0),at(u0+.99,q*v1,h1),at(u0+.006,q*v1,h1); n=np.cross(B-A,C1-A); P=[A,B,C1,D1]
                    if (n@(at(u0,0,0)-A)<0 if abs(n[1])<.3*np.linalg.norm(n) else n[1]<0): P=[B,A,D1,C1]; n=-n
                    G.quad('trim',P,n/np.linalg.norm(n),[(u0/2.1,h0+v0),(u0/2.1+.45,h0+v0),(u0/2.1+.45,h1+v1),(u0/2.1,h1+v1)],t)
            for u0,u1 in ((5.4,5.57),):                                    # short kerb return at the corner
                P=[at(u0,q*3.4,-.1),at(u0,q*3.57,-.1),at(u0,q*3.57,.073),at(u0,q*3.4,.073)]; n=np.cross(P[1]-P[0],P[2]-P[0]); n/=np.linalg.norm(n); d=C.on_road(j,0)-P[0]
                if n@d<0: P=[P[1],P[0],P[3],P[2]]; n=-n
                G.quad('trim',P,n,[(0,0),(.1,0),(.1,.1),(0,.1)],STONE*.8); P=[at(u0,q*3.4,.073),at(u1,q*3.4,.073),at(u1,q*3.57,.074),at(u0,q*3.57,.074)]; n=np.cross(P[1]-P[0],P[2]-P[0]); P=P if n[1]>0 else [P[1],P[0],P[3],P[2]]; G.quad('trim',P,UP,[(0,0),(.1,0),(.1,.1),(0,.1)],STONE*.8)
# ---- the quay ----
G.chunk=chunk(770); cq=chart(200,27,5.,lambda x,y:C.quay_at(y,x-100,0),'quay',{}); us=np.linspace(-100,100,41); strip(us,[0,8,9.99,10,16,26],lambda u,a:-.03+(.06 if abs(u)>5.2 else 0),lambda u,a,h:C.quay_at(a,u,h),lambda u,a:'cobble',lambda *a:WHITE*.72,cq.id,-100,0)
hq=C.heading(C._Q); qx=np.array([math.cos(hq),0,math.sin(hq)]); qa=np.array([math.sin(hq),0,-math.cos(hq)])
Q=Wall(G,GL,C.quay_at(0,0),qx,-qa)
for i in range(66):
    x=-100+i*3.03; t=STONE*r.u(.7,.95); Q.rbox('trim',x+.008,x+3.02,-.05,.27+r.u(-.006,.006),.55,t,b=.03,z0=-26.4); Q.f('stone',x,x+3.03,-4,-.05,-25.88,STONE*.8)
back=Wall(G,GL,C.quay_at(26.4,0),-qx,qa)
back.f('stone',-100,100,-4,.2,.02,STONE*.8)
for u in range(-100,101,5):
    if abs(u)>2: p=C.quay_at(24.6,u,.0); tube(G,'metal',p,p+UP*.42,.12,.10,IRON*1.6,10); tube(G,'metal',p+UP*.42,p+UP*.55,.16,.12,IRON*1.6,10,cap=True)
def basis(p,yaw,k=1.): c,s=math.cos(yaw),math.sin(yaw); M=np.eye(4); M[:3,0]=np.array([c,0,-s])*k; M[:3,1]=UP*k; M[:3,2]=np.array([s,0,c])*k; M[:3,3]=p; return M
def prop(n,p,yaw,k=1.,tint=1.,det=0): layout['props'].append([n,*[round(float(q),3) for q in p],round(float(yaw),4),k,round(float(tint),3)]); add_mesh(G,'props',PR[n+'_V'],PR[n+'_N'],PR[n+'_U'],PR[n+'_F'],basis(p,yaw,k),WHITE*tint,det)
def boat(a,u,k,yaw):
    p=C.quay_at(a,u); p[1]=0; M=basis(p,yaw+hq,k); hull=lin(0xd9d6cc)*r.u(.85,1.05); T=lambda v:M[:3,:3]@np.array(v,float)+M[:3,3]; n=14; prof=lambda t:1.25*math.sin(math.pi*min(1,(t*.94+.06)))**.55 if t<1 else 0
    ring=[]
    for i in range(n+1):
        t=i/n; w=1.28*(1-abs(2*t-1.12)**2.6 if abs(2*t-1.12)<1 else 0); z=-4.4+8.8*t; sh=.95+.22*(1-t)**2; ring.append([(0,-.35,z*.92),(w*.62,-.05,z*.95),(w*.95,.45,z*.985),(w,sh,z)])
    for sd in (-1,1):
        for i in range(n):
            for q in range(3):
                P=[T((sd*x,y,z)) for x,y,z in (ring[i][q],ring[i+1][q],ring[i+1][q+1],ring[i][q+1])]; nn=np.cross(P[1]-P[0],P[2]-P[0]); l=np.linalg.norm(nn)
                if l<1e-9: continue
                nn/=l; out=M[:3,:3]@np.array([sd,-.2,0])
                if nn@out<0: P=[P[1],P[0],P[3],P[2]]; nn=-nn
                G.quad('paint',P,nn,[(0,0),(.5,0),(.5,.4),(0,.4)],lin(0x5a2320) if q==0 else hull)
        for i in range(n): a0,b0=ring[i][3],ring[i+1][3]; P=[T((0,a0[1],a0[2])),T((sd*a0[0],a0[1],a0[2])),T((sd*b0[0],b0[1],b0[2])),T((0,b0[1],b0[2]))]; P=P if np.cross(P[1]-P[0],P[2]-P[0])[1]>0 else [P[1],P[0],P[3],P[2]]; G.quad('paint',P,UP,[(0,0),(.5,0),(.5,.5),(0,.5)],lin(0x7a5c40))
    w=Wall(G,GL,T((0,0,.9)),M[:3,0]/k,M[:3,2]/k); w.box('paint',-.62*k,.62*k,.95*k,1.45*k,-2.6*k,0,hull); tube(G,'metal',T((0,.9,-.6)),T((0,10.4,-.6)),.06*k,.045*k,ZINC*1.3,7); tube(G,'fabric',T((0,2.1,-.5)),T((0,2.0,3.1)),.13*k,.09*k,lin(0x27405f),8)
    for a_,b_ in (((0,10.2,-.6),(0,1.1,-4.3)),((0,10.2,-.6),(0,1.0,4.3)),((0,8,-.6),(1.1,1,-.4)),((0,8,-.6),(-1.1,1,-.4))): tube(G,'metal',T(a_),T(b_),.009*k,.009*k,IRON*3,3)
for q in ((34,-22,.9,.3),(35,-11,1.05,.1),(33,17,1,-.2),(37,27,.85,.15),(34,-34,1,-.1),(58,9,1.1,1.2),(120,-40,1.2,.8),(44,40,.95,.2),(36,46,.9,0),(35,-48,1,.1)): boat(*q)
# ---- street furniture ----
def furn(s,u): return C.on_road(s,u,C.pave_h(s,u)),-C.heading(s)
s=-30
while s<760:
    if all(abs(s-j)>=7 for j in J):
        for sd in (-1,1):
            q=s+(0 if sd>0 else 12)
            if any(abs(q-j)<5 for j in J): continue
            p,h=furn(q,sd*5.95); G.chunk=chunk(q); prop('lamp',p,h+math.pi/2,1.13); layout['lamps'].append([round(float(x),3) for x in p]); g=basis(p,h+math.pi/2,1.13)
            for i in range(4):                                             # lit panes just inside the lantern frame
                a0=math.pi/4+i*math.pi/2; a1=a0+math.pi/2; f=lambda a,rr,y:g[:3,:3]@np.array([rr*math.cos(a),y,rr*math.sin(a)])+g[:3,3]; P=[f(a0,.115,3.12),f(a1,.115,3.12),f(a1,.185,3.47),f(a0,.185,3.47)]; n=np.cross(P[1]-P[0],P[2]-P[0]); c=np.mean(P,0)-g[:3,3]; c[1]=0
                if n@c<0: P=[P[1],P[0],P[3],P[2]]; n=-n
                G.quad('fabric',P,n/np.linalg.norm(n),[(0,0),(.1,0),(.1,.2),(0,.2)],np.array([1.,.66,.33]),em=2.6)
    s+=24
s=-40
while s<762:
    for sd in (-1,1):
        q=s+(0 if sd>0 else 5.2)
        if any(abs(q-j)<10 for j in J) or r()<.24 or 440<q<540 or any(abs((x-(-30))%24-(0 if sd>0 else 12))<2.2 for x in (q,)): continue
        p,h=furn(q,sd*6.2); layout['trees'].append([*[round(float(x),3) for x in p],round(r()*6.28,3),round(r.u(.86,1.18),3),round(q,2)]); G.chunk=chunk(q); w=Wall(G,GL,p,np.array([math.cos(-h),0,math.sin(-h)]),np.array([-math.sin(-h),0,math.cos(-h)])*1.)
        w.sy('cobble',.012,-.58,.58,-.58,.58,1,WHITE*.35,det=1)
        for a,b,c,d in ((-.62,.62,-.62,-.56),(-.62,.62,.56,.62),(-.62,-.56,-.56,.56),(.56,.62,-.56,.56)): w.box('trim',a,b,0,.03,c,d,STONE*.7,det=1,under=False)
    s+=11.5
def cards(p,n,rx,ry,rz,size,tile,seed,up=.35,shade=.6,x=np.array([1.,0,0]),z=np.array([0,0,1.])):
    """a clump of photographed twigs"""
    g=np.random.default_rng(seed); tx,ty=tile
    for i in range(n):
        v=g.normal(size=3); v/=np.linalg.norm(v); q=g.random()**.4; c=p+x*v[0]*rx*q+UP*v[1]*ry*q+z*v[2]*rz*q; nn=x*v[0]+UP*(v[1]*.8+up)+z*v[2]; nn/=np.linalg.norm(nn); e=np.cross(nn,g.normal(size=3)); e/=np.linalg.norm(e); f=np.cross(nn,e); sz=size*(.75+.5*g.random()); k=shade+(1-shade)*q
        LF.quad('fabric',[c-e*sz-f*sz,c+e*sz-f*sz,c+e*sz+f*sz,c-e*sz+f*sz],nn,[(tx,ty),(tx+.5,ty),(tx+.5,ty+.5),(tx,ty+.5)],WHITE*k*(.85+.3*g.random()))
TREE=((0,.5),(.5,.5)); FLOW=(0.,0.); HEDGE=(.5,0.)
for i,(p,x,z,W,ck) in enumerate(flowers):
    G.chunk=LF.chunk=ck; w=Wall(G,GL,p-x*W/2,x,z); w.box('paint',0,W,0,.17,-.02,.17,lin(0x7a4630)*r.u(.6,1.2)); cards(p+UP*.24+z*.06,9,W*.42,.09,.10,.17,FLOW,i,x=x,z=z)
for h in layout['shops']:
    if h['sign'] in (0,7,9) and h['L']>6.5: layout['cafes'].append(layout['shops'].index(h))
for ci in layout['cafes']:
    c=layout['shops'][ci]; k=max(2,int((c['L']-1)/1.9))
    for i in range(k):
        s=c['s']+(i-(k-1)/2)*1.9; u=c['sd']*7.35; p,h=furn(s,u); G.chunk=chunk(s); prop('set',p,h+r.u(-.12,.12),1.0,r.u(.8,1.05))
        if i%2==0:                                                        # parasol
            tube(G,'paint',p,p+UP*2.62,.022,.02,lin(0x8a7350),8); cv=lin(r.pick([0xd8ccb2,0xcfc6b4,0x6d3a30])); n=8; R0=1.32
            for a in range(n):
                t0,t1=2*math.pi*a/n+.39,2*math.pi*(a+1)/n+.39; e=lambda t,q,y:p+np.array([math.cos(t)*q,y,math.sin(t)*q]); 
                for (q0,y0),(q1,y1) in (((R0,2.12),(R0*.5,2.36)),((R0*.5,2.36),(0.02,2.58))):
                    P=[e(t1,q0,y0),e(t0,q0,y0),e(t0,q1,y1),e(t1,q1,y1)]; nn=np.cross(P[1]-P[0],P[2]-P[0]); nn/=np.linalg.norm(nn); 
                    if nn[1]<0: P=[P[1],P[0],P[3],P[2]]; nn=-nn
                    G.quad('fabric',P,nn,[(0,0),(1,0),(.7,.6),(.2,.6)],cv); G.quad('fabric',[P[1],P[0],P[3],P[2]],-nn,[(0,0),(1,0),(.7,.6),(.2,.6)],cv*.9)
                P=[e(t1,R0,1.98),e(t0,R0,1.98),e(t0,R0,2.12),e(t1,R0,2.12)]; nn=np.cross(P[1]-P[0],P[2]-P[0]); nn/=np.linalg.norm(nn); G.quad('fabric',P,nn,[(0,0),(1,0),(1,.15),(0,.15)],cv); G.quad('fabric',[P[1],P[0],P[3],P[2]],-nn,[(0,0),(1,0),(1,.15),(0,.15)],cv)
        for q in (-1,1):
            if r()<.72: layout['seats'].append([round(s+q*.60,3),u,0 if q>0 else math.pi,len(layout['seats'])])
for i,h in enumerate(layout['shops']):
    G.chunk=LF.chunk=chunk(h['s']); q=r(); cafe=i in layout['cafes']; near=any(abs(h['s']-j)<7 for j in J)
    if r()<.42:
        for e in (-1,1): p,y=furn(h['s']+e*h['L']*.40,h['sd']*8.02); (prop('plant',p,y+r()*6,r.u(1.0,1.35)) if q<.6 else (prop('planter',p,y+math.pi/2,.8),cards(p+UP*.62,16,.42,.24,.20,.24,HEDGE if q<.8 else FLOW,i*7+e+1,x=np.array([math.sin(-y),0,-math.cos(-y)]),z=np.array([math.cos(-y),0,math.sin(-y)]))))
    if not cafe and not near and r()<.30: p,y=furn(h['s']+r.u(-1.5,1.5),h['sd']*r.u(6.7,7.0)); prop('board',p,y+r.u(-.4,.4)+(math.pi if r()<.5 else 0),.78)
    if not near and r()<.22: p,y=furn(h['s']+r.u(-2,2),h['sd']*5.95); prop('can',p-np.array([.33*math.cos(y),0,0]),y,1.)
for s in range(-44,764,19):                                                 # manholes and drains
    q=s+r.u(-6,6); u=r.pick([-1.7,-.35,.5,1.9,2.6]); G.chunk=chunk(q); prop('manhole',C.on_road(q,u,C.crown(u)-.034),r()*6,1.,.8,det=1)
    for sd in (-1,1):
        p=C.on_road(q,sd*5.18,C.crown(5.18)+.004); h=-C.heading(q); w=Wall(G,GL,p,np.array([math.sin(-h),0,-math.cos(-h)]),np.array([math.cos(-h),0,math.sin(-h)])); w.sy('metal',.002,-.25,.25,-.18,.18,1,IRON*1.3,det=1)
        for i in range(7): w.box('metal',-.23+.07*i,-.19+.07*i,.002,.012,-.17,.17,IRON*3,det=1,under=False)
g=np.random.default_rng(9)                                                  # fallen leaves gather in the gutters and round the trees
for x in layout['trees']:
    for i in range(26):
        a=g.random()*6.28; d=.3+abs(g.normal())*1.5; p=np.array(x[:3])+np.array([math.cos(a)*d,0,math.sin(a)*d]); sc=x[5]+d*math.cos(a)*.0; e=np.array([math.cos(a*3),g.normal()*.12,math.sin(a*3)]); f=np.array([-math.sin(a*3),g.normal()*.12,math.cos(a*3)]); z=.045+.02*g.random(); LF.chunk=chunk(x[5]); t=g.integers(3)
        h_=C.heading(x[5]); rel=np.array([d*math.cos(a),d*math.sin(a)]); ds=rel[0]*math.sin(h_)-rel[1]*math.cos(h_); du=rel[0]*math.cos(h_)+rel[1]*math.sin(h_); uu=(6.2 if (x[0]-C.on_road(x[5],0)[0])*math.cos(h_)+(x[2]-C.on_road(x[5],0)[2])*math.sin(h_)>0 else -6.2)+du; p=C.on_road(x[5]+ds,uu,C.pave_h(x[5]+ds,uu)+.012+.02*g.random())
        LF.quad('fabric',[p-e*z-f*z*1.6,p+e*z-f*z*1.6,p+e*z+f*z*1.6,p-e*z+f*z*1.6],UP,[(.10+.09*t,.70),(.17+.09*t,.70),(.17+.09*t,.82),(.10+.09*t,.82)],np.array([1.5,1.0,.55])*(.5+.5*g.random()),det=1)
# ---- strings of bulbs, bunting, finish ----
def span(s,y,sag,n): a,b=C.on_road(s,-C.FRONT,y),C.on_road(s,C.FRONT,y); return [a+(b-a)*i/n-UP*sag*4*(i/n)*(1-i/n) for i in range(n+1)]
for s in np.arange(604,736,11.):
    G.chunk=chunk(s); p=span(s,6.3,.75,18)
    for i in range(18):
        tube(G,'metal',p[i],p[i+1],.008,.008,IRON,3)
        if i: q=p[i]-UP*.05; tube(G,'metal',p[i],q,.012,.014,IRON,4); layout['glows'].append([*[round(float(x),3) for x in (q-UP*.045)]])
cols=[lin(x) for x in (0xa83d35,0xd9ceb0,0x2a5560,0xc48e36)]
for s in np.arange(196,284,13.):
    if abs(s-240)<8: continue
    G.chunk=chunk(s); p=span(s,6.6,.8,26); dr=np.array([math.sin(C.heading(s)),0,-math.cos(C.heading(s))])
    for i in range(26):
        tube(G,'metal',p[i],p[i+1],.007,.007,IRON*2,3); a=p[i]*.9+p[i+1]*.1; b=p[i]*.1+p[i+1]*.9; m=(a+b)/2-UP*.42+dr*r.u(-.10,.10)
        for d in (1,-1): P=[a,b,m,m] if d<0 else [b,a,m,m]; n=np.cross(P[1]-P[0],P[2]-P[0]); G.quad('fabric',P,n/np.linalg.norm(n),[(0,.4),(.4,.4),(.2,0),(.2,0)],cols[i%4])
p=C.on_road(C.FINISH,0,0); h=C.heading(C.FINISH); G.chunk=chunk(C.FINISH); w=Wall(G,GL,p,np.array([math.cos(h),0,math.sin(h)]),np.array([-math.sin(h),0,math.cos(h)]))
for u in (-5.2,5.2):
    w.cyl('metal',(u,0,0),(u,5.75,0),.06,.055,lin(0x3a4448),10); w.box('trim',u-.28,u+.28,0,.32,-.28,.28,STONE*.9)
for y in (4.55,5.7): w.cyl('metal',(-5.2,y,0),(5.2,y,0),.03,.03,lin(0x3a4448),8)
layout['banner']=dict(o=[float(x) for x in w.p(0,5.12,0)],yaw=-h)
# ---- pack the light atlas ----
AW_,AH=4096,2048; free=[[0,0,AW_,AH]]
def place(w,h):
    best=None
    for i,(x,y,W,H) in enumerate(free):
        if w<=W and h<=H:
            k=(min(W-w,H-h),y)
            if best is None or k<best[0]: best=(k,i)
    if best is None: return None
    x,y,W,H=free.pop(best[1])
    if W-w<H-h: free.extend([[x+w,y,W-w,h],[x,y+h,W,H-h]])
    else: free.extend([[x+w,y,W-w,H],[x,y+h,w,H-h]])
    return x,y
area={}
for c in G.charts: area[c.kind]=area.get(c.kind,0)+(c.pw+4)*(c.ph+4)/AW_/AH
print('atlas share by kind',{k:round(v,3) for k,v in area.items()},'widest',max(c.pw for c in G.charts),'tallest',max(c.ph for c in G.charts),flush=True)
for c in sorted(G.charts,key=lambda c:(-c.ph,-c.pw)):
    q=place(c.pw+4,c.ph+4)
    if q is None: sys.exit(f'atlas full at {c.kind} {c.pw}x{c.ph}')
    c.rect=(q[0]+2,q[1]+2)
used=sum((c.pw+4)*(c.ph+4) for c in G.charts)/AW_/AH
def atlas_uv(a):
    out=np.zeros((len(a['Ch']),4,2),np.float32)
    for c in G.charts:
        m=a['Ch']==c.id
        if m.any(): out[m,:,0]=(c.rect[0]+np.clip(a['Lm'][m,:,0],0,c.w)*c.pw/c.w)/AW_; out[m,:,1]=(c.rect[1]+np.clip(a['Lm'][m,:,1],0,c.h)*c.ph/c.h)/AH
    return out
A=G.arrays(); B=GL.arrays(); D=LF.arrays(); A['A']=atlas_uv(A); B['A']=atlas_uv(B)
np.savez(OUT+'/town.npz',**{'g_'+k:v for k,v in A.items()},**{'w_'+k:v for k,v in B.items()},**{'l_'+k:v for k,v in D.items()})
json.dump([dict(id=c.id,w=c.w,h=c.h,pw=c.pw,ph=c.ph,x=c.rect[0],y=c.rect[1],kind=c.kind,covers=[[round(float(q),3) for q in k] for k in c.covers],o=[float(q) for q in c.at(0,0)],ex=[float(q) for q in (np.array(c.at(1.,0))-c.at(0,0))],ey=[float(q) for q in (np.array(c.at(0,1.))-c.at(0,0))],info={k:(v.tolist() if hasattr(v,'tolist') else v) for k,v in c.info.items()}) for c in G.charts],open(OUT+'/charts.json','w'))
json.dump(layout,open(OUT+'/layout.json','w'))
tri=lambda P:int((np.linalg.norm(P[:,2]-P[:,3],axis=1)>1e-6).sum()+len(P))
print('quads',len(A['P']),'tris',tri(A['P']),'near only',tri(A['P'][A['Det']>0]),'glass',len(B['P']),'leaves',len(D['P']),'charts',len(G.charts),'atlas %.0f%%'%(used*100),{k:len(v) for k,v in layout.items()})
k,n=np.unique(A['La'],return_counts=True); print({LAYERS[a]:int(b) for a,b in zip(k,n)})
