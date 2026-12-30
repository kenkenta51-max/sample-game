"""Row houses, built part by part at real sizes: sashes, sills, mouldings, shopfronts, gutters, dormers, chimneys."""
import math, numpy as np
from geo import *
PLASTER=[0xd9ccb2,0xd8b793,0xc99a7c,0xc4c6bf,0xaebbbd,0xd6c48e,0xb9a794,0xe0d8c8,0xa3b09f,0xcda695,0xb7bfc6,0xcfae7e]
PAINT=[0x25392f,0x18232f,0x4a2020,0x26292e,0x54482f,0x5e6f68,0x1f3b49,0x6d2e23,0x3d3f3a,0x7a6a4f]
FRAME=[0xddd8cc,0xd2cdbf,0xe4e1d8,0xc9c6bb]
WHITE=np.array([1.,1.,1.]); IRON=lin(0x1c1e20); ZINC=lin(0x7f8486); STONE=lin(0xb9b0a0); LEAD=lin(0x6b6f72)
SIGNS=['Café Lune','BAKERY','Fleuriste','BOOKS & PAPER','Gelateria','THE CORNER DELI','Tailor & Sons','Pâtisserie','RECORDS','Bistro du Port','HARDWARE','Vintage','Wine Cellar','BARBER','Atelier Nord','GROCER']
ROOM=[0,1,2,3,1,4,5,1,3,0,6,5,4,7,6,4]            # which photographed-style interior sits behind each shop window
class R:
    def __init__(s,seed): s.g=np.random.default_rng(seed)
    def __call__(s): return float(s.g.random())
    def pick(s,l): return l[int(s.g.random()*len(l))]
    def u(s,a,b): return a+(b-a)*float(s.g.random())
def style(r):
    t=r(); k='plaster' if t<.36 else 'stucco' if t<.44 else 'brick_a' if t<.60 else 'brick_b' if t<.70 else 'brick_c' if t<.80 else 'brick_p' if t<.88 else 'stone'
    v=r.u(.86,1.1); col=dict(brick_a=WHITE*v,brick_b=np.array([1.,.92,.86])*v*1.15,brick_c=WHITE*v*1.05,stone=np.array([.97,.94,.88])*v).get(k)
    if col is None: col=lin(r.pick(PLASTER))*(1. if k!='brick_p' else .92)*r.u(.9,1.05)
    br=k.startswith('brick')
    return dict(k=k,col=col,brick=br,frame=lin(r.pick(FRAME)) if r()<.75 else lin(r.pick(PAINT)),paint=lin(r.pick(PAINT)),sash=r()<.55,shut=(not br) and r()<.6,trim=STONE*r.u(.85,1.15) if br else np.minimum(1,col*1.12+.05),floors=2+int(r()*2.7),fh=r.u(2.95,3.35),mansard=r()<.6,head=r.pick(['flat','key','hood','ped','flat']),balcony=r()<.36,quoin=(k!='stone') and r()<.4,dentil=r()<.45,lean=r.u(-.006,.006),old=r())
def glass(w,x0,x1,y0,y1,z,kind,room,seed,det=0):
    """kind 0 dark flat, .5 lit flat, 1 shop"""
    P=[w.p(x0,y0,z),w.p(x1,y0,z),w.p(x1,y1,z),w.p(x0,y1,z)]; W,H=x1-x0,y1-y0; g=w.gl; g.P.append(P); g.N.append(np.broadcast_to(w.z,(4,3))); g.U.append([(0,0),(W,0),(W,H),(0,H)]); g.D.append((kind,room,seed,W,H)); c=w.chart
    if c is not None: b=c.info['y0']; g.Ch.append(c.id); g.Lm.append([(x0,y0-b),(x1,y0-b),(x1,y1-b),(x0,y1-b)])
    else: g.Ch.append(-1); g.Lm.append([(0,0)]*4)
    g.K.append(w.g.chunk)
