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
     handR=dict(pos=A(.86,.31,.041),pole=A(.55,-.7,.45),fingers=d*.75+t*.65+np.array([0,0,-.12]),palm=(0.1,0,-1),curl=.12),
     handL=dict(pos=A(.12,-.02,1.00),pole=A(.1,-.9,.9),fingers=-d*.75-t*.1+np.array([0,0,.35]),palm=d*.2-t*.8+np.array([0,0,-.6]),curl=.35),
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

def carve():
    # left turn: hips over the toes, chest folded to the inside, left glove brushing the road
    d=bd(0.);t=np.array([-d[1],d[0],0]);zt=.125
    A=lambda a,b,z:d*a+t*b+np.array([0,0,z])
    return dict(yaw=0.,
     pelvis=A(-.10,.13,.445),pelvis_rot=(d*.50+t*.72+np.array([0,0,-.55]),d*.45+t*.50+np.array([0,0,.62])),
     chest_rot=(d*.62+t*.50+np.array([0,0,-.72]),d*.42+t*.86+np.array([0,0,.25])),
     head_rot=(d*1.+t*.34+np.array([0,0,-.06]),d*.08+t*.12+np.array([0,0,1.])),
     handL=dict(pos=A(.03,.795,.036),pole=A(-.45,.55,.75),fingers=d*.55+t*.60+np.array([0,0,-.12]),palm=(0,.1,-1),curl=.14),
     handR=dict(pos=A(.30,-.05,.92),pole=A(.0,-.55,.60),fingers=d*.55-t*.55+np.array([0,0,.35]),palm=(-.2,.3,-.8),curl=.30),
     footR=dict(pos=A(.27,-.03,zt+.075),pole=A(.80,.62,.55),dir=t*.80+d*.60,up=(0,0,1)),
     footL=dict(pos=A(-.27,-.05,zt+.100),pole=A(.02,.95,.25),dir=t*.95+d*.3+np.array([0,0,-.28]),up=t*.28+np.array([0,0,1.]),toe=.28))
FPS=24;NF=288          # 0-8 s: crouch and right-hand slide.  8-12 s: left-hand carve
def carveamt(t):return ease((t-8.1)/.9)*(1-ease((t-10.9)/.95))
def ease(x):x=np.clip(x,0,1);return x*x*x*(x*(x*6-15)+10)
def amt(t):          # 0 crouch, 1 slide
    return ease((t-1.9)/1.0)*(1-ease((t-5.9)/1.1))
def lerp(a,b,s):
    if isinstance(a,dict):return {k:lerp(a[k],b[k],s) if k in b else a[k] for k in a}
    if isinstance(a,tuple):return tuple(np.asarray(x,float)*(1-s)+np.asarray(y,float)*s for x,y in zip(a,b)) if np.ndim(a[0]) else np.asarray(a,float)*(1-s)+np.asarray(b,float)*s
    return a*(1-s)+b*s
def bump(t,a,b,c):   # 0 at a, 1 at b, 0 at c
    return ease((t-a)/(b-a))*(1-ease((t-b)/(c-b)))
def rz(v,a):
    ca,sa=c(a),s(a);v=np.asarray(v,float);return np.array([v[0]*ca-v[1]*sa,v[0]*sa+v[1]*ca,v[2]])
