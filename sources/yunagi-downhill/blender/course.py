"""The street in numbers: the same centre line, heights and junctions as world.js."""
import math, numpy as np
SUN_EL=12.88*math.pi/180; FINISH=742; KERB=5.4; FRONT=8.4; JUNCTIONS=[75,240,395,660]; SIDE=3.4; CORNER=6
def smooth(a,b,x):
    x=min(1,max(0,(x-a)/(b-a))); return x*x*(3-2*x)
def arc(s,a,b,c,d,R): return smooth(a,b,s)*(1-smooth(c,d,s))/R
def curv(s): return arc(s,125,143,170,188,55)-arc(s,286,300,328,342,40)+arc(s,438,450,468,480,27)-arc(s,538,553,583,598,48)
def slope(s):
    if s>700: return .058*(1-smooth(735,768,s))
    f=1
    for j in JUNCTIONS: f=min(f,smooth(6,26,abs(s-j)))
    return .016+.056*f
DS=.5; S0=-60; N=1960
px=np.zeros(N); pz=np.zeros(N); ph=np.zeros(N); py=np.zeros(N)
h=x=y=0.; z=float(-S0)
for i in range(N):
    s=S0+i*DS; px[i],pz[i],ph[i],py[i]=x,z,h,y
    h+=curv(s+DS/2)*DS; x+=math.sin(h)*DS; z-=math.cos(h)*DS; y-=slope(s+DS/2)*DS
py+=2.6-py[-1]
def _at(a,s):
    f=min(N-1.001,max(0,(s-S0)/DS)); i=int(f); return a[i]+(a[i+1]-a[i])*(f-i)
heading=lambda s:_at(ph,s)
road_y=lambda s:_at(py,s)
def on_road(s,u,h=0.):
    a=heading(s); return np.array([_at(px,s)+math.cos(a)*u,road_y(s)+h,_at(pz,s)+math.sin(a)*u])
crown=lambda u:-.0022*min(u*u,29)
def pave_h(s,u):
    a=abs(u)
    if a<KERB: return crown(u)
    if any(abs(s-j)<SIDE for j in JUNCTIONS): return crown(5.4)
    return .07+.012*(a-KERB)
def frame(sc,along,u):
    """a point in a side street: along the main road, u out to the side"""
    h=heading(sc); c=on_road(sc,0)
    return np.array([c[0]+math.cos(h)*u+math.sin(h)*along,road_y(sc)-slope(sc)*along,c[2]+math.sin(h)*u-math.cos(h)*along])
_az=heading(690)+6.5*math.pi/180
SUN=np.array([math.sin(_az)*math.cos(SUN_EL),math.sin(SUN_EL),-math.cos(_az)*math.cos(SUN_EL)])
_Q=767.5
def quay_at(a,u,y=0.):
    h=heading(_Q); O=on_road(_Q,0); return np.array([O[0]+math.cos(h)*u+math.sin(h)*a,O[1]+y,O[2]+math.sin(h)*u-math.cos(h)*a])
def noise(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float); i=np.floor(x); j=np.floor(y); a=x-i; b=y-j; u=a*a*(3-2*a); v=b*b*(3-2*b)
    def H(p,q):
        n=(p*127.1+q*311.7)%6283.185; t=np.sin(n)*43758.5453; return t-np.floor(t)
    return (H(i,j)*(1-u)+H(i+1,j)*u)*(1-v)+(H(i,j+1)*(1-u)+H(i+1,j+1)*u)*v
def fbm(x,y,o=4):
    a=.5; s=0
    for _ in range(o): s=s+a*noise(x,y); x=np.asarray(x)*2.03+17; y=np.asarray(y)*2.03+9; a*=.5
    return s/(1-.5**o)