def window(w,x0,x1,y0,y1,S,r,dep=.19,lit=None,room=None):
    c=S['frame']*r.u(.82,1.); t=.062; z=-dep; W=x1-x0; lit=r()<.34 if lit is None else lit
    glass(w,x0+t,x1-t,y0+t,y1-t,z+.02,.5 if lit else 0.,8+int(r()*6) if room is None else room,r())
    for a,b in ((x0,x0+t),(x1-t,x1)): w.f('paint',a,b,y0,y1,z+.075,c); w.sx('paint',b if a==x0 else a,y0+t,y1-t,z+.02,z+.075,1 if a==x0 else -1,c,det=1)
    w.f('paint',x0+t,x1-t,y1-t,y1,z+.075,c); w.sy('paint',y1-t,x0+t,x1-t,z+.02,z+.075,-1,c,det=1); w.rbox('paint',x0,x1,y0-.005,y0+t*1.25,.11,c,z0=z,b=.02)
    m=(x0+x1)/2; mid=y0+(y1-y0)*(.5 if S['sash'] else .70)
    if S['sash']:
        w.box('paint',x0+t,x1-t,mid-.024,mid+.024,z+.02,z+.066,c,det=1); w.f('paint',x0+t,x1-t,mid-.024,mid+.024,z+.0665,c)
        for a in ([m] if W<1.25 else [x0+W/3,x0+2*W/3]): w.box('paint',a-.013,a+.013,y0+t,y1-t,z+.02,z+.045,c,det=1)
    else:
        w.box('paint',x0+t,x1-t,mid-.034,mid+.034,z+.02,z+.082,c,det=1); w.box('paint',m-.042,m+.042,y0+t,y1-t,z+.02,z+.080,c,det=0,under=False,sides=False)
        for a in (m-.042,m+.042): w.sx('paint',a,y0+t,y1-t,z+.02,z+.08,-1 if a<m else 1,c,det=1)
        for a,b in ((x0+t,m-.042),(m+.042,x1-t)): w.box('paint',a,b,y0+(mid-y0)*.5-.011,y0+(mid-y0)*.5+.011,z+.02,z+.043,c,det=1)
def reveal(w,k,col,x0,x1,y0,y1,dep):
    w.sx(k,x0,y0,y1,-dep,0,1,col); w.sx(k,x1,y0,y1,-dep,0,-1,col); w.sy(k,y1,x0,x1,-dep,0,-1,col); w.sy('trim',y0,x0,x1,-dep,.0,1,STONE*.9)
def wall_with(w,k,col,x0,x1,y0,y1,holes,dep=.19):
    x=x0
    for a,b,c,d in holes: w.f(k,x,a,y0,y1,0,col); w.f(k,a,b,y0,c,0,col); w.f(k,a,b,d,y1,0,col); reveal(w,k,col,a,b,c,d,dep); x=b
    w.f(k,x,x1,y0,y1,0,col)
def shutter(w,x0,x1,y0,y1,col,ang,left):
    """a louvred leaf hung on the reveal; `ang` is how far it stands off the wall"""
    W=x1-x0; h=w.sub(x0 if not left else x1,0,.012,(ang if not left else -ang)); a,b=(0,W) if not left else (-W,0); s=.055
    for p,q,u,v in ((a,a+s,y0,y1),(b-s,b,y0,y1),(a+s,b-s,y0,y0+.09),(a+s,b-s,y1-.07,y1),(a+s,b-s,(y0+y1)/2-.035,(y0+y1)/2+.035)): h.box('paint',p,q,u,v,0,.036,col,det=0 if (u,v)==(y0,y1) else 1)
    h.f('paint',a+s,b-s,y0,y1,.008,col*.45); n=int((y1-y0)/.075)
    for i in range(n):
        y=y0+.09+(y1-y0-.17)*(i+.5)/n
        if abs(y-(y0+y1)/2)<.05: continue
        h.g.quad('paint',[h.p(a+s,y-.030,.030),h.p(b-s,y-.030,.030),h.p(b-s,y+.022,.010),h.p(a+s,y+.022,.010)],h.z*.8+UP*.6,[h.uv('paint',a,y),h.uv('paint',b,y),h.uv('paint',b,y+.05),h.uv('paint',a,y+.05)],col,det=1)
