"""Six ordinary vehicles. Each body is written as one smooth solid (crowned panels meeting in rounded edges, wheel wells cut out),
turned into a fine surface, then thinned to a light mesh. What the light mesh loses - shut lines, handles, trims, lamp housings,
badges, dirt - is measured on the fine surface and kept in side, top, front and rear pictures: colour, material, surface relief.
usage: cars.py <out> [type numbers]        x runs from nose to tail, y up, z to the side"""
import sys, os, json, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter, distance_transform_edt
from scipy.interpolate import PchipInterpolator as Pch
S=1024; FT='/usr/share/fonts/truetype/'
T=[dict(n='hatch',L=4.0,W=1.76,belt=.92,wh=[.78,3.24],ws=[1.02,1.90],rw=[3.30,3.90],wr=.315,door=[1.36,2.40,3.16],nose=.68,hood=[[0,.70],[.25,.80],[.6,.885],[1.05,.96],[1.4,.99]],tail=[[3.4,1.0],[4,.98]],roof=[[1.5,1.40],[1.9,1.455],[2.4,1.48],[3.0,1.455],[3.5,1.40]],plate='YN 482 KD'),
 dict(n='sedan',L=4.7,W=1.82,belt=.95,wh=[.86,3.72],ws=[1.30,2.16],rw=[3.12,3.98],wr=.33,door=[1.66,2.70,3.52],nose=.70,hood=[[0,.71],[.3,.83],[.8,.925],[1.35,.99],[1.7,1.01]],tail=[[3.6,1.07],[4.2,1.075],[4.6,1.06],[4.7,1.04]],roof=[[1.7,1.36],[2.16,1.43],[2.6,1.455],[3.1,1.43],[3.6,1.34]],plate='AB 731 PT'),
 dict(n='small',L=3.45,W=1.60,belt=.93,wh=[.62,2.80],ws=[.86,1.50],rw=[2.62,3.30],wr=.285,door=[1.12,2.20,2.20],nose=.66,hood=[[0,.70],[.2,.82],[.5,.90],[.9,.97],[1.2,1.0]],tail=[[2.9,1.0],[3.45,.97]],roof=[[1.2,1.43],[1.5,1.47],[1.95,1.495],[2.5,1.47],[2.9,1.40]],plate='CK 209 LM'),
 dict(n='suv',L=4.5,W=1.86,belt=1.08,wh=[.86,3.58],ws=[1.22,1.98],rw=[3.86,4.36],wr=.36,door=[1.58,2.62,3.52],nose=.82,hood=[[0,.88],[.25,.99],[.7,1.06],[1.25,1.13],[1.6,1.15]],tail=[[3.9,1.15],[4.5,1.12]],roof=[[1.6,1.60],[1.98,1.655],[2.6,1.68],[3.5,1.65],[4.2,1.59]],plate='RT 655 HV'),
 dict(n='van',L=5.1,W=1.96,belt=1.18,wh=[.9,4.1],ws=[.80,1.72],rw=[5.0,5.07],wr=.34,door=[1.18,2.22,2.22],van=1,nose=.84,hood=[[0,.90],[.2,1.02],[.5,1.12],[.9,1.23],[1.2,1.26]],tail=[[4.0,1.2],[5.1,1.2]],roof=[[1.3,1.90],[1.72,1.96],[2.4,1.985],[4.2,1.985],[5.1,1.96]],plate='LG 318 BE'),
 dict(n='bus',L=10.6,W=2.5,belt=1.12,wh=[2.4,8.1],ws=[.06,.22],rw=[10.45,10.54],wr=.48,door=[1.0,2.2,5.6],bus=1,nose=1.0,hood=[[0,1.12],[10.6,1.12]],tail=[[0,1.12],[10.6,1.12]],roof=[[0,2.98],[.5,3.05],[10,3.04],[10.6,2.99]],plate='TC 027 ND')]
C01=lambda x:np.clip(x,0,1)
def smax(a,b,r): h=np.maximum(r-np.abs(a-b),0)/r; return np.maximum(a,b)+h*h*r*.25
def smin(a,b,r): return -smax(-a,-b,r)
sstep=lambda a,b,x:(lambda t:t*t*(3-2*t))(C01((x-a)/(b-a)))
splus=lambda x,k:k*np.logaddexp(0,x/k)
class Shape:
    def __init__(s,t):
        s.t=t; f=lambda q:Pch(*np.array(q,float).T,extrapolate=True); s.hood=f(t['hood']); s.tail=f(t['tail']); s.roof=f(t['roof']); s.bus,s.van=t.get('bus',0),t.get('van',0); s.H=float(max(p[1] for p in t['roof'])); s.hw=t['W']/2; s.ra=t['wr']+(.055 if not s.bus else .07)
    def deck(s,x): t=s.t; m=sstep(t['ws'][0]+.3,t['rw'][1]-.4,x); return s.hood(np.minimum(x,t['hood'][-1][0]))*(1-m)+s.tail(np.maximum(x,t['tail'][0][0]))*m
    def ysh(s,x): return s.t['belt']-.135+.035*(x/s.t['L']-.5)
    def side(s,x,y):
        t=s.t; L=t['L']
        if s.bus: return s.hw-.012*C01((.55-y)/.25)**2-.035*C01(1-x/.5)**2-.030*C01(1-(L-x)/.5)**2-.018*splus(y-1.2,.05)
        w=s.hw-.075*C01(1-x/1.0)**2-.060*C01(1-(L-x)/.9)**2-.055*C01((.50-y)/.30)**2; ys=s.ysh(x)
        w=w-(.38 if not s.van else .10)*splus(y-ys,.012)-.05*splus(ys-.02-y,.02)*C01((y-.42)/.1)-.013*np.exp(-((y-(.50 if not s.van else .60))/.075)**2)*sstep(.9,1.3,x)*(1-sstep(L-1.1,L-.7,x))
        for k in t['wh']: a=np.hypot(x-k,(y-t['wr'])); w=w+.022*np.exp(-(np.maximum(a-s.ra-.012,0)/.055)**2)*(y>-.1)
        return w
    def xf(s,y,z):
        k=(z/s.hw)
        if s.bus: return .05*k**2+.10*k**8+.05*C01((y-1.1)/1.9)**1.4
        n=s.t['nose']; return .11*k**2+.21*np.abs(k)**5+.045*C01((.36-y)/.16)**2+(.16 if not s.van else .10)*C01((y-n+.12)/.3)**1.7+.018*sstep(.56,.62,y)
    def xr(s,y,z):
        k=z/s.hw; L=s.t['L']
        if s.bus: return L-.04*k**2-.09*k**8-.03*C01((y-1.1)/1.9)
        b=s.t['belt']; return L-.08*k**2-.15*np.abs(k)**6-.06*C01((.40-y)/.2)**2-.028*sstep(.58,.64,y)-(.10 if s.t['n']=='sedan' else .05 if not s.van else 0.)*C01((y-.72)/.35)**1.5
    def wsx(s,y,z): t=s.t; a,b=t['ws']; y0,y1=float(s.hood(a)),float(s.roof(b)); u=(y-y0)/(y1-y0); return a+(b-a)*(u+.10*u*(u-1))+(.17 if not s.bus else .05)*(z/s.hw)**2*(1.15-.25*u)
    def rwx(s,y,z): t=s.t; a,b=t['rw']; y0,y1=float(s.deck(np.array(b))),float(s.roof(a)); u=(y-y0)/(y1-y0); return b+(a-b)*(u-.10*u*(u-1)*(1 if not s.van else 0))-(.12 if not(s.bus or s.van) else .04)*(z/s.hw)**2
    def cab(s,x,y):
        t=s.t; B=t['belt']; h=y-B
        if s.bus: return s.side(x,y)
        if s.van: return s.side(x,np.full_like(y,B))-.012-.055*h-.10*np.maximum(h-.25,0)**2
        return s.side(x,np.full_like(y,B+.02))-.022-.30*h-.16*h*h-.085*C01((x-t['door'][1])/(t['rw'][1]-t['door'][1]))**2*(1+h)-.04*C01((t['door'][1]-x)/1.6)**2
    def top(s,x,z): return s.roof(np.clip(x,s.t['roof'][0][0],s.t['roof'][-1][0]))-(.050 if not s.bus else .06)*(z/(s.hw*.78))**2
    def __call__(s,x,y,z):
        t=s.t; z=np.abs(z); L=t['L']; w=s.side(x,y); bot=(.19 if not s.bus else .30)+.10*C01(1-x/.7)**2+.13*C01(1-(L-x)/.7)**2
        lo=smax(z-w,y-(s.deck(x)-.055*(z/s.hw)**2-.02*(z/s.hw)**6 if not s.bus else 1.2+0*x),.07 if not s.bus else .02); fr=(s.xf(y,z)-x)*.93; lo=smax(lo,fr,.10 if not s.bus else .16); lo=smax(lo,(x-s.xr(y,z))*.95,.08 if not s.bus else .14); lo=smax(lo,bot-y,.05)
        a,b=t['ws']; sl=lambda dx,dy:dy/math.hypot(dx,dy); ca=sl(b-a,float(s.roof(b)-s.hood(a))); a2,b2=t['rw']; cb=sl(b2-a2,float(s.roof(a2)-s.deck(np.array(b2))))
        r=.075 if not s.bus else .12; cz=(z-s.cab(x,y))*.94; cb_=smax(smax((s.wsx(y,z)-x)*ca,(x-s.rwx(y,z))*cb,.05),cz,.055 if not s.bus else .15); cb_=smax(cb_,y-s.top(x,z),r); cb_=smax(cb_,t['belt']-.05-y,.02); d=smin(lo,cb_,.022)
        if t['n'] in('hatch','suv','small'): d=smin(d,np.maximum.reduce([np.abs(y-s.top(np.full_like(x,t['rw'][0]),z)+.012+.05*(x-t['rw'][0]))-.014,np.abs(x-t['rw'][0]-.06)-.08+.10*(z/s.hw)**2,z-s.cab(x,y)+.05]),.03)
        if t['n']=='sedan': d=smin(d,np.maximum.reduce([np.abs(y-1.062)-.016,np.abs(x-L+.17+.10*(z/s.hw)**2)-.05,z-s.hw+.16]),.04)
        if t['n']=='suv': d=smin(d,np.maximum(np.hypot(z-.60,y-s.top(x,z)-.045)-.014,np.abs(x-2.95)-1.02),.012); d=smin(d,np.maximum(np.hypot(z-.60,y-s.top(x,z)-.02)-.02,np.minimum(np.abs(x-1.96),np.abs(x-3.94))-.03),.02)
        if not s.bus: d=smin(d,np.maximum(np.hypot((x-t['rw'][0]+.18)*.42,(y-s.top(x,z)-.0)*.9)-.036,np.abs(z)-.010-.18*np.maximum(.0,s.H+.03-y)),.02)
        for k in t['wh']:                            # wheel wells: a drum cut into the side, slightly flattened on top
            q=np.hypot(x-k,np.maximum(y-t['wr'],-.0)*1.03); q=np.where(y<t['wr'],np.abs(x-k),q); d=smax(d,-np.maximum(q-s.ra,s.hw-(.31 if not s.bus else .42)-z),.014)
        return d