def at(t):
    if t>=8.:return at_left(t)
    T0=tuck(0.);S=slide(0.)
    for q in(T0,S):
        for f in('footL','footR'):q[f].setdefault('toe',0.)
        for f in('handL','handR'):q[f].setdefault('shrug',.35)
    w=2*np.pi*t/8
    s_=amt(t);sh=amt(t+.20);sc=amt(t+.05);sa=amt(t-.16);sp=amt(t+.08);sr=ease((t-1.93)/1.0)*(1-ease((t-5.62)/.95))   # look, hips, chest, then the arms
    P=lerp(T0,S,s_)
    for k,x in(('pelvis',sp),('pelvis_rot',sp),('chest_rot',sc),('head_rot',sh),('handL',sa),('handR',sr)):P[k]=lerp(T0[k],S[k],x)
    b=lambda k,p,a:a*np.sin(k*w+p)
    wind=bump(t,.95,1.75,2.45);out=bump(t,5.7,6.75,7.75);hold=ease((t-2.6)/.6)*(1-ease((t-5.6)/.6));d=np.clip((t-2.7)/3.2,0,1);plant=bump(t,2.45,2.85,3.6)
    q=1-s_
    # hips: rise to unweight, sink into the slide, push off again on the way out
    P['pelvis']=P['pelvis']+np.array([.02*wind,-.03*wind,.055*wind+.050*out-.022*plant])+hold*np.array([.012*np.sin(2.1*np.pi*d),.014*np.sin(np.pi*d),-.010*np.sin(np.pi*d)])
    P['pelvis']=P['pelvis']+q*np.array([b(3,.6,.018),b(2,1.,.014),b(5,.2,.012)])+np.array([b(5,.3,.005),b(4,1,.006),b(11,0,.005)+b(29,0,.002)+s_*b(37,1,.0028)])
    # shoulders wind up against the turn, then lead it
    tw=-.30*wind+.10*out+q*b(3,.2,.07)+hold*(.05*np.sin(np.pi*d)+b(13,0,.008))
    P['chest_rot']=tuple(rz(v,tw) for v in P['chest_rot'])
    P['chest_rot']=(P['chest_rot'][0]+np.array([b(5,1,.02),b(6,0,.02),b(7,0,.02)+.10*out-.05*plant+s_*b(31,0,.007)]),P['chest_rot'][1])
    P['pelvis_rot']=tuple(rz(v,.35*tw) for v in P['pelvis_rot'])
    look=.10*wind+hold*.16*(d-.4)
    P['head_rot']=tuple(rz(v,look+q*b(2,.4,.09)) for v in P['head_rot'])
    P['head_rot']=(P['head_rot'][0]+np.array([0,0,b(8,0,.02)-.05*plant]),P['head_rot'][1]+np.array([b(3,1,.03),0,0]))
    # free arm: thrown up and back, floats, then swings through for balance
    arc=np.sin(np.pi*np.clip(sa,0,1))
    P['handL']['pos']=P['handL']['pos']+np.array([-.14,.07,.14])*arc+wind*np.array([.10,-.12,.10])+out*np.array([-.10,.05,.14])+hold*np.array([-.10*np.sin(np.pi*d),.09*(d-.5),-.05*np.sin(1.6*np.pi*d)])
    P['handL']['pos']=P['handL']['pos']+q*np.array([b(3,0,.03),b(2,1.2,.03),b(4,2,.045)])+np.array([b(6,0,.014),b(7,2,.014),b(9,1,.016)+b(23,.5,.005)])
    P['handL']['fingers']=P['handL']['fingers']+np.array([0,b(5,0,.10),b(7,1,.14)]);P['handL']['curl']=P['handL']['curl']+b(4,1,.08)+.12*out
    P['handR']['pos']=P['handR']['pos']+np.array([.05,-.04,.09])*np.sin(np.pi*np.clip(sr,0,1))+wind*np.array([-.08,-.06,.16])*q+out*np.array([.04,-.03,.10])*q
    P['handR']['pos']=P['handR']['pos']+(1-sr)*np.array([b(3,1,.03),b(2,2,.025),b(5,0,.035)])+sr*np.array([b(13,1,.005)-.02*np.sin(np.pi*d),b(17,2,.005)-.01*d,.0])
    P['handL']['soft']=.10
    return P

def at_left(t):
    T0=tuck(0.);S=carve()
    for q in(T0,S):
        for f in('footL','footR'):q[f].setdefault('toe',0.)
        for f in('handL','handR'):q[f].setdefault('shrug',.35)
    u=t-8.;w=2*np.pi*u/4;b=lambda k,p,a:a*np.sin(k*w+p);k_=carveamt(t);P=lerp(T0,S,k_);q=1-k_
    for k,x in(('pelvis',carveamt(t+.08)),('chest_rot',carveamt(t+.06)),('head_rot',carveamt(t+.22)),('handR',carveamt(t-.12)),('handL',carveamt(t-.02))):P[k]=lerp(T0[k],S[k],x)
    wind=bump(t,8.0,8.35,8.8);out=bump(t,10.95,11.5,11.98);hold=ease((t-8.9)/.4)*(1-ease((t-10.7)/.4));d=np.clip((t-9.)/2,0,1)
    P['pelvis']=P['pelvis']+np.array([0,-.02*wind,.035*wind+.035*out])+q*np.array([b(3,.6,.018),b(2,1.,.014),b(5,.2,.012)])+hold*np.array([.012*np.sin(2*np.pi*d),.012*np.sin(np.pi*d),b(5,0,.006)+b(15,0,.0025)])
    tw=.20*wind-.08*out+q*b(3,.2,.07)+hold*b(3,0,.03);P['chest_rot']=tuple(rz(v,tw) for v in P['chest_rot'])
    P['chest_rot']=(P['chest_rot'][0]+np.array([b(5,1,.02),b(6,0,.02),b(7,0,.015)]),P['chest_rot'][1]);P['head_rot']=tuple(rz(v,q*b(2,.4,.09)+hold*.06*np.sin(np.pi*d)) for v in P['head_rot'])
    P['handL']['pos']=P['handL']['pos']+np.array([.02,.06,.10])*np.sin(np.pi*k_)+q*np.array([b(3,0,.03),b(2,1.2,.03),b(4,2,.045)])+k_*np.array([b(7,1,.006)-.03*np.sin(np.pi*d),b(9,2,.006),0])
    P['handR']['pos']=P['handR']['pos']+np.array([.0,-.10,.06])*np.sin(np.pi*k_)+q*np.array([b(3,1,.03),b(2,2,.025),b(5,0,.035)])+k_*np.array([b(3,0,.03),b(2,1,.03),b(4,0,.03)])
    P['handR']['soft']=.10;return P