def dress(w,x0,x1,y0,y1,S,r,main):
    """sill, surround and head of one opening"""
    c=S['trim']*r.u(.92,1.04); k='trim'; b=.10
    w.sweep(k,[(0,y0-.115),(.05,y0-.115),(.075,y0-.085),(.105,y0-.08),(.115,y0-.068),(.112,y0-.014),(.10,y0-.002),(0,y0+.006)],x0-b,x1+b,c)
    hd=S['head']
    if not S['brick'] or hd in('hood','ped'):
        for a,d in ((x0-b,x0),(x1,x1+b)): w.box(k,a,d,y0,y1,0,.03,c)
        w.box(k,x0-b,x1+b,y1,y1+.15,0,.032,c)
    else: w.box(k,x0-.14,x1+.14,y1,y1+.21,0,.022,c)
    if hd=='key': m=(x0+x1)/2; w.rbox(k,m-.085,m+.085,y1-.03,y1+.27,.07,c,b=.015)
    if main and hd in('hood','ped'):
        y=y1+.17; w.sweep(k,[(0,y),(.03,y),(.05,y+.04),(.11,y+.06),(.15,y+.10),(.16,y+.14),(0,y+.165)],x0-.17,x1+.17,c)
        for a in (x0-.115,x1+.035): w.rbox(k,a,a+.08,y-.19,y,.085,c,det=1)
        if hd=='ped':
            m=(x0+x1)/2; yb=y+.15; h=.30; zf=.05; A,B,T_=w.p(x0-.14,yb,zf),w.p(x1+.14,yb,zf),w.p(m,yb+h,zf); w.g.quad(k,[A,B,T_,T_],w.z,[w.uv(k,x0,0),w.uv(k,x1,0),w.uv(k,m,h),w.uv(k,m,h)],c); w.cover(x0-.1,x1+.1,yb,yb+h*.6)
            for a,q in ((x0-.19,1),(x1+.19,-1)):
                ln=math.hypot(m-a,h+.05); d=w.sub(a,yb-.01,0,0); e=(w.x*(m-a)+UP*(h+.05))/ln; nn=(UP*abs(m-a)-w.x*(h+.05)*q)/ln; P0=w.p(a,yb-.01,0); P1=P0+e*ln; u=[(0,0),(ln/2,0),(ln/2,.08),(0,.08)]
                def qd(o0,o1,n):
                    P=[P0+o0,P1+o0,P1+o1,P0+o1]; 
                    if np.cross(P[1]-P[0],P[2]-P[0])@n<0: P=[P[1],P[0],P[3],P[2]]
                    w.g.quad(k,P,n,u,c)
                qd(w.z*.15,w.z*.16+nn*.07,w.z); qd(nn*.07+w.z*0,nn*.07+w.z*.16,nn); qd(w.z*.0,w.z*.15,-nn)
def balcony(w,a,b,y,col,r):
    w.sweep('trim',[(0,y-.17),(.46,y-.17),(.50,y-.13),(.56,y-.11),(.60,y-.07),(.60,y-.015),(.585,y),(0,y+.006)],a,b,col)
    for x in (a+.14,b-.24):
        for i in range(4): w.box('trim',x,x+.10,y-.17-.085*(i+1),y-.17-.085*i,0,.40-.10*i,col,det=0 if i<2 else 1,under=True)
    h=.94; z=.545; t=.017
    for p,q in (((a+.03,y+h,.0),(a+.03,y+h,z)),((b-.03,y+h,.0),(b-.03,y+h,z))): w.cyl('metal',p,q,.018,.018,IRON,5)
    w.box('metal',a+.01,b-.01,y+h-.012,y+h+.016,z-.022,z+.022,IRON); w.box('metal',a+.02,b-.02,y+.085,y+.105,z-.01,z+.01,IRON); w.box('metal',a+.02,b-.02,y+.77,y+.788,z-.01,z+.01,IRON,det=1)
    n=int((b-a)/.115)
    for i in range(n+1):
        x=a+.03+(b-a-.06)*i/n; w.cyl('metal',(x,y+.01,z),(x,y+h,z),.0075,.0075,IRON,3)
        if i<n:
            xm=x+(b-a-.06)/n/2; s=.040
            for q in range(6): t0,t1=q*math.pi/3,(q+1)*math.pi/3; w.cyl('metal',(xm+s*math.cos(t0),y+.83+s*math.sin(t0),z),(xm+s*math.cos(t1),y+.83+s*math.sin(t1),z),.0055,.0055,IRON,3,det=1)
    for x in (a+.03,b-.03):
        for i in range(1,5): w.cyl('metal',(x,y+.01,z*i/5),(x,y+h,z*i/5),.0075,.0075,IRON,3)
def steps(w,a,b,gap):
    n=math.ceil((gap-.05)/.17)
    for i in range(max(0,n)): w.rbox('trim',a-.05*i,b+.05*i,-.17*(i+1)-.3,-.17*i-.02,min(.9,.32+.27*i),STONE*.8,b=.02)