def grad(f,x,y,z,e=.004): g=np.stack([f(x+e,y,z)-f(x-e,y,z),f(x,y+e,z)-f(x,y-e,z),f(x,y,z+e)-f(x,y,z-e)],-1); return g/np.maximum(np.linalg.norm(g,axis=-1,keepdims=True),1e-9)
# ---- the four pictures share one square: side [.66,1], top [.46,.66], front and rear [0,.46]
VS,VT,VE=(.664,.332),(.464,.192),(.004,.452); UE=.006
def uvs(s): L,H,W=s.t['L'],s.H+.10,s.t['W']+.10; return L,H,W
def to_uv(s,k,x,y,z):
    L,H,W=uvs(s); m=.004; uu=m+(1-2*m)*x/L
    if k==0: return uu,VS[0]+VS[1]*y/H
    if k==1: return uu,VT[0]+VT[1]*np.abs(z)/(W/2)
    if k==2: return .25-z/W*(.5-2*UE),VE[0]+VE[1]*y/H
    return .75+z/W*(.5-2*UE),VE[0]+VE[1]*y/H
def pixels(s,k):
    L,H,W=uvs(s); m=.004; v,u=np.mgrid[0:S,0:S]; u=(u+.5)/S; v=1-(v+.5)/S
    if k==0: sel=v>=.66; return sel,((u-m)/(1-2*m)*L)[sel],((v-VS[0])/VS[1]*H)[sel]
    if k==1: sel=(v<.66)&(v>=.46); return sel,((u-m)/(1-2*m)*L)[sel],((v-VT[0])/VT[1]*W/2)[sel]
    if k==2: sel=(v<.46)&(u<.5); return sel,(-(u-.25)/(.5-2*UE)*W)[sel],((v-VE[0])/VE[1]*H)[sel]
    sel=(v<.46)&(u>=.5); return sel,((u-.75)/(.5-2*UE)*W)[sel],((v-VE[0])/VE[1]*H)[sel]
def trace(s,k,a,b):
    """first point of the body seen from the side, above, ahead or behind"""
    L,hw,H=s.t['L'],s.hw,s.H
    P={0:lambda t:(a,b,t),1:lambda t:(a,t,b),2:lambda t:(t,b,a),3:lambda t:(L-t,b,a)}[k]; lo,hi,n={0:(hw+.06,.02,60),1:(H+.12,.3,70),2:(-.03,L*.62 if not s.bus else 1.2,150),3:(-.03,L*.55 if not s.bus else 1.2,150)}[k]
    ts=np.linspace(lo,hi,n); hit=np.zeros(a.shape,bool); t0=np.full(a.shape,lo); t1=np.full(a.shape,hi); pv=s(*P(t0)); f0=pv.copy(); f1=np.zeros_like(pv)
    for i in range(1,n):
        r=~hit
        if not r.any(): break
        q=[c if np.ndim(c)==0 else c[r] for c in P(np.full(a.shape,ts[i]))]; f=s(*q); h=f<0; idx=np.flatnonzero(r); g=idx[h]; t0[g]=ts[i-1]; t1[g]=ts[i]; f0[g]=pv[g]; f1[g]=f[h]; hit[g]=True; pv[idx]=f
    for _ in range(9):
        tm=(t0+t1)/2; f=s(*P(tm)); neg=f<0; t1=np.where(neg,tm,t1); t0=np.where(neg,t0,tm)
    return hit,[np.broadcast_to(c,a.shape).astype(float) for c in P((t0+t1)/2)]
# ---- what is painted, glazed, moulded -----------------------------------------------------------------------------------
def rbox(x,y,cx,cy,w,h,r): qx=np.abs(x-cx)-w+r; qy=np.abs(y-cy)-h+r; return np.hypot(np.maximum(qx,0),np.maximum(qy,0))+np.minimum(np.maximum(qx,qy),0)-r
_txt={}
def text(s,w,h,x,y,font='crosextra/Carlito-Bold.ttf',size=.95):
    """lettering w by h metres, x and y from its middle"""
    k=(s,w,h)
    if k not in _txt: im=Image.new('L',(int(w*2000),int(h*2000))); f=ImageFont.truetype(FT+font,int(h*2000*size)); ImageDraw.Draw(im).text((im.width/2,im.height/2),s,255,f,anchor='mm'); _txt[k]=gaussian_filter(np.asarray(im)/255.,2.)
    a=_txt[k]; X=((x/w+.5)*a.shape[1]).astype(int); Y=((.5-y/h)*a.shape[0]).astype(int); ok=(X>=0)&(Y>=0)&(X<a.shape[1])&(Y<a.shape[0]); return np.where(ok,a[np.clip(Y,0,a.shape[0]-1),np.clip(X,0,a.shape[1]-1)],0)
