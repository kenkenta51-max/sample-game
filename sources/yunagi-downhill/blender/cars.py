"""Six ordinary vehicles. The sheet metal is lofted from real dimensions (separate body and cabin, cut wheel arches, turned-in sills);
shut lines, lamps, grilles, plates and glass are drawn at about 5 mm a pixel in side, front and rear view."""
import sys, os, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter
OUT=sys.argv[1]; S=1024
T=[dict(n='hatch',L=4.0,W=1.76,belt=.92,wh=[.78,3.24],ws=[1.02,1.86],rw=[3.18,3.86],wr=.315,door=[1.32,2.36,3.1],top=[[0,.66],[.08,.74],[.3,.82],[1.02,.95],[1.86,1.40],[2.35,1.475],[3.18,1.415],[3.86,.96],[3.97,.93],[4,.78]]),
 dict(n='sedan',L=4.7,W=1.82,belt=.95,wh=[.86,3.72],ws=[1.32,2.16],rw=[3.24,4.02],wr=.33,door=[1.62,2.66,3.5],top=[[0,.66],[.08,.75],[.35,.84],[1.32,.98],[2.16,1.39],[2.65,1.45],[3.24,1.39],[4.02,1.04],[4.58,1.03],[4.68,.97],[4.7,.80]]),
 dict(n='small',L=3.45,W=1.60,belt=.93,wh=[.62,2.80],ws=[.86,1.48],rw=[2.52,3.26],wr=.285,door=[1.10,2.16,2.16],top=[[0,.62],[.07,.72],[.25,.82],[.86,.96],[1.48,1.41],[1.95,1.49],[2.52,1.43],[3.26,.96],[3.42,.90],[3.45,.72]]),
 dict(n='suv',L=4.5,W=1.86,belt=1.08,wh=[.86,3.58],ws=[1.22,1.96],rw=[3.86,4.36],wr=.36,door=[1.55,2.58,3.5],top=[[0,.80],[.07,.92],[.3,1.0],[1.22,1.10],[1.96,1.59],[2.5,1.68],[3.86,1.62],[4.36,1.12],[4.47,1.06],[4.5,.86]]),
 dict(n='van',L=5.1,W=1.96,belt=1.18,wh=[.9,4.1],ws=[.86,1.74],rw=[5.0,5.06],wr=.34,door=[1.2,2.2,2.2],van=1,top=[[0,.78],[.07,.92],[.3,1.02],[.86,1.18],[1.74,1.86],[2.2,1.98],[5.0,1.98],[5.06,1.18],[5.08,1.1],[5.1,.9]]),
 dict(n='bus',L=10.6,W=2.5,belt=1.12,wh=[2.4,8.1],ws=[.02,.20],rw=[10.42,10.55],wr=.48,door=[1.0,2.2,5.6],bus=1,top=[[0,1.1],[.02,1.12],[.20,2.98],[.6,3.05],[10.42,3.02],[10.55,1.12],[10.6,1.1]])]
def topf(t):
    p=np.array(t['top']); xs=np.linspace(0,t['L'],1200); y=np.interp(xs,p[:,0],p[:,1]); s=1200/t['L']*(.03 if t.get('bus') else .12); return lambda x:np.interp(x,xs,gaussian_filter(y,s,mode='nearest'))
