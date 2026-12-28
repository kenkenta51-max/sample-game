import numpy as np
c,s=np.cos,np.sin
def bd(yaw):return np.array([c(yaw),s(yaw),0.])
def slide(yaw=np.radians(12)):
    # x right, y travel, z up. board nose at +d. feet across the deck, chest folding toward the inside hand
    d=bd(yaw);t=np.array([-d[1],d[0],0]);zt=.125
    A=lambda a,b,z:d*a+t*b+np.array([0,0,z])
    return dict(yaw=yaw,
     pelvis=A(.12,.05,.395),pelvis_rot=(d*.35+t*.85+np.array([0,0,-.45]),d*.80+t*.12+np.array([0,0,.55])),
     chest_rot=(d*.10+t*.80+np.array([0,0,-.60]),d*.93+t*.16+np.array([0,0,.34])),
     head_rot=(d*.70+t*.75+np.array([0,0,-.12]),d*.42+t*.05+np.array([0,0,1.])),
     handR=dict(pos=A(.91,.33,.078),pole=A(.55,-.7,.45),fingers=d*.75+t*.65+np.array([0,0,-.12]),palm=(0.1,0,-1),curl=.12),
     handL=dict(pos=A(.10,.0,1.06),pole=A(.1,-.9,.9),fingers=-d*.75-t*.1+np.array([0,0,.35]),palm=d*.2-t*.8+np.array([0,0,-.6]),curl=.35),
     footR=dict(pos=A(.27,-.045,zt+.075),pole=A(.62,.75,.75),dir=t*.93+d*.38,up=(0,0,1)),
     footL=dict(pos=A(-.27,-.075,zt+.115),pole=A(-.05,.9,.12),dir=t*.85+d*.45+np.array([0,0,-.45]),up=t*.45+np.array([0,0,.9]),toe=.45))
def tuck(yaw=np.radians(88)):
    d=bd(yaw);t=np.array([-d[1],d[0],0]);zt=.125
    A=lambda a,b,z:d*a+t*b+np.array([0,0,z])
    return dict(yaw=yaw,
     pelvis=A(-.16,-.10,.60),pelvis_rot=(d*.70+t*.6+np.array([0,0,-.45]),d*.55+t*.2+np.array([0,0,.75])),
     chest_rot=(d*.75+t*.45+np.array([0,0,-.6]),d*.70+t*.18+np.array([0,0,.62])),
     head_rot=(d*1.+t*.1+np.array([0,0,-.05]),d*.12+np.array([0,0,1.])),
     handR=dict(pos=A(.42,-.30,.62),pole=A(.1,-.7,.5),fingers=d*.7-t*.3+np.array([0,0,-.35]),palm=(0,0,-1),curl=.3),
     handL=dict(pos=A(-.05,.52,.72),pole=A(-.3,.7,.6),fingers=d*.5+t*.6+np.array([0,0,-.2]),palm=(0,0,-1),curl=.3),
     footR=dict(pos=A(.27,-.03,zt+.075),pole=A(.75,.65,.6),dir=t*.75+d*.65,up=(0,0,1)),
     footL=dict(pos=A(-.27,-.05,zt+.085),pole=A(.05,.85,.35),dir=t*.95+d*.3+np.array([0,0,-.15]),up=t*.15+np.array([0,0,1.]),toe=.15))

FPS=24;NF=192
def ease(x):x=np.clip(x,0,1);return x*x*x*(x*(x*6-15)+10)
def amt(t):          # 0 crouch, 1 slide
    return ease((t-1.9)/1.0)*(1-ease((t-5.9)/1.1))
def lerp(a,b,s):
    if isinstance(a,dict):return {k:lerp(a[k],b[k],s) if k in b else a[k] for k in a}
    if isinstance(a,tuple):return tuple(np.asarray(x,float)*(1-s)+np.asarray(y,float)*s for x,y in zip(a,b)) if np.ndim(a[0]) else np.asarray(a,float)*(1-s)+np.asarray(b,float)*s
    return a*(1-s)+b*s
def at(t):
    T0=tuck(0.);S=slide(0.)
    for q in(T0,S):
        for f in('footL','footR'):q[f].setdefault('toe',0.)
        for f in('handL','handR'):q[f].setdefault('shrug',.35)
    w=2*np.pi*t/8
    s=amt(t);sh=amt(t+.12);sa=amt(t-.10);sp=amt(t+.06)      # hips lead, arms trail
    P=lerp(T0,S,s);
    P['pelvis']=lerp(T0['pelvis'],S['pelvis'],sp);P['pelvis_rot']=lerp(T0['pelvis_rot'],S['pelvis_rot'],sp)
    P['head_rot']=lerp(T0['head_rot'],S['head_rot'],sh);P['handL']=lerp(T0['handL'],S['handL'],sa)
    arc=np.sin(np.pi*np.clip(sa,0,1));P['handL']['pos']=P['handL']['pos']+np.array([-.12,.05,.16])*arc
    P['handR']['pos']=P['handR']['pos']+np.array([.05,-.04,.10])*np.sin(np.pi*s)
    # life: breathing, balance and road buzz (all periodic over 8 s)
    b=lambda k,p,a:a*np.sin(k*w+p)
    P['pelvis']=P['pelvis']+np.array([b(5,.3,.008),b(4,1,.010),b(11,0,.006)+b(29,0,.0025)])
    P['handL']['pos']=P['handL']['pos']+np.array([b(6,0,.022),b(7,2,.020),b(9,1,.026)+b(23,.5,.006)])
    P['handR']['pos']=P['handR']['pos']+(1-s)*np.array([b(5,1,.02),b(6,2,.018),b(9,0,.022)])+s*np.array([b(13,1,.006),b(17,2,.006),0])
    P['chest_rot']=(P['chest_rot'][0]+np.array([b(5,1,.02),b(6,0,.02),b(7,0,.02)]),P['chest_rot'][1])
    P['head_rot']=(P['head_rot'][0]+np.array([0,b(3,1,.05),b(8,0,.02)]),P['head_rot'][1])
    return P