class Skin:
    """colour c, share of body paint a, kind g (lamp .5, glass 1), roughness r, light e, relief h in metres"""
    def __init__(s,n,px): s.c=np.full((n,3),.9); s.a=np.ones(n); s.g=np.zeros(n); s.r=np.full(n,.30); s.e=np.zeros(n); s.h=np.zeros(n); s.px=px
    def sm(s,d,w=1.): return C01(.5-d/(s.px*w))
    def put(s,m,c,rough=.5,paint=0.,g=0.): s.c=s.c*(1-m[:,None])+np.asarray(c,float)*m[:,None]; s.a=s.a*(1-m)+paint*m; s.r=s.r*(1-m)+rough*m; s.g=s.g*(1-m)+g*m
    def dark(s,m,k): s.c=s.c*(1-m[:,None]*(1-k))
    def gap(s,d,on=1.,w=.0032,deep=.006): m=s.sm(np.abs(d)-w)*on; s.dark(m,.12); s.h-=deep*np.exp(-(d/(w*1.5))**2)*on
    def rise(s,d,h,w=.006,on=1.): s.h+=h*C01(.5-d/w)*on
BLK=(.013,.013,.014); RUB=(.018,.018,.018); CHR=(.62,.62,.63)
def skin(s,x,y,z,N,px,k):
    t=s.t; L,B,H=t['L'],t['belt'],s.H; hw=s.hw; n=t['n']; K=Skin(len(x),px); az=np.abs(z); sm=K.sm; nx,ny,nz=N[:,0],N[:,1],np.abs(N[:,2]); fx=s.xf(y,az); bx_=s.xr(y,az); ws=(x<t['ws'][1]+.12)&(nx<-.30)&(y>s.hood(np.minimum(x,t['hood'][-1][0]))-.02)&(x>t['ws'][0]-.02) if not s.bus else (nx<-.55)&(y>1.0); rw=(x>t['rw'][0]-.12)&(nx>.28)&(y>B+.02); sd=(nz>.42)&~ws&~rw; F=(nx<-.30)&~ws; R=(nx>.30)&~rw; fsd=sd.astype(float)
    dep=np.minimum.reduce([np.hypot(x-w_,(y-t['wr'])*np.where(y>t['wr'],1.03,0)) for w_ in t['wh']]); well=(dep<s.ra+.006)&(az<s.side(x,y)-.03)&(y<t['wr']+s.ra+.02); lipd=dep-s.ra
    # ---- glass ----
    if s.bus:
        d=np.maximum(np.maximum(1.18-y,y-2.52),np.maximum(.46-x,x-L+.30)); p=np.abs((x-.55)/1.42%1-.5)*1.42; w=np.maximum(d,.045-(.71-p)); K.put(sm(d-.03)*fsd,RUB,.35); K.put(sm(w)*fsd,(.01,.012,.013),.05,g=1.); K.h-=.004*sm(w,2)*fsd; K.put(sm(np.abs(y-2.16)-.012)*sm(w)*fsd,RUB,.4)
        for a in (1.0,5.0):
            q=rbox(x,y,a+.6,1.42,.62,1.12,.05); K.put(sm(q-.025)*fsd,RUB,.6); w=np.maximum(q+.03,.032-np.abs(x-a-.6)); w=np.maximum(w,-(y-.52)); K.put(sm(w)*fsd,(.01,.012,.013),.05,g=1.); K.gap(q-.028,fsd); K.gap(x-a-.6,fsd*sm(q+.02),.004)
        for a in np.arange(.5,10.4,1.42): K.gap(x-a,fsd*sm(y-1.08)*sm(.36-y),.0025)
        K.gap(y-1.03,fsd,.004); K.gap(y-.60,fsd,.003); K.rise(np.abs(y-.80)-.03,.012,on=fsd); K.put(sm(np.abs(y-.80)-.028)*fsd,(.03,.03,.03),.6); K.put(sm(y-.37)*(fsd+F+R).clip(0,1),RUB,.8)
        for xx in (3.4,6.9,9.2): q=rbox(x,y,xx,.72 if xx<9 else .78,.30,.16,.02); K.gap(q,fsd*(y<.98),.003)
        q=rbox(x,y,9.2,.78,.27,.13,.01); K.put(sm(np.abs((y%.035)-.0175)-.007)*sm(q)*fsd,(.02,.02,.02),.7)
        d=np.maximum.reduce([1.10-y,y-2.38,az-s.side(np.full_like(y,.35),y)+.13]); w=gaussian=d; K.put(sm(w-.05)*ws,RUB,.3); K.put(sm(w)*ws,(.01,.012,.013),.04,g=1.); K.h-=.004*sm(w,2)*ws
    else:
        g0,g1=t['ws']; top_=s.top(x,s.cab(x,y)*.9); la=x-s.wsx(y,s.cab(x,y)); lb=s.rwx(y,s.cab(x,y))-x; xq=t['door'][2]; yb=B+.022+.030*(x/L-.45); rl=np.maximum(yb-y,y-top_+.095); dl=smax(rl,smax(.115-la*.80,(.13 if n!='sedan' else .17)-lb*.75,.05),.05) if not s.van else smax(rl,smax(.13-la*.8,x-2.14,.05),.05); pil=np.abs(x-t['door'][1]-.06*(y-B))-.034; pil=np.minimum(pil,np.abs(x-xq+.02-.22*(y-B))-.020) if t['door'][1]!=xq else pil; w=np.maximum(dl,-pil)
        K.put(sm(dl-.022)*fsd,BLK,.30); K.put(sm(w)*fsd,(.010,.012,.013),.04,g=1.); K.h-=.0035*C01(.5-w/.008)*fsd; tr=np.maximum(np.abs(y-yb+.012)-.0065,dl-.03); K.put(sm(tr)*fsd,CHR if n in('sedan','suv','van') else BLK,.22 if n in('sedan','suv','van') else .5); K.rise(tr,.003,on=fsd)
        # doors: one line round each, running up beside the glass
        ys0=.325 if n!='suv' else .36; up=y-top_+.045
        def door(x0,x1,fr,arch):
            xa=x0-.09*C01((.60-y)/.3)**1.5+(np.maximum(0,y-B)*fr); xb=x1+.055*np.maximum(0,y-B); 
            if arch: c=np.hypot(x-t['wh'][1],y-t['wr'])-s.ra-.075; e=smax(x-xb,-c,.05)
            else: e=x-xb
            return smax(smax(xa-x,e,.05),smax(ys0-y,up,.04),.05)
        hinge=(g1-g0)/(float(s.roof(g1))-B)*.93
        ds=[door(t['door'][0],t['door'][1],hinge,0)]+([door(t['door'][1]+.004,xq,0,1)] if t['door'][1]!=xq else [])
        for q in ds: K.gap(q,fsd,.0034,.006)
        if s.van: q=np.maximum.reduce([2.30-x,x-3.52,.36-y,y-1.86]); K.gap(q,fsd,.0036); K.rise(np.maximum(np.abs(y-1.20)-.012,np.abs(x-4.0)-.95),-.006,.012,fsd); q=rbox(x,y,3.62,1.52,1.22,.20,.10); K.rise(q,-.010,.03,fsd*(x>2.36)); 
        for q,xh in zip(ds,[t['door'][1]-.15,xq-.16 if n!='sedan' else xq-.10]):
            yh=float(s.ysh(np.array(xh)))-.012; cup=np.hypot((x-xh+.01)/1.9,(y-yh)*1.05)-.036; K.h-=.012*np.exp(-np.maximum(cup+.03,0)**2/.0004)*fsd; K.dark(sm(cup,4)*fsd,.55); ha=rbox(x,y,xh,yh,.090,.0125,.012); K.put(sm(ha-.003)*fsd,(.02,.02,.02),.5); K.put(sm(ha)*fsd,(1,1,1) if n!='sedan' else CHR,.28,1. if n!='sedan' else 0.); K.rise(ha,.018,.010,fsd); K.put(sm(np.hypot(x-xh-.075,y-yh)-.007)*fsd*(q is ds[0]),(.35,.35,.35),.3)
        q=np.hypot(x-t['rw'][1]+.30,y-B+.12)-.078; K.gap(q,fsd*(z<0 if k!=0 else 1.),.0028)
        rb=rbox(x,y,(t['door'][0]+xq)/2,.395 if n!='suv' else .47,(xq-t['door'][0])/2+.05,.020,.012); 
        if n in('suv','van','small'): K.put(sm(rb)*fsd*sm(-lipd+.05),RUB,.65); K.rise(rb,.006,.010,fsd)
        K.put(sm(y-(.255 if n!='suv' else .33))*(fsd+F+R).clip(0,1),RUB,.75); K.h-=.003*sm(y-(.255 if n!='suv' else .33),2)
        if n=='suv': K.put(sm(lipd-.055)*fsd*(lipd>-.02),RUB,.7); K.rise(lipd-.055,.006,.012,fsd)
        K.gap(rbox(x,y,t['ws'][0]*.72,B-.24,.05,.016,.012),fsd*0,.002); K.put(sm(rbox(x,y,t['wh'][0]+s.ra+.10,.70 if n!='suv' else .80,.030,.012,.01))*fsd,(.55,.22,.02),.15)
        # bonnet, wings, bumper joints
        hd=s.hood(np.minimum(x,1.9)); zh=hw-.13-.09*C01(1-x/1.1)**1.6; tp=(ny>.55)&(x<t['ws'][0]+.12)&(y<hd+.05); K.gap(az-zh,(tp|(F&(y>t['nose']+.02)))*sm(.10-x),.0036,.006); K.gap(x-t['ws'][0]+.02-.14*(z/hw)**2,tp*sm(az-zh),.006,.010); cow=np.maximum(np.abs(x-t['ws'][0]-.02-.15*(z/hw)**2)-.05,az-hw+.16); K.put(sm(cow)*(tp|ws),RUB,.7)
        for z0 in ((.30,.42) if n!='small' else (.24,.36)): K.h+=(.006 if z0<.35 else -.004)*np.exp(-((az-z0*(.72+.28*C01(x/1.1)))/.028)**2)*tp*sstep(.25,.6,x)
        bj=np.abs(x-.34-.10*(y-.5)); K.gap(x-t['wh'][0]+s.ra+.07-.25*(y-.62),fsd*(y>.52)*(y<t['nose']+.10)*(x<t['wh'][0]),.003); K.gap(x-t['wh'][1]-s.ra-.075+.22*(y-.62),fsd*(y>.50)*(y<.74)*(x>t['wh'][1]),.003)
        # windscreen, with a shaded band, wipers and mirror foot
        hz=s.cab(x,y); wd=np.maximum.reduce([s.hood(np.minimum(x,1.7))+.045-y,y-s.top(x,z)+.085,az-hz+.075]); wd=np.maximum(wd,-1e9); K.put(sm(wd-.030)*ws,BLK,.28); K.put(sm(wd)*ws,(.010,.012,.013),.03,g=1.); K.h-=.003*C01(.5-(wd-.03)/.008)*ws; K.put(sm(rbox(z,y,0,s.top(x,z)-.13,.10,.045,.03))*ws,BLK,.4)
        for zc,zl,sl in ((-.55,.62,.10),(.10,.60,.08)):
            q=(z-zc)/zl; yy=s.hood(np.minimum(x,1.7))+.055+sl*C01(q)*(1+.3*C01(q)); K.put(sm(np.maximum(np.abs(y-yy)-.008,np.maximum(-q,q-1)*zl))*ws,(.010,.010,.010),.55); K.rise(np.maximum(np.abs(y-yy)-.008,np.maximum(-q,q-1)*zl),.008,.008,ws*1.)
        # roof: seams either side, wet dust
        rf=(ny>.75)&(y>B+.25); K.gap(az-s.cab(x,y)*0-(hw*.70 if not s.van else hw*.80),rf*1.,.005,.005)
        if s.van:
            for q in np.arange(-3,4)*.20: K.h+=.006*np.exp(-((z-q)/.025)**2)*rf*sstep(2.0,2.2,x)
        # rear window
        wd=np.maximum.reduce([(B+.115 if n!='sedan' else s.tail(np.clip(x,3.6,4.7))+.035)-y,y-s.top(np.full_like(x,t['rw'][0]),z)+.095,az-hz+(.10 if not s.van else .14)])
        if s.van: wd=np.maximum(wd,.05-az)
        K.put(sm(wd-.026)*rw,BLK,.28); K.put(sm(wd)*rw,(.010,.012,.013),.04,g=1.); K.h-=.003*C01(.5-(wd-.026)/.008)*rw
    # ---- nose ----
    f=F.astype(float); un=az+np.maximum(0,x-s.xf(y,np.full_like(z,.55)))*.80; hb=t['nose']-.02; wrap=(F|(sd&(x<.75))|((x<.55)&(ny>.3)))*1.
    def lamp(q,yc,kind,e,on,ribs=True):          # housing, then what sits behind the lens
        K.put(sm(q-.007)*on,BLK,.4); K.gap(q-.009,on,.0030,.005); m=sm(q)*on; K.put(m,(.07,.075,.08) if kind=='h' else (.16,.006,.006),.05,g=.5); return m
    if s.bus:
        for zz in (.86,1.03): q=np.hypot(az-zz,y-.74)-.085; m=lamp(q,0,'h',0,f); K.put(m*sm(np.hypot(az-zz,y-.74)-.066),(.55,.56,.58),.08,g=.5); K.put(m*sm(np.hypot(az-zz,y-.74)-.030),(.9,.9,.9),.05,g=.5); K.e=np.maximum(K.e,.5*m*sm(np.hypot(az-zz,y-.74)-.045,4))
        q=rbox(z,y,0,.66,.62,.045,.02); K.put(sm(q)*f,BLK,.6); K.gap(y-.98,f,.004); K.gap(y-.54,f,.004); q=rbox(z,y,0,2.62,.84,.125,.02); K.put(sm(q-.03)*(f+ws).clip(0,1),RUB,.3); K.put(sm(q)*(f+ws).clip(0,1),(.008,.008,.008),.08)
        im=Image.new('L',(164*4,28*4)); ImageDraw.Draw(im).text((82*4,14*4),'14  HARBOUR',255,ImageFont.truetype(FT+'dejavu/DejaVuSans-Bold.ttf',78),anchor='mm'); a=np.asarray(im.resize((82,14),Image.BOX))/255.>.45; X_=(-z+.82)/1.64*82; Y_=(2.74-y)/.24*14; on=a[np.clip(Y_.astype(int),0,13),np.clip(X_.astype(int),0,81)]*(q<0)*(np.hypot(X_%1-.5,Y_%1-.5)<.42)*(F|ws)*(nx<0); K.put(on*1.,(1.,.42,.05),.5); K.e=np.maximum(K.e,on*.25)
        for zc,sg in ((-.75,1),(.10,1)): q=(z-zc)/.80; yy=1.17+.10*C01(q); K.put(sm(np.maximum(np.abs(y-yy)-.012,np.maximum(-q,q-1)*.8))*ws,(.01,.01,.01),.5)
        py=.60
    else:
        yl=dict(hatch=.695,sedan=.705,small=.690,suv=.835,van=.86)[n]; f_=wrap
        if n=='small':
            r=np.hypot(un-(hw-.235),(y-yl)); q=r-.098; m=lamp(q,yl,'h',0,f_); K.put(sm(np.abs(q-.004)-.009)*f_,CHR,.15); K.rise(np.abs(q-.004)-.009,.006,on=f_); K.put(m*sm(np.abs(r-.080)-.007),(.85,.86,.88),.1,g=.5); K.put(m*sm(r-.045),(.60,.61,.63),.08,g=.5); K.put(m*sm(r-.028),(.10,.11,.13),.05,g=.5); K.e=np.maximum(K.e,.5*np.maximum(m*sm(np.abs(r-.080)-.007),m*sm(r-.030,3)))
        else:
            w,h=dict(hatch=(.225,.062),sedan=(.245,.050),suv=(.155,.085),van=(.125,.150))[n]; qx=un-(hw-(.075 if n not in('suv','van') else .13)); q=rbox(qx,y-yl-(.10*qx if n!='van' else 0)-.02*(n=='sedan'),0,0,w,h,.03 if n!='van' else .05); q=np.maximum(q,-(y-yl+h*1.6)); m=lamp(q,yl,'h',0,f_)
            yy=y-yl-(.10*qx if n!='van' else 0); K.put(m*sm(np.abs((qx*1.0)%.022-.011)-.0015)*.6,(.20,.21,.22),.1,g=.5)
            for c in ((-.105,.045) if n in('hatch','sedan') else (-.04,)):
                r=np.hypot(qx-c,yy+.004); K.put(m*sm(r-.043),(.52,.53,.55),.08,g=.5); K.put(m*sm(r-.034),(.05,.055,.06),.05,g=.5); K.put(m*sm(r-.027),(.30,.32,.36),.03,g=.5); K.put(m*sm(np.hypot(qx-c-.009,yy-.008)-.008),(.9,.9,.9),.03,g=.5); K.e=np.maximum(K.e,.5*m*sm(r-.028,3))
            bar=np.abs(q+.013)-.0055; bar=np.maximum(bar,yy-.4*h if n!='van' else -yy); K.put(m*sm(bar),(.80,.81,.82),.2,g=.5); K.e=np.maximum(K.e,.42*m*sm(bar)); K.put(m*sm(rbox(qx,yy,w-.075,-.2*h,.045,.4*h,.01)),(.42,.20,.03),.15,g=.5)
        gy=yl-(.0 if n!='sedan' else .01); gw=dict(hatch=.36,sedan=.40,small=.22,suv=.50,van=.44)[n]; gh=dict(hatch=.030,sedan=.085,small=.022,suv=.095,van=.060)[n]; q=rbox(z,y-.0,0,gy,gw,gh,.025); K.rise(np.abs(q-.006)-.008,.007,.008,f); K.put(sm(np.abs(q-.006)-.008)*f,CHR if n!='hatch' else BLK,.18); inn=sm(q)*f; K.put(inn,(.004,.004,.004),.8); K.h-=.02*C01(.5-q/.012)*f
        sl=(z%.030-.015) if n=='sedan' else (y-gy)%.036-.018 if n!='hatch' else np.minimum(np.abs((y+z)%.03-.015),np.abs((y-z)%.03-.015)); K.put(sm(np.abs(sl)-.0055)*inn,(.05,.05,.052) if n!='sedan' else (.30,.30,.31),.3); K.h+=.012*C01(.5-(np.abs(sl)-.005)/.006)*inn
        r=np.hypot(z,y-gy-(.0 if gh>.03 else .0))-.050; K.put(sm(r)*f,CHR,.16); K.rise(r,.010,.008,f); K.put(sm(np.abs(r+.017)-.006)*f,(.03,.05,.09),.2); K.put(sm(np.maximum(np.abs(z)-.010-.25*np.abs(y-gy),r+.026))*f,CHR,.16)
        lo_=dict(hatch=(.60,.105),sedan=(.62,.060),small=(.46,.060),suv=(.58,.075),van=(.62,.085))[n]; ly=.385 if n not in('suv','van') else .47; q=rbox(z,y,0,ly,lo_[0]-.25*np.abs(y-ly+.1),lo_[1],.03); K.put(sm(q-.008)*f,BLK,.5); K.h-=.025*C01(.5-q/.014)*f; K.put(sm(q)*f,(.003,.003,.003),.9); m=np.minimum(np.abs((y+z*.6)%.04-.02),np.abs((y-z*.6)%.04-.02)) if n in('hatch','suv') else np.abs((y-ly)%.042-.021); K.put(sm(m-.0045)*sm(q+.006)*f,(.025,.025,.026),.45); K.h+=.014*C01(.5-(m-.004)/.006)*sm(q)*f
        q=rbox(az,y,hw-.21,ly-.005,.105,.062,.03); K.put(sm(q)*f_*(n!='van'),BLK,.6); K.h-=.018*C01(.5-q/.014)*f_*(n!='van'); r=np.hypot(az-hw+.20,y-ly)-.036; K.put(sm(r-.006)*f_,(.10,.10,.10),.3); m=sm(r)*f_; K.put(m,(.35,.36,.37),.06,g=.5)
        K.gap(y-.555-.03*(az/hw)**2,f*(az>gw+.03),.0032); py=.545 if n not in('suv','van') else .655
        K.put(sm(rbox(z,y,0,.262,hw-.22,.022,.01))*f,(.02,.02,.02),.6); K.gap(rbox(z,y,.42,.59 if n!='suv' else .70,.035,.028,.008),f*(n!='sedan'),.002,.003)
    def plate(on,sg):
        q=rbox(z,y,0,py,.262,.057,.010); K.put(sm(q-.012)*on,(.018,.018,.018),.5); K.put(sm(q)*on,(.66,.65,.60),.35); K.rise(q-.012,.006,.006,on); Z=z*sg; K.put(sm(rbox(Z,y,-.241,py,.020,.054,.006))*on,(.03,.08,.32),.35); a=text(t['plate'],.42,.095,Z-.025,y-py)*sm(q+.004)*on; K.put(a,(.018,.018,.022),.4); K.h+=.0015*a
        for c in (-.17,.17): K.put(sm(np.hypot(Z-c,y-py)-.0045)*on*0,(.4,.4,.4),.3)
    plate(f,-1)
    # ---- tail ----
    b=R*(1. if k!=1 or s.bus else 0.); wrap=(R|(sd&(x>L-.60)))*1.; ub=az+np.maximum(0,s.xr(y,np.full_like(z,.55))-x)*.80
    if s.bus:
        for yy,c,e in ((.98,(.40,.01,.01),1.),(1.16,(.45,.18,.02),0),(1.34,(.40,.01,.01),.0)): r=np.hypot(az-1.02,y-yy)-.075; m=lamp(r,0,'t',0,b); K.put(m*sm(r+.012),c,.08,g=.5); K.e=np.maximum(K.e,e*m*sm(r+.02,3))
        q=rbox(z,y,0,.98,.78,.34,.03); K.gap(q,b,.004); K.put(sm(np.abs(y%.045-.0225)-.009)*sm(rbox(z,y,0,1.12,.66,.13,.01))*b,(.02,.02,.02),.7); K.h+=.008*np.sin(y/.045*2*np.pi)*sm(rbox(z,y,0,1.12,.66,.13,.01))*b; q=np.maximum.reduce([1.62-y,y-2.35,az-.98]); K.put(sm(q-.04)*(rw|R),RUB,.35); K.put(sm(q)*(rw|R),(.01,.012,.013),.04,g=1.); q=rbox(z,y,0,2.70,.30,.12,.02); K.put(sm(q)*(rw|R),(.008,.008,.008),.1); K.put(text('14',.3,.2,z,y-2.70,'dejavu/DejaVuSans-Bold.ttf')*(rw|R),(1.,.42,.05),.5); K.e=np.maximum(K.e,.25*text('14',.3,.2,z,y-2.70,'dejavu/DejaVuSans-Bold.ttf')*(rw|R)); K.gap(y-.60,b,.004); py=.72
    else:
        yl=B-.115; Q=dict(hatch=(hw-.055,yl+.055,.155,.095),sedan=(hw-.10,yl+.005,.215,.060),small=(hw-.09,yl-.02,.075,.130),suv=(hw-.06,yl-.02,.165,.085),van=(hw-.045,B-.20,.070,.270))[n]; qx=ub-Q[0]; yy=y-Q[1]; q=rbox(qx,yy-(.12*qx if n in('hatch','sedan','suv') else 0),0,0,Q[2],Q[3],.03); q=np.maximum(q,-1e9); m=lamp(q,0,'t',0,wrap); w,h=Q[2],Q[3]
        K.put(m*sm(np.abs((yy if h>w else qx)%.016-.008)-.002)*.5,(.30,.012,.010),.08,g=.5); r1=np.abs(q+.020)-.0075; K.put(m*sm(r1),(.55,.03,.02),.1,g=.5)
        if h>w: K.put(m*sm(rbox(qx,yy,0,-.42*h,w*.62,h*.18,.01)),(.55,.54,.52),.1,g=.5); K.put(m*sm(rbox(qx,yy,0,0,w*.62,h*.16,.01)),(.55,.22,.03),.1,g=.5); br=rbox(qx,yy,0,.5*h,w*.62,h*.26,.01)
        else: K.put(m*sm(rbox(qx,yy,-.45*w,-.40*h,w*.30,h*.22,.006)),(.55,.54,.52),.1,g=.5); K.put(m*sm(rbox(qx,yy,.35*w,-.40*h,w*.34,h*.22,.006)),(.52,.20,.03),.1,g=.5); br=rbox(qx,yy,0,.28*h,w*.70,h*.24,.01)
        K.e=np.maximum(K.e,np.maximum(m*sm(r1),.95*m*sm(br,3))); K.put(m*sm(br)*.6,(.42,.014,.010),.1,g=.5)
        # boot or tailgate, bumper step, handle bar, reflectors, exhaust
        zt=hw-.17 if n!='sedan' else hw-.22; py=.80 if n in('hatch','small') else .86 if n=='sedan' else .92 if n=='suv' else .72
        if s.van: K.gap(z,(R|rw)*1.*(y>.50),.004,.007); K.gap(smax(az-hw+.10,.50-y,.05),(R|rw)*(y<1.93)*1.,.004)
        else: K.gap(smax(az-zt-.10*C01((.75-y)/.3)*0,(.575 if n!='sedan' else .62)-y,.06),b*(y<B+.1),.0036); K.gap(az-zt,rw*(y>B)*(y<s.H-.1)*(n!='sedan')*0.,.0036)
        if n=='sedan': tp=(ny>.6)&(x>t['rw'][1]-.02)&(y<1.2); K.gap(az-zt,tp*1.,.0036); K.gap(x-t['rw'][1]-.06+.12*(z/hw)**2,tp*sm(az-zt),.005)
        K.gap(y-.600-.02*(az/hw)**2,b,.0034); q=rbox(z,y,0,py+.088,.30,.014,.012); K.put(sm(q)*b,CHR if n in('sedan','suv') else (1,1,1),.2,0. if n in('sedan','suv') else 1.); K.rise(q,.012,.010,b); K.dark(sm(np.maximum(np.abs(z)-.28,np.abs(y-py-.068)-.006),2)*b,.3); q=rbox(z,y,0,py,.36,.082,.03); K.h-=.010*C01(.5-q/.02)*b
        r=np.hypot(z,y-(B+.02 if n!='van' else 1.12))-.040 if n!='sedan' else np.hypot(z,y-py-.15)-.040; K.put(sm(r)*b,CHR,.16); K.rise(r,.008,.008,b); K.put(sm(np.abs(r+.014)-.005)*b,(.03,.05,.09),.2); K.put(text(dict(hatch='MARIN',sedan='Corniche',small='Pico',suv='TERRANO',van='PORTER')[n].replace('TERRANO','ALTURA'),.22,.045,z-.40,y-py-.10)*b,CHR,.2)
        q=rbox(az,y,hw-.21,.42,.085,.018,.008); K.put(sm(q)*wrap,(.32,.010,.008),.12); K.put(sm(rbox(z,y,0,.315 if n not in('suv','van') else .38,hw-.30,.055,.03))*b,RUB,.7)
        if n!='van': q=np.maximum(np.abs(y-(s.H-.075))-.010,np.abs(z)-.16); K.put(sm(q)*(R|rw)*(y>B+.2),(.18,.006,.006),.1)
    plate(b,1)
    # ---- wells, road film, runs of dirt ----
    w=well*1.; K.put(w,(.006,.006,.006),.95); K.e*=1-w
    rnd=lambda a,b_,sc,seed:(lambda g:g[(np.floor(a*sc).astype(int))%512,(np.floor(b_*sc).astype(int))%512])(_noise(seed)); nn=.5+.25*rnd(x+z,y,60,1)+.18*rnd(x+z*1.3,y,160,2); low=C01((.72-y)/.52)**1.5; back=np.exp(-np.maximum(dep-s.ra,0)/.16)*C01(1.5-y); film=C01((low*.75+back*.35+(.22 if n!='bus' else .15)*R*C01(1.3-y))*nn)*(1-w); K.r=np.clip(K.r+film*.45,.03,1); K.film=film*(1-.6*(K.g>.75)); K.well=well
    return K