def make(t):
    L,W,B=t['L'],t['W'],t['belt']; bus,van=t.get('bus',0),t.get('van',0); top=topf(t); H=max(p[1] for p in t['top']); hw=W/2; dk=np.array([p for p in t['top'] if p[0]<=t['ws'][0] or p[0]>=t['rw'][1]]); deck=lambda x:np.interp(x,dk[:,0],dk[:,1]); bow=.02 if bus else .13; V=[];F=[];UVS=[];NM=[]
    rf,rr=(.16,.14) if bus else (.62,.46)
    def plan(x): a=np.clip(1-x/rf,0,1); b=np.clip(1-(L-x)/rr,0,1); return 1-(.05 if bus else .13)*a**2.2-(.05 if bus else .09)*b**2.2
    def side(x,y):
        ysh=B-.13; o=hw*plan(x); lo=np.clip((.50-y)/.30,0,1); o=o-(.012 if bus else .055)*lo**2; o=o-(0 if bus else .018)*np.clip((ysh-y)/.45,0,1)**1.3; o=o-(.0 if bus else .34)*np.clip(y-ysh,0,1)**1.35*(1 if y>ysh else 0)
        if not bus:
            for w in t['wh']: a=math.hypot(x-w,y-t['wr']); o+=.016*math.exp(-((a-t['wr']-.075)/.045)**2)
        return o
    def warp(x,y,z):                    # rounded nose and tail in plan, bumpers standing proud
        k=(z/hw)**2; f=max(0,1-x/.9); r=max(0,1-(L-x)/.8); bump=.0 if bus else .035
        return x+bow*k*f*f-bow*.7*k*r*r+(bump*min(1,max(0,(y-.56)/.10))*max(0,1-x/.35) if x<.35 else 0)-(bump*min(1,max(0,(y-.60)/.10))*max(0,1-(L-x)/.3) if L-x<.3 else 0)
    def grid(P,flip=False):
        n,m=len(P),len(P[0]); A=np.array(P,float)
        for s in (1,-1):
            o=len(V)
            for i in range(n):
                for j in range(m): x,y,z=A[i,j]; V.append((s*z,y,warp(x,y,z)))
            for i in range(n-1):
                for j in range(m-1):
                    a,b,c,d=o+i*m+j,o+i*m+j+1,o+(i+1)*m+j+1,o+(i+1)*m+j; q=(a,b,c,d) if (s>0)!=flip else (d,c,b,a); F.append(q)
    xs=sorted(set(np.round(np.concatenate([np.array([0,.03,.08,.16,.28,.42]),L-np.array([0,.03,.08,.16,.28,.42]),np.linspace(.6,L-.6,int(L/.17))]+[w+np.array([-1,-.8,-.55,-.28,0,.28,.55,.8,1])*(t['wr']+.09) for w in t['wh']]),3))); xs=[x for x in xs if 0<=x<=L]
    P=[]
    for x in xs:
        yb=(.30 if bus else .20)+(.0 if bus else .06*max(0,1-x/.7)+.09*max(0,1-(L-x)/.6)); yt=deck(x) if not bus else 1.12; r=.05 if not bus else .02; ye=yt-r-.02; ring=[(yb,side(x,yb)-.10),(yb+.012,side(x,yb)-.02)]
        for y in np.concatenate([np.linspace(yb+.035,B-.17,7),[B-.137,B-.123]]) if ye>B-.10 else np.linspace(yb+.035,ye-.01,9): ring.append((y,side(x,y)))
        we=side(x,ye); ring.append((ye,we))
        for a in (.35,.75,1.15,1.5): ring.append((ye+r*math.sin(a),we-r*(1-math.cos(a))))
        for q in (.82,.55,.28,0): ring.append((yt-.02*(1-(1-q)**1.5)+.004,(we-r)*q))
        P.append([(x,y,z) for y,z in ring])
    grid(P); grid([P[0],[(0,p[1],p[2]*.66) for p in P[0]],[(0,p[1],p[2]*.33) for p in P[0]],[(0,p[1],0) for p in P[0]]],True); grid([P[-1],[(L,p[1],p[2]*.66) for p in P[-1]],[(L,p[1],p[2]*.33) for p in P[-1]],[(L,p[1],0) for p in P[-1]]]); nb=len(F)
    # cabin
    tb=.0 if bus else .10 if van else .33; ol=[]
    for z in (0,.3,.6,.84): ol.append((0,z,0))
    ol+=[(0,.955,.012),(0,.99,.045),(0,1,.10)]; ns=26 if bus else 16
    for i in range(1,ns): ol.append((i/ns,1,None))
    ol+=[(1,1,-.10),(1,.99,-.045),(1,.955,-.012)]+[(1,z,0) for z in (.84,.6,.3,0)]; wb=lambda x:side(min(max(x,.02),L-.02),B)-.012; ya=lambda x:(deck(x) if not bus else 1.12)-.035
    vs=[0,.25,.5,.75,.9,1.]; P=[]
    for k,v in enumerate(vs+[1.01,1.02,1.03,1.04,1.05,1.06]):
        ro=[]; u=min(v,1.)
        for fx,fz,off in ol:
            x0=t['ws'][0]+(t['ws'][1]-t['ws'][0])*u; x1=t['rw'][1]+(t['rw'][0]-t['rw'][1])*u; x=x0+(x1-x0)*fx+(off or 0); z=fz; bw=(.02 if bus else .10)*(z*z)*((fx<.02)*1.-(fx>.98)*.6); xb=t['ws'][0]+(t['rw'][1]-t['ws'][0])*fx; h1=top(x0+(x1-x0)*fx); r=.07
            yy=ya(xb)+(h1-r-ya(xb))*u; ww=wb(xb)-tb*max(0,yy-B)-(.0 if bus or van else .10*max(0,fx-.55)*u); q=k-5
            if q>0:
                a=[0,.4,.8,1.2,1.5708][min(q,4)]; ins=r*1.25*(1-math.cos(a)); hh=h1-r+r*math.sin(a); s=1 if q<5 else (.6 if q==5 else 0); cx=(x0+x1)/2; e=ins if fx<.02 else -ins if fx>.98 else ins*(1-2*fx); xx=x+bw+e; ro.append((xx,min(hh,top(xx)+.0) if q<5 else top(xx)+.008*(q-4),(ww*fz-ins*min(1,fz*1.02))*s)); continue
            ro.append((x+bw,yy,ww*z))
        P.append(ro)
    grid(P,True)
    # mirrors, floor pan
    def blob(cx,cy,cz,a,b,c,sq=3.):
        o=len(V); n,m=8,12
        for i in range(n+1):
            for j in range(m): p=math.pi*(i/n-.5); q=2*math.pi*j/m; f=lambda v:math.copysign(abs(v)**(2/sq),v); V.append((cx+a*f(math.cos(p))*f(math.cos(q)),cy+b*f(math.sin(p)),cz+c*f(math.cos(p))*f(math.sin(q))))
        for i in range(n):
            for j in range(m): F.append((o+i*m+j,o+(i+1)*m+j,o+(i+1)*m+(j+1)%m,o+i*m+(j+1)%m))
    mk=len(F)
    for s in (-1,1):
        if bus: blob(s*(hw+.13),2.35,-.10,.06,.20,.09); blob(s*(hw+.05),2.62,-.02,.10,.02,.02)
        else: blob(s*(hw+.075),B+.10,t['ws'][0]+.42,.10,.068,.055); blob(s*(hw-.02),B+.05,t['ws'][0]+.43,.08,.015,.03)
    pan=len(F)
    def box(x0,x1,y0,y1,z0,z1):
        o=len(V); V.extend([(x,y,z) for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)]); F.extend([(o,o+1,o+3,o+2),(o+4,o+6,o+7,o+5),(o,o+4,o+5,o+1),(o+2,o+3,o+7,o+6),(o,o+2,o+6,o+4),(o+1,o+5,o+7,o+3)])
    box(-hw+.30,hw-.30,.17,.60,.22,L-.22); box(-hw+.30,hw-.30,.55,B-.10,t['ws'][0]+.1,t['wh'][1]+t['wr']+.1); box(-hw+.10,hw-.10,.22,.30,t['wh'][0]+t['wr']+.09,t['wh'][1]-t['wr']-.09)
    V=np.array(V); F=np.array(F); fn=np.cross(V[F[:,2]]-V[F[:,0]],V[F[:,3]]-V[F[:,1]]); ar=np.linalg.norm(fn,axis=1); ok=ar>1e-7; F=F[ok]; fn=fn[ok]; lab=np.zeros(len(ok),int); lab[mk:pan]=1; lab[pan:]=2; lab=lab[ok]; key=np.round(V*2e3).astype(np.int64); _,inv=np.unique(key,axis=0,return_inverse=True); inv=inv.ravel(); N=np.zeros((inv.max()+1,3))
    for k in range(4): np.add.at(N,inv[F[:,k]],fn)
    N=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9); N=N[inv]; fu=fn/np.linalg.norm(fn,axis=1,keepdims=True); FN=N[F]; flat=(np.einsum('ijk,ik->ij',FN,fu)<.55)|(lab[:,None]==2); FN[flat]=np.repeat(fu[:,None],4,1)[flat]
    P=V[F]; ht=H; U=np.zeros((len(F),4,2)); ch=np.full(len(F),3); ax=np.abs(fu); zc=P[...,2].mean(1); front=(-fu[:,2]>.45)&(zc<L*.55)&(ax[:,0]<.72); rear=(fu[:,2]>.40)&(zc>L*.45)&(ax[:,0]<.72); sd=(ax[:,0]>.45)&~front&~rear; ch[sd]=0; ch[front]=1; ch[rear]=2; ch[lab>0]=3+lab[lab>0]
    U[ch==0]=np.stack([P[ch==0][...,2]/L,.5+.5*P[ch==0][...,1]/ht],-1); U[ch==1]=np.stack([.25-P[ch==1][...,0]/(W+.1)*.5,.5*P[ch==1][...,1]/ht],-1); U[ch==2]=np.stack([.75+P[ch==2][...,0]/(W+.1)*.5,.5*P[ch==2][...,1]/ht],-1); U[ch==3]=(-1,-1); U[ch==4]=(-2,-2); U[ch==5]=(-3,-3); P=P.copy(); P[...,2]-=L/2
    return P.astype(np.float32),FN.astype(np.float32),U.astype(np.float32),dict(H=ht,top=top,wb=wb,tb=tb)