def panelled(w,x0,x1,y0,y1,z,col,k='paint'):
    """a raised-and-fielded panel"""
    if x1-x0<.12 or y1-y0<.12: return
    b=.03
    for q in ((x0,x1,y0,y0+b),(x0,x1,y1-b,y1),(x0,x0+b,y0+b,y1-b),(x1-b,x1,y0+b,y1-b)): w.box(k,*q,z,z+.014,col,det=1)
    w.box(k,x0+.075,x1-.075,y0+.075,y1-.075,z,z+.010,col*1.05,det=1)
def door(w,x0,x1,y0,y1,z,col,r,glazed,room=0,seed=0.):
    t=.10; m=(x0+x1)/2
    if glazed:
        w.box('paint',x0,x0+t,y0,y1,z,z+.045,col); w.box('paint',x1-t,x1,y0,y1,z,z+.045,col); w.box('paint',x0+t,x1-t,y0,y0+.36,z,z+.045,col); w.box('paint',x0+t,x1-t,y1-t,y1,z,z+.045,col); panelled(w,x0+t+.02,x1-t-.02,y0+.05,y0+.33,z+.045,col); glass(w,x0+t,x1-t,y0+.36,y1-t,z+.02,1.,room,seed)
        w.cyl('metal',(x1-t/2,y0+.85,z+.09),(x1-t/2,y0+1.25,z+.09),.013,.013,lin(0x9a7a3c),6)
    else:
        w.f('paint',x0,x1,y0,y1,z+.045,col)
        for a,b in ((x0+.09,m-.035),(m+.035,x1-.09)):
            for c,d in ((.14,.72),(.84,1.42),(1.54,y1-y0-.12)): panelled(w,a,b,y0+c,y0+d,z+.045,col)
        w.box('metal',x1-.10,x1-.055,y0+1.0,y0+1.04,z+.045,z+.10,lin(0xa88844)); w.box('metal',m-.12,m+.12,y0+.76,y0+.80,z+.045,z+.052,lin(0xa88844),det=1)
def awning(w,W0,y1,col,r):
    d=r.u(1.05,1.45); drop=r.u(.5,.72); a,b=.10,W0-.10; y0=y1-drop; n=max(6,int((b-a)/.26)); pale=lin(0xcfc6b0); nn=w.z*drop+UP*d; nn/=np.linalg.norm(nn); vd=.20; plain=r()<.3
    for i in range(n):
        p=a+(b-a)*i/n; q=a+(b-a)*(i+1)/n; c=col if (i%2==0 or plain) else pale; sg=2
        for j in range(sg):
            t0,t1=j/sg,(j+1)/sg; sag=lambda t:-.055*4*t*(1-t); pt=lambda x,t:w.p(x,y1+(y0-y1)*t+sag(t),.05+d*t); u=[(p,t1*1.4),(q,t1*1.4),(q,t0*1.4),(p,t0*1.4)]
            P=[pt(p,t1),pt(q,t1),pt(q,t0),pt(p,t0)]; w.g.quad('fabric',P,nn,u,c); w.g.quad('fabric',[P[1],P[0],P[3],P[2]],-nn,u,c*.9)
        for sd in (1,-1):
            z=.05+d+.002*sd; P=[w.p(p,y0-vd*.72,z),w.p(q,y0-vd*.72,z),w.p(q,y0,z),w.p(p,y0,z)]; w.g.quad('fabric',P if sd>0 else [P[1],P[0],P[3],P[2]],w.z*sd,[(p,0),(q,0),(q,.2),(p,.2)],c)
            m=(p+q)/2; P=[w.p(p,y0-vd*.72,z),w.p(m,y0-vd,z),w.p(q,y0-vd*.72,z),w.p(q,y0-vd*.72,z)]; w.g.quad('fabric',P if sd>0 else [P[2],P[1],P[0],P[0]],w.z*sd,[(p,0),(m,-.06),(q,0),(q,0)],c)
    for x in (a+.02,b-.02): w.cyl('metal',(x,y0,.05+d),(x,y0-.12,.05),.011,.011,IRON,5)
    w.cyl('metal',(a,y0,.05+d),(b,y0,.05+d),.014,.014,IRON,5); w.box('metal',a,b,y1-.02,y1+.10,.02,.12,col*.6)