_nz={}
def _noise(seed):
    if seed not in _nz: g=gaussian_filter(np.random.default_rng(seed).normal(size=(512,512)),1.6,mode='wrap'); _nz[seed]=g/g.std()
    return _nz[seed]
def occl(s,x,y,z,N):
    o=np.zeros(len(x))
    for d in (.03,.08,.18,.36): q=s(x+N[:,0]*d,y+N[:,1]*d,np.abs(z)+N[:,2]*d*np.where(z<0,-1,1)); q=np.minimum(q,np.maximum(y+N[:,1]*d,0)); o+=np.maximum(0,d-q)/d*{.03:.30,.08:.28,.18:.24,.36:.18}[d]
    return np.clip(1-o*1.05,.04,1)
def lownormals(P,N,U,I,L):
    """the light mesh's own blended normals, laid out in the four pictures (one half of the car)"""
    R=np.zeros((S,S,3)); ok=np.zeros((S,S),bool); I=I[(U[I[:,0],0]>-.5)]; half=(P[I][:,:,0].min(1)>-1e-4)|(U[I][:,:,1].max(1)<.46); I=I[half]
    q=np.stack([U[...,0]*S-.5,(1-U[...,1])*S-.5],-1)
    for t in I:
        a,b,c=q[t]; x0,y0=np.floor(np.minimum(np.minimum(a,b),c)-.5).astype(int).clip(0,S-1); x1,y1=np.ceil(np.maximum(np.maximum(a,b),c)+.5).astype(int).clip(0,S-1); d=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
        if abs(d)<1e-6: continue
        X,Y=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); v=((X-a[0])*(c[1]-a[1])-(Y-a[1])*(c[0]-a[0]))/d; w=((b[0]-a[0])*(Y-a[1])-(b[1]-a[1])*(X-a[0]))/d; m=(v>=-.02)&(w>=-.02)&(v+w<=1.02)
        if m.any(): v,w=v[m][:,None],w[m][:,None]; n=N[t[0]]*(1-v-w)+N[t[1]]*v+N[t[2]]*w; R[Y[m],X[m]]=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6); ok[Y[m],X[m]]=True
    return R,ok