sm=lambda d,px:np.clip(.5-d/px,0,1)
def bx(x,y,cx,cy,w,h,r): qx=np.abs(x-cx)-w+r; qy=np.abs(y-cy)-h+r; return np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r
def noise(s,seed): g=np.random.default_rng(seed).normal(size=(S,S)); f=gaussian_filter(g,s,mode='wrap'); return f/f.std()
def draw(t,g):
    """RGB colour with alpha = how much body paint shows; second sheet: glass, roughness, lamp (headlamp .5, tail lamp 1)"""
    L,W,B=t['L'],t['W'],t['belt']; bus,van=t.get('bus',0),t.get('van',0); H=g['H']; C=np.full((S,S,3),.9); A=np.ones((S,S)); G=np.zeros((S,S)); R=np.full((S,S),.34); E=np.zeros((S,S)); v,u=np.mgrid[0:S,0:S]; u=(u+.5)/S; v=1-(v+.5)/S
    def put(m,c,rough=None,paint=0.):
        nonlocal C,A,R
        C=C*(1-m[...,None])+np.asarray(c)*m[...,None]; A=A*(1-m)+paint*m
        if rough is not None: R=R*(1-m)+rough*m
    def shade(m,k): nonlocal C; C=C*(1-m[...,None]*(1-k))
    def glass(m,x,y):
        nonlocal G,R
        put(m,(.010,.012,.013),.04); G=np.maximum(G,m)
    sd=v>.5; fr=(v<=.5)&(u<.5); re=(v<=.5)&(u>=.5); px=L/S; x=u*L; y=(v-.5)*2*H; tp=g['top'](x)
    # --- side ---
    if bus:
        put(sm(y-2.62,.01)*sm(1.0-y,.01)*sd,(.80,.77,.69),.35); win=np.maximum(np.maximum(1.16-y,y-2.50),np.maximum(.42-x,x-10.3)); p=np.abs((x-.55)/1.42%1-.5)*1.42; w=np.maximum(win,.05-(.71-p)); put(sm(win-.02,px)*sd,(.02,.02,.02),.4); glass(sm(w,px)*sd,x,y); put(sm(np.abs(y-2.18)-.012,px)*sm(w,px)*sd,(.02,.02,.02),.5)
        for a in (1.0,5.0): d=bx(x,y,a+.6,1.42,.62,1.12,.04); put(sm(d-.03,px)*sd,(.03,.03,.03),.5); glass(sm(np.maximum(d+.03,.03-np.abs(x-a-.6)),px)*sd,x,y)
        for a in np.arange(.5,10.4,1.42): shade(sm(np.abs(x-a)-.004,px)*sm(y-1.05,.01)*sd,.35)
        shade(sm(np.abs(y-1.02)-.006,px)*sd,.4); shade(sm(np.abs(y-.62)-.004,px)*sd,.5)
    else:
        a0,a1=t['ws']; r0,r1=t['rw']; h1=H-.05; fr_l=a0+(a1-a0)*np.clip((y-B)/(g['top'](a1)-B),0,1.2)+.10; rx=(2.12 if van else r1-(r1-r0)*np.clip((y-B)/(g['top'](r0)-B),0,1.2)-.13); w=np.maximum(np.maximum(B+.035-y,y-tp+.085),np.maximum(fr_l-x,x-rx)); w=w+0; pil=np.minimum(np.abs(x-t['door'][1]),np.abs(x-t['door'][2]) if t['door'][2]!=t['door'][1] else 9)-.032
        w=gaussian_filter(w,5); put(sm(w-.020,px)*sd,(.016,.016,.016),.45); glass(sm(np.maximum(w,-pil),px)*sd,x,y); put(sm(np.abs(y-B-.022)-.008,px)*sm(np.maximum(fr_l-.05-x,x-rx-.05),px)*sd,(.55,.55,.55),.2)
        for s in np.arange(a0+.9,min(r1,2.3 if van else 9)-.5,.98): q=np.minimum(bx(x,y,s,B+.10,.21,.22,.08),bx(x,y,s,B+.37,.10,.07,.04)); C+=(sm(q,.02)*G*sd)[...,None]*np.array([.012,.012,.011])
        dy=sm(.30-y,px)*sm(y-B-.02,px); 
        for d in (np.abs(x-t['door'][0]-.10*np.clip((.62-y)/.3,0,1)),np.abs(x-t['door'][1]),np.abs(x-t['door'][2]+.25*np.clip((.66-y)/.28,0,1)**1.5)): shade(sm(d-.0035,px)*dy*sd,.10); C+=(sm(np.abs(d-.010)-.004,px)*dy*sd)[...,None]*.10
        shade(sm(np.abs(y-.305)-.0035,px)*sm(np.maximum(t['door'][0]-x,x-t['door'][2]+.2),px)*sd,.15)
        for d in ([t['door'][1]-.16,t['door'][2]-.16] if t['door'][1]!=t['door'][2] else [t['door'][1]-.16]): q=bx(x,y,d,B-.115,.085,.014,.012); shade(sm(bx(x,y,d-.01,B-.118,.075,.026,.02),px*3)*sd,.6); put(sm(q,px)*sd,(1.,1.,1.),.3,1.); shade(sm(np.abs(y-B+.127)-.003,px)*sm(np.abs(x-d)-.08,px)*sd,.4)
        q=np.hypot(x-r1+.18,y-B+.13)-.075; shade(sm(np.abs(q)-.0025,px)*sd,.3)
        shade(sm(np.abs(x-t['ws'][0]-.04-.0*y)-.0035,px)*sm(B-.10-y,px)*sm(y-B-.02,px)*sd*.0,.3); q=np.maximum(np.abs(y-(B-.02+(x-a0)*.10))-.0035,np.maximum(.42-x,x-a0-.02)); shade(sm(q,px)*sd,.2)
        put(sm(bx(x,y,(t['door'][0]+t['door'][2])/2,.40,(t['door'][2]-t['door'][0])/2+.06,.022,.015),px)*sd*(1 if t['n'] in('suv','van','small') else 0),(.02,.02,.02),.7); put(sm(y-.262,px)*sd,(.016,.016,.016),.85)
        if t['n']=='suv': 
            for k in t['wh']: q=np.hypot(x-k,y-t['wr'])-t['wr']-.115; put(sm(q,px)*sd,(.018,.018,.018),.8)
        for k in (x,L-x): put(sm(np.maximum(y-.40,k-.62),px)*sd,(.018,.018,.018),.8) if t['n']!='sedan' else None
    for k in t['wh']: a=np.hypot(x-k,y-t['wr']); shade(np.exp(-np.maximum(a-t['wr']-.055,0)/.035)*.7*sd,.2)
    # --- ends ---
    hb=B-.27 if not bus else .80; zN=W/2
    for m,sg in ((fr,1),(re,-1)):
        z=((u-.25) if sg>0 else (u-.75))*(W+.1)/.5; Y=v*2*H; p2=(W+.1)/S*2; az=np.abs(z); ed=lambda y_:np.where(y_>B,g['wb'](L/2)-g['tb']*np.maximum(y_-B,0),zN)
        if sg>0:
            f0,f1=B+.03,(H-.13 if not bus else 2.44); w=np.maximum(np.maximum(f0-Y,Y-f1),az-ed(Y)+(.10 if not bus else .12)); w=gaussian_filter(w,3); put(sm(w-.018,p2)*m,(.014,.014,.014),.4); glass(sm(w,p2)*m,z,Y); q=np.minimum(np.abs(Y-(f0+.03+.11*np.clip((z+.55)/.7,0,1)))-.008+1e3*((z<-.6)|(z>.12)),np.abs(Y-(f0+.03+.11*np.clip((z-.10)/.6,0,1)))-.008+1e3*((z<.08)|(z>.72))); put(sm(q,p2)*m,(.008,.008,.008),.6); put(sm(bx(z,Y,0,f1-.05,.10,.028,.02),p2)*m,(.02,.02,.02),.5)
        else: f0,f1=(B+.10 if not van else B+.12),(H-.17 if not bus else 2.3); w=np.maximum(np.maximum(f0-Y,Y-f1),az-ed(Y)+(.19 if not bus else .35)); w=gaussian_filter(w,4); w=np.maximum(w,.03-az) if van else w; put(sm(w-.02,p2)*m,(.014,.014,.014),.4); glass(sm(w,p2)*m,z,Y); G_=sm(np.minimum.reduce([np.abs((Y-f0)%.05-.025)-.0012]),p2)*sm(w+.04,p2)*m; C+=G_[...,None]*.02
        if sg>0:
            for s in (-1,1):
                Z=z*s; q=np.maximum(bx(Z,Y,zN-.27,hb+.01,.215,.068,.05),-(Y-hb+.075)-.0+(Z-zN+.42)*.12); put(sm(q-.010,p2)*m,(.012,.012,.012),.4); base=sm(q,p2)*m; put(base,(.10,.105,.11),.08); d1=np.hypot(Z-zN+.31,(Y-hb-.008)); d2=np.hypot(Z-zN+.17,(Y-hb-.008)); ring=sm(d1-.050,p2)*base; put(ring,(.42,.42,.43),.12); put(sm(d1-.040,p2)*base,(.06,.065,.07),.03); put(sm(np.hypot(Z-zN+.318,Y-hb-.018)-.012,p2*2)*base,(.85,.85,.85),.05); put(sm(d2-.036,p2)*base,(.34,.35,.36),.15); put(sm(d2-.026,p2)*base,(.09,.09,.10),.05); put(sm(np.abs(Y-hb-.055)-.006,p2)*base,(.75,.75,.72),.2); E=np.maximum(E,.5*(sm(d1-.034,.02)*base+.8*sm(np.abs(Y-hb-.055)-.006,p2)*base))
            q=bx(z,Y,0,hb-.0,zN-.58,.062,.03); put(sm(q-.008,p2)*m,(.38,.38,.38),.25); put(sm(q,p2)*m,(.010,.010,.010),.7); bars=sm(np.abs((Y-hb)%.026-.013)-.0045,p2)*sm(q+.006,p2)*m; put(bars,(.055,.055,.055),.35); put(sm(np.hypot(z,Y-hb)-.052,p2)*m,(.55,.55,.55),.2); put(sm(np.abs(np.hypot(z,Y-hb)-.034)-.006,p2)*m,(.06,.07,.09),.3)
            q=bx(z,Y,0,.345,zN-.42,.070,.04); put(sm(q,p2)*m,(.010,.010,.010),.85); hx=sm(np.minimum(np.abs((Y+z)%.05-.025),np.abs((Y-z)%.05-.025))-.004,p2)*sm(q+.008,p2)*m; put(hx,(.04,.04,.04),.6)
            for s in (-1,1): q=bx(z*s,Y,zN-.24,.36,.085,.05,.03); put(sm(q-.012,p2)*m,(.014,.014,.014),.7); put(sm(np.hypot(z*s-zN+.24,Y-.36)-.033,p2)*m,(.35,.35,.36),.1)
            shade(sm(np.abs(Y-.565-.02*(az/zN)**2)-.0035,p2)*m,.15); py=.485
        else:
            for s in (-1,1):
                Z=z*s; vt=van or t['n'] in('hatch','small'); q=bx(Z,Y,zN-(.10 if vt else .20),hb+(.16 if vt else .10),.085 if vt else .20,.17 if vt else .075,.04); put(sm(q-.009,p2)*m,(.012,.012,.012),.4); base=sm(q,p2)*m; put(base,(.22,.008,.007),.08); d=bx(Z,Y,zN-(.10 if vt else .20),hb+(.16 if vt else .10),.055 if vt else .16,.13 if vt else .045,.03); put(sm(np.abs(d)-.010,p2)*base,(.42,.02,.015),.1); wh=bx(Z,Y,zN-(.10 if vt else .26),hb+(.08 if vt else .085),.05,.022,.01); put(sm(wh,p2)*base,(.50,.48,.46),.1); E=np.maximum(E,base*np.clip(sm(np.abs(d)-.012,.012)+.25,0,1)); put(sm(bx(Z,Y,zN-.24,.38,.09,.022,.01),p2)*m,(.30,.01,.01),.2)
            tg=np.maximum(np.abs(bx(z,Y,0,(B+.62)/2+.02,zN-.30,(B-.62)/2+.02,.06))-.0035,Y-B-.04); shade(sm(tg,p2)*m,.12); shade(sm(np.abs(Y-.60)-.0035,p2)*m,.15); put(sm(bx(z,Y,0,.33,zN-.24,.06,.03),p2)*m,(.014,.014,.014),.8); py=hb+.05 if not bus else .75; q=bx(z,Y,0,py+.10,.12,.016,.01); put(sm(q,p2)*m,(.5,.5,.5),.25)
        put(sm(Y-.262,p2)*m,(.014,.014,.014),.85); q=bx(z,Y,0,py,.262,.060,.012); put(sm(q-.008,p2)*m,(.02,.02,.02),.6); put(sm(q,p2)*m,(.70,.69,.64),.4); put(sm(bx(z,Y,-.243,py,.019,.056,.006),p2)*m,(.03,.08,.32),.4); im=Image.new('L',(520,120)); ImageDraw.Draw(im).text((280,58),dict(hatch='YN 482 KD',sedan='AB 731 PT',small='CK 209 LM',suv='RT 655 HV',van='LG 318 BE',bus='TC 027 ND')[t['n']],255,ImageFont.truetype('Carlito-Bold.ttf',96),anchor='mm'); a=np.asarray(im)/255.; X_=np.clip(((z*sg*1.+.26)/.52*520).astype(int),0,519) if sg>0 else np.clip(((z+.26)/.52*520).astype(int),0,519); Y_=np.clip(((py+.06-Y)/.12*120).astype(int),0,119); put(a[Y_,X_]*sm(q,p2)*m,(.02,.02,.025),.4)
        if bus and sg>0:
            q=bx(z,Y,0,2.70,.82,.14,.02); put(sm(q-.02,p2)*m,(.02,.02,.02),.4); put(sm(q,p2)*m,(.008,.008,.008),.2); im=Image.new('L',(164*4,28*4)); ImageDraw.Draw(im).text((82*4,14*4),'14  HARBOUR',255,ImageFont.truetype('DejaVuSans-Bold.ttf',78),anchor='mm'); a=np.asarray(im.resize((82,14),Image.BOX))/255.>.45; X_=((z+.82)/1.64*82); Y_=((2.84-Y)/.28*14); on=a[np.clip(Y_.astype(int),0,13),np.clip(X_.astype(int),0,81)]*(q<0)*(np.hypot(X_%1-.5,Y_%1-.5)<.42)*m; put(on.astype(float),(1.,.42,.05),.5); E=np.maximum(E,on*.25)
    # road dirt and film
    Yy=np.where(sd,y,v*2*H); d=np.clip((.62-Yy)/.45,0,1)**1.6*np.clip(.8+.10*noise(3,1)+.10*noise(45,2),0,1.2)*.30+np.clip(.02+.015*noise(18,3),0,.05); d*=(1-.75*G); C=C*(1-.55*d[...,None])+np.array([.16,.135,.105])*(d*.5*(1-A))[...,None]; R=np.clip(R+d*.7+.006*noise(6,6)*(1-G),.03,1)
    return C,A,G,R,E