def shopfront(w,W0,H,S,r,sg,aw,opt):
    P=S['paint']*r.u(.9,1.25); z=.10; e=.30; room=ROOM[sg]; sd0=r(); fy=H-.80; dw=1.02
    dx=e+.10 if opt['up']<0 else W0-e-.10-dw if opt['up']>0 else (W0-dw)/2
    if opt['fall']: steps(w,dx,dx+dw,opt['fall']*((dx+dw/2) if opt['up']<0 else (W0-dx-dw/2))/W0)
    for a in (0,W0-e):
        w.box('paint',a,a+e,.0,.30,-.1,z+.055,P*.85); w.box('paint',a+.02,a+e-.02,.30,H-.42,-.1,z+.02,P); panelled(w,a+.05,a+e-.05,.42,H-1.0,z+.02,P)
        for i,q in enumerate((.10,.15,.20,.23)): w.box('paint',a+.02,a+e-.02,H-.86+.11*i,H-.75+.11*i,-.1,z+q,P,det=0)
    w.box('paint',e,W0-e,fy,H-.14,-.1,z+.06,P,under=True); w.sweep('paint',[(z+.0,H-.17),(z+.09,H-.17),(z+.11,H-.13),(z+.19,H-.10),(z+.25,H-.06),(z+.26,H-.02),(-.02,H+.01)],-.03,W0+.03,P)
    w.sweep('paint',[(z+.05,fy-.03),(z+.085,fy-.025),(z+.09,fy+.005),(z+.05,fy+.03)],e,W0-e,P,caps=False)
    sw=min(W0-1,4.2); sx=(W0-sw)/2; row=sg/16; w.f('signs',sx,sx+sw,fy+.06,fy+.06+sw/4.2*.50,z+.066,P,uv=[(0,1-row-1/16+.004),(1,1-row-1/16+.004),(1,1-row-.004),(0,1-row-.004)])
    def glaze(a,b):
        if b-a<.3: return
        w.box('paint',a,b,0,.56,-.1,z,P); w.sweep('paint',[(z,.52),(z+.05,.525),(z+.06,.55),(z+.04,.58),(-.02,.59)],a,b,P,caps=False); nb=max(1,round((b-a)/1.35)); glass(w,a,b,.56,fy,.02,1.,room,sd0+(.0 if a<dx else .37))
        for i in range(nb+1): x=a+(b-a)*i/nb; w.box('paint',x-.026,x+.026,.56,fy,.0,z-.015,P,under=False)
        for i in range(nb): panelled(w,a+(b-a)*i/nb+.06,a+(b-a)*(i+1)/nb-.06,.12,.46,z,P)
        w.box('paint',a,b,fy-.56,fy-.51,.0,z-.02,P)
    glaze(e,dx); glaze(dx+dw,W0-e); w.sx('paint',dx,0,fy,-.78,z,1,P); w.sx('paint',dx+dw,0,fy,-.78,z,-1,P); w.sy('paint',fy,dx,dx+dw,-.78,z,-1,P*.8); w.sy('pave',.03,dx,dx+dw,-.78,z+.1,1,WHITE*.9); w.f('trim',dx,dx+dw,-.02,.03,z+.1,STONE*.7); door(w,dx,dx+dw,.03,fy,-.80,P,r,True,room,sd0+.6)
    if aw is not None: awning(w,W0,fy+.03,aw,r)
    elif r()<.65:                                                       # swan-neck lamps over the fascia
        n=max(2,int(W0/2.2))
        for i in range(n):
            x=W0*(i+.5)/n; w.cyl('metal',(x,H-.03,z+.2),(x,H+.17,z+.34),.010,.010,IRON,5); w.cyl('metal',(x,H+.17,z+.34),(x,H+.08,z+.52),.010,.010,IRON,5); w.cyl('metal',(x,H+.10,z+.50),(x,H-.02,z+.57),.03,.085,IRON,8)
    if r()<.55:                                                          # hanging sign
        x=.16 if r()<.5 else W0-.16; y=H+.55; w.cyl('metal',(x,y+.42,0),(x,y+.42,.86),.012,.012,IRON,5); w.cyl('metal',(x,y+.72,0),(x,y+.43,.55),.008,.008,IRON,4); q=w.sub(x-.02,y-.18,.20,0); 
        for s_,d in ((0.,-1),(.04,1)):
            a,b,c,f_=q.p(s_,0,0),q.p(s_,0,.60),q.p(s_,.52,.60),q.p(s_,.52,0); w.g.quad('paint',[a,b,c,f_] if d<0 else [b,a,f_,c],w.x*d,[(0,0),(.6,0),(.6,.52),(0,.52)],P)
            m=[q.p(s_+.004*d,.16,.05),q.p(s_+.004*d,.16,.55),q.p(s_+.004*d,.36,.55),q.p(s_+.004*d,.36,.05)]; U=[(.12,1-row-1/16+.004),(.88,1-row-1/16+.004),(.88,1-row-.004),(.12,1-row-.004)]; w.g.quad('signs',m if d<0 else [m[1],m[0],m[3],m[2]],w.x*d,U,P)
        for q0 in ((0,.0),(.60,.0)): q.sx('paint',.02,0,.52,q0[0]-.01,q0[0]+.01,1,P*.7,det=1)