def pictures(s,low):
    C=np.zeros((S,S,3)); A=np.zeros((S,S)); M=np.zeros((S,S,3)); D=np.zeros((S,S,3)); O=np.ones((S,S)); ok=np.zeros((S,S),bool); t=s.t
    for k in range(4):
        sel,a,b=pixels(s,k); hit,(x,y,z)=trace(s,k,a,b); L,H,W=uvs(s); px={0:max(L,H/.332)/S,1:L/S,2:W/.488/S,3:W/.488/S}[k]*1.0; ii=np.flatnonzero(sel); i=ii[hit]; x,y,z=x[hit],y[hit],z[hit]; sg=np.where(z<0,-1.,1.); N=grad(lambda a_,b_,c_:s(a_,b_,c_),x,y,z,.003); K=skin(s,x,y,z,N,px,k)
        e=px*.8; g=np.stack([skin(s,x+e*q[0],y+e*q[1],z+e*q[2],N,px,k).h-skin(s,x-e*q[0],y-e*q[1],z-e*q[2],N,px,k).h for q in np.eye(3)],-1)/(2*e); g-=N*(g*N).sum(1,keepdims=True); g=np.clip(-g*.8,-.95,.95)
        full=N+g; full/=np.linalg.norm(full,axis=1,keepdims=True); has=low[1].ravel()[i]; ln=low[0].reshape(-1,3)[i][:,::-1]; e_=full-ln; g=np.where((has&((ln*N).sum(1)>.90))[:,None],e_,g)
        if k<2: g[:,2]*=sg                       # the far side is the mirror image
        o=occl(s,x,y,z,N); C.reshape(-1,3)[i]=K.c; A.ravel()[i]=K.a; M.reshape(-1,3)[i]=np.stack([K.g,K.r,K.e],1); D.reshape(-1,3)[i]=g; O.ravel()[i]=o; ok.ravel()[i]=True; s.film=getattr(s,'film',np.zeros((S,S))); s.film.ravel()[i]=K.film
        print('  view',k,int(hit.sum()),flush=True)
    v,u=np.mgrid[0:S,0:S]; v=1-(v+.5)/S; u=(u+.5)/S; reg=np.where(v>=.66,0,np.where(v>=.46,1,np.where(u<.5,2,3)))
    for r in range(4):
        m=reg==r; j=distance_transform_edt(~(ok&m),return_distances=False,return_indices=True)
        for Z in (C,A,M,D,O,s.film): Z[m]=Z[j[0],j[1]][m]
    return C,A,M,D,O