toS=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-9,None)**(1/2.4)-.055)
def wheel():
    """tyre with a rounded shoulder, a rim lip and ten thin spokes in front of a brake disc; radius 1, axle along +x outside"""
    P=[];Nn=[];K=[]
    def quad(a,b,c,d,k): q=np.array([a,b,c,d],float); n=np.cross(q[2]-q[0],q[3]-q[1]); n/=np.linalg.norm(n)+1e-9; P.append(q); Nn.append(np.repeat(n[None],4,0)); K.append(k)
    def lathe(pr,n,k):
        for i in range(n):
            a,b=2*math.pi*i/n,2*math.pi*(i+1)/n
            for (r0,x0),(r1,x1) in zip(pr[:-1],pr[1:]):
                f=lambda r,x,t:(x,r*math.sin(t),r*math.cos(t)); q=np.array([f(r0,x0,a),f(r0,x0,b),f(r1,x1,b),f(r1,x1,a)]); nr=np.array([(r1-r0),-(x1-x0)]); nr=np.array([x1-x0,r1-r0]); g=lambda t:np.array([-(r1-r0),(x1-x0)*math.sin(t),(x1-x0)*math.cos(t)]); na,nb=g(a),g(b); s=1/(np.linalg.norm(na)+1e-9); N=np.array([na,nb,nb,na])*s; fn=np.cross(q[2]-q[0],q[3]-q[1])
                if fn@N.sum(0)<0: q=q[::-1]; N=N[::-1]
                P.append(q); Nn.append(N); K.append(k)
    lathe([(.70,.105),(.74,.125),(.86,.135),(.95,.118),(.99,.085),(1.,.03)],30,(.022,.022,.023,.9)); lathe([(1.,.03),(1.,-.09),(.93,-.12)],30,(.018,.018,.018,.95)); lathe([(.655,.03),(.66,.095),(.69,.105),(.705,.098)],30,(.30,.30,.31,.3)); lathe([(.0,.0),(.60,.0),(.66,.03)],30,(.012,.012,.012,.9)); lathe([(.14,.022),(.46,.022),(.46,.0)],24,(.16,.15,.14,.45)); lathe([(0.,.098),(.10,.095),(.13,.075),(.135,.03)],16,(.26,.26,.27,.3))
    for i in range(5):
        for o in (-.155,.155):
            t=2*math.pi*i/5; c,s=math.cos(t),math.sin(t); R=lambda r,w,x:(x,r*s+w*c,r*c-w*s); w0,w1=.030,.040; a=[R(.11,o*.35-w0,.082),R(.11,o*.35+w0,.082),R(.675,o+w1,.090),R(.675,o-w1,.090)]; b=[tuple(np.array(p)-[.05,0,0]) for p in a]; k=(.27,.27,.28,.3); q=np.array(a); f=np.cross(q[2]-q[0],q[3]-q[1])[0]; a=a if f>0 else a[::-1]; b=b if f>0 else b[::-1]; quad(*a,k)
            for m in range(4): p,q_=a[m],a[(m+1)%4]; quad(p,b[m],b[(m+1)%4],q_,(.22,.22,.225,.4))
    return np.array(P,np.float32),np.array(Nn,np.float32),np.array(K,np.float32)
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); D={}
    for i,t in enumerate(T):
        P,N,U,g=make(t); D[f'P{i}'],D[f'N{i}'],D[f'U{i}']=P,N,U; C,A,G,R,E=draw(t,g); Image.fromarray((np.clip(toS(C),0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/car{i}.jpg',quality=88,subsampling=0); Image.fromarray((A*255).astype(np.uint8)).save(f'{OUT}/car{i}_a.jpg',quality=88); Image.fromarray((np.dstack([G,R,E]).clip(0,1)*255).astype(np.uint8)).save(f'{OUT}/car{i}_m.jpg',quality=88,subsampling=0); hole=np.zeros((S,S)); v,u=np.mgrid[0:S,0:S]; x=(u+.5)/S*t['L']; y=(1-(v+.5)/S-.5)*2*g['H']; hole=np.maximum.reduce([sm(np.hypot(x-k,y-t['wr'])-t['wr']-.052,t['L']/S) for k in t['wh']])*(v<S/2); Image.fromarray(255-(hole*255).astype(np.uint8)).save(f'{OUT}/car{i}_h.png'); print(t['n'],len(P),'quads',P.reshape(-1,3).min(0).round(2),P.reshape(-1,3).max(0).round(2),flush=True)
    D['WP'],D['WN'],D['WK']=wheel(); print('wheel',len(D['WP'])); np.savez(OUT+'/cars.npz',**D); json.dump([{k:t[k] for k in('n','L','W','wh','wr')} for t in T],open(OUT+'/cars.json','w'))