def rainpipe(w,x,H,r):
    c=(ZINC if r()<.6 else lin(0x4a4d4c))*r.u(.8,1.1); w.cyl('metal',(x,-.1,.075),(x,H-.35,.075),.043,.043,c,8); w.cyl('metal',(x,H-.35,.075),(x,H-.05,.22),.043,.043,c,8); w.box('metal',x-.10,x+.10,H-.42,H-.22,.0,.17,c)
    for y in np.arange(1.6,H-1,1.9): w.box('metal',x-.06,x+.06,y,y+.035,0,.13,c*.8,det=1)
def facade(w,W0,S,r,opt):
    G=opt['ground']; H=G+S['floors']*S['fh']; bays=max(1,round(W0/2.5)); bw=W0/bays; ww=min(1.14,bw-.95); k,col=S['k'],S['col']; T=S['trim']
    base='stone' if not S['brick'] and k!='stone' else k; w.f(base,0,W0,-opt['drop'],0,.02,STONE*1.2 if base!=k else col*.92)
    if opt['shop']: shopfront(w,W0,G,S,r,opt['sign'],opt['aw'],opt)
    else:
        dr=None if opt.get('nodoor') else 0 if opt['up']<0 else bays-1 if opt['up']>0 else int(r()*bays); holes=[]
        for i in range(bays): c=(i+.5)*bw; holes.append((c-.56,c+.56,.0,2.72) if i==dr else (c-ww/2,c+ww/2,.98,2.88))
        wall_with(w,k,col,0,W0,0,G,holes)
        pl=lambda a,b: w.sweep('trim',[(0,0),(.05,0),(.05,.46),(.035,.50),(0,.515)],a,b,STONE*.9,caps=True) if b-a>.05 else None
        if dr is None: pl(0,W0)
        else: pl(0,holes[dr][0]-.14); pl(holes[dr][1]+.14,W0)
        for i,h in enumerate(holes):
            if i==dr:
                door(w,h[0],h[1],0,2.16,-.21,S['paint'],r,False); w.box('paint',h[0],h[1],2.16,2.23,-.2,-.10,S['frame']); glass(w,h[0]+.04,h[1]-.04,2.23,2.70,-.17,.5,8+int(r()*6),r())
                for a in (h[0]-.16,h[1]): w.box('trim',a,a+.16,0,2.72,0,.06,T); w.box('trim',a-.01,a+.17,0,.26,0,.085,T); w.box('trim',a-.01,a+.17,2.60,2.72,0,.09,T)
                w.sweep('trim',[(0,2.72),(.07,2.72),(.07,2.90),(.10,2.93),(.20,2.97),(.24,3.03),(.24,3.07),(0,3.12)],h[0]-.24,h[1]+.24,T); w.rbox('trim',h[0]-.12,h[1]+.12,-.1,.02,.34,STONE*.8,b=.02)
                if opt['fall']: steps(w,h[0]-.1,h[1]+.1,opt['fall']*((h[0]+.55) if opt['up']<0 else (W0-h[0]-.55))/W0)
                if r()<.7: x=h[1]+.34; w.box('metal',x-.03,x+.03,1.95,2.2,0,.03,IRON); w.cyl('metal',(x,2.12,.02),(x,2.12,.14),.01,.01,IRON,4); w.cyl('metal',(x,2.02,.15),(x,2.2,.15),.055,.075,IRON,6); 
            else: window(w,*h,S,r); dress(w,*h,S,r,False)
        if r()<.35: x=r.pick([.35,W0-.55]); w.box('metal',x-.16,x+.16,.62,1.02,0,.09,lin(0x8d8f88)*r.u(.6,1))      # meter box
    w.sweep('trim',[(0,G-.05),(.03,G-.045),(.05,G-.0),(.10,G+.04),(.135,G+.08),(.135,G+.13),(.10,G+.15),(0,G+.175)],0,W0,T)
    for f in range(S['floors']):
        y0=G+f*S['fh']; tall=f==0 and S['balcony']; hs=[]; sh=1-.10*(f==S['floors']-1)
        for i in range(bays): c=(i+.5)*bw; hs.append((c-ww/2,c+ww/2,y0+(.24 if tall else .84),y0+.84+(S['fh']-1.28)*sh))
        wall_with(w,k,col,0,W0,y0,y0+S['fh'],hs)
        for h in hs:
            window(w,*h,S,r); dress(w,*h,S,r,f==0)
            if S['shut'] and (bw-ww)/2>.5:
                a=0. if r()<.72 else r.u(.15,.9); lw=ww*.5
                if S['old']>.82 and r()<.12: pass
                else: shutter(w,h[1]+.03,h[1]+.03+lw,h[2]+.01,h[3]-.01,S['paint']*1.5,a,False)
                shutter(w,h[0]-.03-lw,h[0]-.03,h[2]+.01,h[3]-.01,S['paint']*1.5,0. if r()<.8 else r.u(.1,.7),True)
            if tall: balcony(w,h[0]-.26,h[1]+.26,y0+.18,T,r)
            elif r()<.17: opt['flowers'].append((w.p((h[0]+h[1])/2,h[2]+.02,.14),w.x.copy(),w.z.copy(),ww-.08,w.g.chunk))
        if f and S['head']!='ped' and S['dentil']: w.sweep('trim',[(0,y0+.02),(.045,y0+.03),(.06,y0+.07),(.045,y0+.11),(0,y0+.12)],0,W0,T)
    if S['quoin']:
        n=int((H-G-.4)/.30)
        for i in range(n):
            l=.36 if i%2 else .24; y=G+.24+i*.30
            for a,b in ((0,l),(W0-l,W0)): w.rbox('trim',a,b,y+.008,y+.292,.026,T*(.94+.12*((i*7)%5)/5),b=.012)
    # eaves: frieze, dentils, cornice, gutter
    w.sweep('trim',[(0,H-.46),(.03,H-.45),(.045,H-.42),(.03,H-.39),(.03,H-.20),(.06,H-.18)],0,W0,T,caps=False)
    if S['dentil']:
        n=int(W0/.24)
        for i in range(n): x=(i+.5)*W0/n; w.box('trim',x-.055,x+.055,H-.24,H-.12,.02,.15,T,det=1)
    w.sweep('trim',[(.02,H-.18),(.08,H-.17),(.10,H-.12),(.19,H-.09),(.25,H-.03),(.33,H+.0),(.35,H+.05),(.35,H+.10),(-.02,H+.13)],-.02,W0+.02,T); gc=ZINC*.8
    w.sweep('metal',[(.33,H+.05),(.37,H+.03),(.44,H+.04),(.48,H+.09),(.485,H+.15),(.47,H+.155)],0,W0,gc,caps=True)
    if r()<.75: rainpipe(w,W0-.13 if r()<.5 else .13,H,r)
    return H