def march(f,lo,hi,h):
    from skimage.measure import marching_cubes
    ax=[np.arange(lo[i],hi[i]+h,h) for i in range(3)]; Y,Z=np.meshgrid(ax[1],ax[2],indexing='ij'); V=np.stack([f(np.full_like(Y,x),Y,Z).astype(np.float32) for x in ax[0]]); v,t,_,_=marching_cubes(V,0.); v=v*h+np.array([a[0] for a in ax]); c=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); m=v[t].mean(1); return v,(t if (c*grad(f,*m.T)).sum()>0 else t[:,::-1])
def snap(f,v,n=3):
    for _ in range(n): d=f(*v.T); g=grad(f,*v.T); v=v-g*np.clip(d,-.02,.02)[:,None]
    return v
def thin(v,t,n):
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as d: np.savez(d+'/a.npz',v=v,t=t); subprocess.run([os.environ.get('BPY','python3'),os.path.dirname(os.path.abspath(__file__))+'/thin.py',d+'/a.npz',d+'/b.npz',str(n)],check=True,stdout=subprocess.DEVNULL); q=np.load(d+'/b.npz'); return q['v'],q['t']
def light_mesh(s,h,near,far):
    """half the body, finely, thinned by how much each corner matters; then mirrored"""
    import fast_simplification as fs
    f=lambda x,y,z:np.maximum(s(x,y,z),-z-.0); L=s.t['L']; g=lambda x,y,z:s(x,y,z); v,t=march(g,(-.06,.10,-.06),(L+.06,s.H+.12,s.hw+.12),h); out=[]
    v=snap(g,v,2)
    for n in (near,far):
        # drop the inner cut near the middle after thinning, keep z>=0
        if n==near:
            a,b=v.astype(np.float32),t.astype(np.int32)
            for ag in (4,7,9,10):
                if len(b)>n*1.15: a,b=fs.simplify(a,b,target_count=int(n),agg=ag)
            a=a.astype(float)
        else: a,b=thin(*out[0],n)
        a=snap(g,a,2); m=a[b][...,2].max(1)>0; b=b[m]; a[:,2]=np.maximum(a[:,2],0); u,inv=np.unique(b,return_inverse=True); a=a[u]; b=inv.reshape(-1,3); fn=np.cross(a[b[:,1]]-a[b[:,0]],a[b[:,2]]-a[b[:,0]]); b=b[np.linalg.norm(fn,axis=1)>1e-9]; out.append((a,b))
    return out
def finish(s,v,t):
    """split corners between the four pictures, add the other half"""
    c=v[t].mean(1); fn=np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-12); N=grad(s,*(v+[0,0,1e-4]).T,.012); L=s.t['L']
    vw=np.where(np.abs(fn[:,2])>.50,0,np.where(fn[:,1]>.72,1,np.where(fn[:,0]<0,2,3))); vw=np.where((np.abs(fn[:,2])<=.5)&(fn[:,1]>.45)&(fn[:,1]>np.abs(fn[:,0])),1,vw)
    dep=np.minimum.reduce([np.hypot(c[:,0]-w,np.where(c[:,1]>s.t['wr'],(c[:,1]-s.t['wr'])*1.03,0)) for w in s.t['wh']]); black=((dep<s.ra+.012)&(c[:,2]<s.side(c[:,0],c[:,1])-.045)&(c[:,1]<s.t['wr']+s.ra+.03))|(fn[:,1]<-.55); vw=np.where(black,4,vw); P=[];Nn=[];U=[];I=[];o=0
    for sg in (1,-1):
        for k in range(5):
            f=t[vw==k]
            if not len(f): continue
            i,j=np.unique(f,return_inverse=True); j=j.reshape(-1,3); p=v[i]*[1,1,sg]; n=N[i]*[1,1,sg]; P.append(p); Nn.append(n); U.append(np.stack(to_uv(s,k,p[:,0],p[:,1],p[:,2]),1) if k<4 else np.full((len(i),2),-3.)); I.append((j if sg>0 else j[:,::-1])+o); o+=len(i)
    return [np.concatenate(a) for a in (P,Nn,U,I)]
def extra(s,far):
    """door mirrors, wipers' shadow side, exhaust: small solids of their own"""
    t=s.t; hw,B=s.hw,t['belt']; P=[];N=[];U=[];I=[]; o=0
    def solid(f,lo,hi,h,n,code):
        nonlocal o
        import fast_simplification as fs
        v,q=march(f,lo,hi,h); v,q=fs.simplify(v.astype(np.float32),q.astype(np.int32),target_count=n); v=v.astype(float); g=grad(f,*v.T); c=code(v,g,q)
        for sg in (1,-1):
            for k in np.unique(c): i,j=np.unique(q[c==k],return_inverse=True); j=j.reshape(-1,3); P.append(v[i]*[1,1,sg]); N.append(g[i]*[1,1,sg]); U.append(np.full((len(i),2),float(k))); I.append((j if sg>0 else j[:,::-1])+o); o+=len(i)
    if s.bus:
        cx,cy,cz=-.16,2.28,hw+.10; hd=lambda x,y,z:smax(smax(np.abs(y-cy)-.20,np.abs(z-cz)-.10,.08),smax(np.abs(x-cx)-.05,-1+0*x,.03),.05); arm=lambda x,y,z:np.maximum(np.hypot(y-2.52-.25*(x+.16),z-cz+.10*C01((x+.05)/.25))-.022,np.abs(x-.02)-.20); f=lambda x,y,z:smin(hd(x,y,z),arm(x,y,z),.03); solid(f,(-.26,2.02,hw-.12),(.24,2.66,hw+.24),.012,170 if far else 420,lambda v,g,q:np.where((g[q].mean(1)[:,0]>.8)&(np.abs(v[q].mean(1)[:,1]-cy)<.16)&(np.abs(v[q].mean(1)[:,2]-cz)<.075),-4,-2))
    else:
        cx=t['ws'][0]+.50 if not s.van else t['ws'][0]+.42; cy=B+.100; cz=hw+.070; a,b=(.098,.062) if not s.van else (.100,.125)
        def f(x,y,z):
            X,Y,Z=x-cx,y-cy,z-cz; e=np.sqrt((X/.115+.55)**2*.8+(Y/(b*1.08))**2+(Z/(a*1.06))**2)-1.; d=smax(e*.07,X-.035,.012); d=smax(d,np.maximum(np.abs(Y)-b,np.abs(Z)-a),.03); foot=np.maximum(np.hypot((X+.02)*.6,Y+b*.80)-.024,np.abs(z-hw+.02)-.10); return smin(d,foot,.03)
        solid(f,(cx-.22,cy-.20,hw-.16),(cx+.08,cy+.18,hw+.24),.008,170 if far else 460,lambda v,g,q:np.where((g[q].mean(1)[:,0]>.8)&(v[q].mean(1)[:,0]>cx+.02),-4,np.where((v[q].mean(1)[:,1]<cy-b*.55)|(v[q].mean(1)[:,2]<hw+.0),-2,-1)))
        if not far:
            L=t['L']; ex=lambda x,y,z:np.maximum(np.abs(np.hypot(y-.255,z-hw+.42)-.030)-.004,np.abs(x-L+.12)-.11); solid(ex,(L-.27,.20,hw-.49),(L+.02,.31,hw-.36),.007,90,lambda v,g,q:np.full(len(q),-2))
    return [np.concatenate(a) for a in (P,N,U,I)]