def roof(w,W0,H,D,S,r,sides=True):
    sl=np.array([1.,1.,1.])*r.u(.75,1.05); top=H+.12
    if S['mansard']:
        h=2.35; i=1.15; n=w.z*.88+UP*.47; n/=np.linalg.norm(n); m=METRES['slate']; nx=max(1,round(W0/2))
        nd=max(1,round(W0/3.1)); 
        for q in range(nx): a=W0*q/nx; b=W0*(q+1)/nx; w.g.quad('slate',[w.p(a,H+.1,.0),w.p(b,H+.1,.0),w.p(b,H+h,-i),w.p(a,H+h,-i)],n,[(a/m,0),(b/m,0),(b/m,2.55/m),(a/m,2.55/m)],sl)
        for q in range(nd):
            c=(q+.5)*W0/nd; d=w.sub(c-.64,H+.42,-.10); T=S['trim']; 
            for a,b,y0,y1 in ((0,.17,0,1.62),(1.11,1.28,0,1.62),(.17,1.11,0,.12),(.17,1.11,1.42,1.62)): d.f('trim',a,b,y0,y1,0,T)
            reveal(d,'trim',T,.17,1.11,.12,1.42,.10); window(d,.17,1.11,.12,1.42,S,r,dep=.10); d.rbox('trim',.08,1.20,.05,.12,.08,T)
            d.sx('slate',0,0,1.62,-1.15,0,-1,sl); d.sx('slate',1.28,0,1.62,-1.15,0,1,sl); d.sweep('trim',[(0,1.55),(.05,1.56),(.07,1.62),(.13,1.66),(.14,1.71),(0,1.73)],-.08,1.36,T); pk=.34
            A,B,C_=d.p(-.08,1.72,.02),d.p(1.36,1.72,.02),d.p(.64,1.72+pk,.02); d.g.quad('trim',[A,B,C_,C_],d.z,[(0,0),(.6,0),(.3,.2),(.3,.2)],T)
            for a,q2 in ((-.14,1),(1.42,-1)): P0=d.p(a,1.70,.16); P1=d.p(.64,1.72+pk+.03,.16); b0=-d.z*1.5; nn=np.cross(P1-P0,b0); nn=nn/np.linalg.norm(nn); nn=nn if nn[1]>0 else -nn; Q=[P0,P1,P1+b0,P0+b0]; Q=Q if np.cross(Q[1]-Q[0],Q[2]-Q[0])@nn>0 else [Q[1],Q[0],Q[3],Q[2]]; d.g.quad('metal',Q,nn,[(0,0),(.6,0),(.6,1),(0,1)],LEAD); e=-UP*.07; Q=[P0+e,P1+e,P1,P0]; Q=Q if q2>0 else [Q[1],Q[0],Q[3],Q[2]]; d.g.quad('trim',Q,d.z,[(0,0),(.5,0),(.5,.04),(0,.04)],T)
        top=H+h; w.sweep('metal',[(-i+.0,top-.05),(-i+.07,top-.02),(-i+.09,top+.03),(-i+.04,top+.08),(-i-.1,top+.09)],0,W0,LEAD,caps=False)
        for x,d in ((0,-1),(W0,1)):
            w.sx('brick_a',x,H-.2,top,-D,-i,d,WHITE*.8); P=[w.p(x,H,.0),w.p(x,H,-i),w.p(x,top,-i),w.p(x,top,-i)]; P=P if d<0 else [P[1],P[0],P[2],P[2]]; P=P if np.cross(P[1]-P[0],P[2]-P[0])@(w.x*d)>0 else [P[1],P[0],P[2],P[2]]; w.g.quad('brick_a',P,w.x*d,[(0,0),(.7,0),(.7,1.5),(.7,1.5)],WHITE*.8)
        w.sy('metal',top,0,W0,-D,-i,1,LEAD*.7)
    else:
        k,col=S['k'],S['col']; w.box(k,0,W0,H+.1,H+.72,-.28,.0,col); w.sweep('trim',[(-.31,H+.72),(.05,H+.72),(.06,H+.75),(.055,H+.80),(-.12,H+.84),(-.32,H+.80),(-.31,H+.72)],-.02,W0+.02,S['trim']); w.sy('metal',H+.12,0,W0,-D,-.28,1,LEAD*.6)
    if r()<.8:
        x=.15 if r()<.5 else W0-1.35; zc=-D*r.u(.28,.5); w.box('brick_a',x,x+1.2,H,top+1.2,zc-.55,zc,WHITE*r.u(.7,1)); w.sweep('brick_a',[(zc,top+1.02),(zc+.05,top+1.03),(zc+.05,top+1.16),(zc-.6,top+1.2)],x-.05,x+1.25,WHITE*.7,caps=False)
        q=w.sub(x,0,zc-.28)
        for o in (.22,.6,.98): q.cyl('fabric',(o,top+1.2,0),(o,top+1.62,0),.11,.085,lin(0x9a5a3a)*r.u(.7,1.1),9)
    if r()<.25:                                                          # aerial
        x=W0*r.u(.3,.7); q=w.sub(x,top,-2.4); q.cyl('metal',(0,0,0),(0,1.9,0),.014,.012,ZINC,4)
        for i in range(5): q.cyl('metal',(-.28+.03*i,1.75-.11*i*.6,-.25+.12*i),(.28-.03*i,1.75-.11*i*.6,-.25+.12*i),.004,.004,ZINC,3)