def facing(m): P,N,K,I=m; e=(np.cross(P[I[:,1]]-P[I[:,0]],P[I[:,2]]-P[I[:,0]])*N[I].sum(1)).sum(1)<0; I=I.copy(); I[e]=I[e][:,::-1]; return P,N,K,I
def wheel(kind,far=False):
    """tyre with rounded shoulders and tread grooves, rim barrel, spokes, brake disc and caliper, bolts; radius 1, outer side +x"""
    P=[];Nn=[];K=[];I=[]; o=[0]
    def add(p,n,k,i): P.append(np.array(p,float)); Nn.append(np.array(n,float)); K.append(np.broadcast_to(np.array(k,float),(len(p),4))); I.append(np.array(i)+o[0]); o[0]+=len(p)
    def lathe(pr,n,k):
        pr=np.array(pr,float); d=np.gradient(pr,axis=0); nr=np.stack([d[:,1],-d[:,0]],1)*-1; nr/=np.linalg.norm(nr,axis=1,keepdims=True)+1e-9; m=len(pr); a=2*np.pi*np.arange(n)/n; p=[];q=[];i=[]
        for A in a:
            for (r,x),(ur,ux) in zip(pr,nr): p.append((x,r*math.sin(A),r*math.cos(A))); q.append((ux,ur*math.sin(A),ur*math.cos(A)))
        for u in range(n):
            for v in range(m-1): a0=u*m+v; b0=((u+1)%n)*m+v; i+=[(a0,a0+1,b0+1),(a0,b0+1,b0)]
        add(p,q,k,i)
    N=14 if far else 40; ty=(.020,.020,.021,.92); rim=(.42,.42,.43,.22) if kind!=1 else (.30,.30,.31,.35)
    lathe([(.68,.095),(.72,.128),(.80,.142),(.88,.140),(.95,.122),(.985,.090),(1.,.045),(1.,-.06),(.98,-.11),(.90,-.14)],N,ty)
    if far: lathe([(.0,.075),(.30,.080),(.62,.070),(.69,.105)],N,(.16,.16,.165,.4)); return facing([np.concatenate(a) for a in (P,Nn,K,I)])
    for r in (.76,.915): lathe([(r-.008,.1385 if r<.8 else .1345),(r,.146 if r<.8 else .142),(r+.008,.1385 if r<.8 else .1325)],N,(.030,.030,.031,.85))
    lathe([(.60,-.06),(.635,.02),(.645,.080),(.672,.112),(.700,.112),(.705,.098)],N,rim); lathe([(.05,-.055),(.60,-.055)],20,(.008,.008,.008,.95)); lathe([(.16,.012),(.18,.018),(.49,.018),(.50,.0)],32,(.20,.185,.17,.35)); lathe([(.0,.100),(.07,.100),(.092,.092),(.10,.060)],16,(.34,.34,.35,.25))
    def bar(sec,k):                 # sections along a spoke: (radius, middle angle offset, half width, front x, depth)
        p=[];q=[];i=[]
        for r,off,w,x,d in sec: p+=[(x-d,off-w*1.25,r),(x-.012,off-w,r),(x,off-w*.62,r),(x,off+w*.62,r),(x-.012,off+w,r),(x-d,off+w*1.25,r)]; q+=[(0,-1,0),(.45,-.89,0),(.95,-.3,0),(.95,.3,0),(.45,.89,0),(0,1,0)]
        for u in range(len(sec)-1):
            for v in range(5): a0=u*6+v; i+=[(a0,a0+6,a0+7),(a0,a0+7,a0+1)]
        return np.array(p),np.array(q,float),np.array(i),k
    def spin(b,A):
        p,q,i,k=b; c,s_=math.cos(A),math.sin(A); R=np.array([[1,0,0],[0,c,s_],[0,-s_,c]]); add(p@R.T,q@R.T,k,i)
    if kind==0:
        for u in range(5):
            for g in (-1,1): spin(bar([(.07,g*.030,.030,.088,.05),(.25,g*.060,.026,.078,.05),(.48,g*.115,.026,.088,.05),(.665,g*.165,.034,.100,.05)],rim),2*np.pi*u/5)
    elif kind==1:                    # steel wheel behind a slotted cover
        lathe([(.10,.090),(.30,.112),(.46,.112),(.60,.096),(.665,.104)],40,(.36,.365,.37,.32))
        for u in range(12): spin(bar([(.40,0,.022,.1165,.02),(.56,0,.030,.106,.02)],(.010,.010,.010,.9)),2*np.pi*u/12)
    else:
        for u in range(7): spin(bar([(.07,.0,.040,.090,.05),(.28,.012,.036,.080,.05),(.50,.030,.044,.088,.05),(.665,.050,.075,.101,.05)],rim),2*np.pi*u/7)
    for u in range(5): A=2*np.pi*(u+.5)/5; c=np.array([.092,.155*math.sin(A),.155*math.cos(A)]); spin(bar([(.140,0,.016,.094,.03),(.172,0,.016,.094,.03)],(.14,.14,.14,.4)),A)
    spin(bar([(.30,0,.13,.040,.06),(.53,0,.15,.040,.06)],(.10,.10,.105,.6)),2.2)
    return facing([np.concatenate(a) for a in (P,Nn,K,I)])
toS=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-9,None)**(1/2.4)-.055)
if __name__=='__main__':
    OUT=sys.argv[1]; os.makedirs(OUT,exist_ok=True); which=[int(a) for a in sys.argv[2:]] or range(6)
    for i in which:
        t=T[i]; s=Shape(t); D={}; h=.0125 if not s.bus else .022; nr,fr=(3500,900) if not s.bus else (4400,700)
        for lv,(v,q) in enumerate(light_mesh(s,h,nr,fr)):
            P,N,U,I=finish(s,v,q); p2,n2,u2,i2=extra(s,lv==1); I=np.concatenate([I,i2+len(P)]); P=np.concatenate([P,p2]); N=np.concatenate([N,n2]); U=np.concatenate([U,u2]); X=lambda a:np.stack([a[:,2],a[:,1],a[:,0]],1); P=P-[t['L']/2,0,0]; D[f'P{lv}'],D[f'N{lv}'],D[f'U{lv}'],D[f'I{lv}']=X(P).astype(np.float32),X(N).astype(np.float32),U.astype(np.float32),(lambda e:I if e else I[:,::-1])((np.cross(X(P)[I[:,1]]-X(P)[I[:,0]],X(P)[I[:,2]]-X(P)[I[:,0]])*X(N)[I[:,0]]).sum()>0).astype(np.int32); print(t['n'],'level',lv,len(P),'corners',len(I),'triangles',flush=True)
        np.savez(f'{OUT}/car{i}.npz',**D)
        if os.environ.get('SHAPE'): continue
        C,A,M,G,O=pictures(s,lownormals(D['P0'],D['N0'],D['U0'],D['I0'],t['L'])); im=lambda a:Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8))
        im(toS(C)).save(f'{OUT}/car{i}.png'); im(A).save(f'{OUT}/car{i}_a.png'); im(M).save(f'{OUT}/car{i}_m.png'); im(G[...,::-1]*.5+.5).save(f'{OUT}/car{i}_n.png'); im(O).save(f'{OUT}/car{i}_o.png'); im(s.film).save(f'{OUT}/car{i}_d.png')
    json.dump([dict(n=t['n'],L=t['L'],W=t['W'],H=Shape(t).H,wh=t['wh'],wr=t['wr'],belt=t['belt'],ws=t['ws'],rw=t['rw']) for t in T],open(OUT+'/cars.json','w')); W={}
    for k in range(3): W.update({f'{a}{k}':b for a,b in zip('PNKI',wheel(k))})
    W.update({f'{a}F':b for a,b in zip('PNKI',wheel(0,True))}); np.savez(OUT+'/wheels.npz',**W)
