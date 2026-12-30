"""Geometry collector shared by everything that stands still in the town.
Large flat surfaces get their light from an atlas (Chart); small parts carry it per vertex."""
import numpy as np, math
def lin(h):
    c=np.array([(h>>16&255),(h>>8&255),h&255])/255.; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
LAYERS=['brick_a','brick_b','brick_c','brick_p','stone','plaster','plaster2','paint','slate','trim','pave','cobble','asphalt','metal','signs','props','fabric','stucco']
L={n:i for i,n in enumerate(LAYERS)}
METRES=dict(brick_a=1.5,brick_b=1.,brick_c=2.,brick_p=2.,stone=2.,plaster=2.,plaster2=3.2,paint=1.2,slate=3.,trim=2.16,pave=2.,cobble=1.6,asphalt=2.6,metal=1.5,signs=1.,props=1.,fabric=1.,stucco=1.8)
class Chart:
    """w x h metres of surface at `d` texels a metre; at(u,v) gives the point, normal is per point"""
    def __init__(s,w,h,d,at,kind,info=None): s.w,s.h,s.d,s.at,s.kind,s.info=w,h,d,at,kind,info or {}; s.pw=max(4,int(math.ceil(w*d))); s.ph=max(4,int(math.ceil(h*d))); s.rect=None; s.covers=[]
class Geo:
    def __init__(s): s.P=[];s.N=[];s.U=[];s.T=[];s.La=[];s.Lm=[];s.Ch=[];s.Det=[];s.K=[];s.chunk=0;s.em=[];s.charts=[]
    def quad(s,layer,P,N,U,tint,chart=-1,lm=None,det=0,em=0.):
        s.P.append(P); N=np.asarray(N,float); s.N.append(np.broadcast_to(N,(4,3)) if N.ndim==1 else N); s.U.append(U); s.T.append(tint); s.La.append(L[layer]); s.Ch.append(chart); s.Lm.append(lm if lm is not None else ((0,0),)*4); s.Det.append(det); s.K.append(s.chunk); s.em.append(em)
    def arrays(s): return dict(P=np.array(s.P,np.float32),N=np.array(s.N,np.float32),U=np.array(s.U,np.float32),T=np.array(s.T,np.float32),La=np.array(s.La,np.uint8),Ch=np.array(s.Ch,np.int32),Lm=np.array(s.Lm,np.float32),Det=np.array(s.Det,np.uint8),K=np.array(s.K,np.int16),em=np.array(s.em,np.float32))
class Glass:
    def __init__(s): s.P=[];s.N=[];s.U=[];s.D=[];s.Ch=[];s.Lm=[];s.K=[]
    def arrays(s): return dict(P=np.array(s.P,np.float32),N=np.array(s.N,np.float32),U=np.array(s.U,np.float32),D=np.array(s.D,np.float32),Ch=np.array(s.Ch,np.int32),Lm=np.array(s.Lm,np.float32),K=np.array(s.K,np.int16))
UP=np.array([0.,1.,0.])
class Wall:
    """a wall's own frame: x along, y up, z out towards the street"""
    def __init__(s,g,gl,o,x,z,chart=None,seed=0.): s.g,s.gl=g,gl; s.o=np.asarray(o,float); s.x=np.asarray(x,float); s.z=np.asarray(z,float); s.chart=chart; s.off=seed; s.voff=(seed*.37)%1
    def p(s,x,y,z=0.): return s.o+s.x*x+UP*y+s.z*z
    def sub(s,x,y,z,rot=0.):
        c,n=math.cos(rot),math.sin(rot); return Wall(s.g,s.gl,s.p(x,y,z),s.x*c+s.z*n,s.z*c-s.x*n,None,s.off+x*1.7)
    def uv(s,k,a,b): m=METRES[k]; return ((a+s.off)/m,(b+s.voff)/m)
    def f(s,k,x0,x1,y0,y1,z,col,det=0,uv=None,em=0.):
        if x1-x0<1e-3 or y1-y0<1e-3: return
        P=[s.p(x0,y0,z),s.p(x1,y0,z),s.p(x1,y1,z),s.p(x0,y1,z)]; U=uv or [s.uv(k,x0,y0),s.uv(k,x1,y0),s.uv(k,x1,y1),s.uv(k,x0,y1)]
        c=s.chart
        if c is not None and abs(z)<.045 and x0>=-.01 and x1<=c.w+.01 and y0>=c.info['y0']-.01: s.g.quad(k,P,s.z,U,col,c.id,[(x0,y0-c.info['y0']),(x1,y0-c.info['y0']),(x1,y1-c.info['y0']),(x0,y1-c.info['y0'])],det)
        else: s.g.quad(k,P,s.z,U,col,det=det,em=em)
    def sx(s,k,x,y0,y1,z0,z1,d,col,det=0):
        if z1-z0<1e-3 or y1-y0<1e-3: return
        a,b,c,e=s.p(x,y0,z0),s.p(x,y0,z1),s.p(x,y1,z1),s.p(x,y1,z0); u=[s.uv(k,z0,y0),s.uv(k,z1,y0),s.uv(k,z1,y1),s.uv(k,z0,y1)]
        if d>0: s.g.quad(k,[b,a,e,c],s.x,[u[1],u[0],u[3],u[2]],col,det=det)
        else: s.g.quad(k,[a,b,c,e],-s.x,u,col,det=det)
    def sy(s,k,y,x0,x1,z0,z1,d,col,det=0):
        if z1-z0<1e-3 or x1-x0<1e-3: return
        n=max(1,int((x1-x0)/1.6)) if det==0 else 1
        for i in range(n):
            q0=x0+(x1-x0)*i/n; q1=x0+(x1-x0)*(i+1)/n
            a,b,c,e=s.p(q0,y,z0),s.p(q1,y,z0),s.p(q1,y,z1),s.p(q0,y,z1); u=[s.uv(k,q0,z0),s.uv(k,q1,z0),s.uv(k,q1,z1),s.uv(k,q0,z1)]
            if d>0: s.g.quad(k,[e,c,b,a],UP,[u[3],u[2],u[1],u[0]],col,det=det)
            else: s.g.quad(k,[a,b,c,e],-UP,u,col,det=det)
    def cover(s,x0,x1,y0,y1):
        if s.chart is not None: s.chart.covers.append((x0,x1,y0-s.chart.info['y0'],y1-s.chart.info['y0']))
    def box(s,k,x0,x1,y0,y1,z0,z1,col,det=0,under=True,sides=True):
        if z0<=.03 and z1>.02: s.cover(x0,x1,y0,y1)
        s.f(k,x0,x1,y0,y1,z1,col,det); d2=max(det,1) if (z1-z0<.05) else det
        if sides: s.sx(k,x0,y0,y1,z0,z1,-1,col,d2); s.sx(k,x1,y0,y1,z0,z1,1,col,d2)
        s.sy(k,y1,x0,x1,z0,z1,1,col,d2)
        if under: s.sy(k,y0,x0,x1,z0,z1,-1,col,d2)
    def sweep(s,k,prof,x0,x1,col,det=0,caps=True,step=1.7,ret=0.):
        """a moulding: profile points (z,y) from bottom to top, drawn along x; the edges are rounded by smooth normals.
        ret = how far the ends wrap back round a corner"""
        pr=np.array(prof,float); n=len(pr); fn=[]
        for i in range(n-1):
            d=pr[i+1]-pr[i]; q=np.array([d[1],-d[0]]); fn.append(q/(np.linalg.norm(q)+1e-9))
        vn=[]
        for i in range(n-1):
            a=fn[i]; p=fn[i-1] if i else a; q=fn[i+1] if i<n-2 else a
            u=a+p if a@p>.35 else a; v=a+q if a@q>.35 else a; vn.append((u/np.linalg.norm(u),v/np.linalg.norm(v)))
        z=[q[0] for q in prof]; y=[q[1] for q in prof]
        if min(z)<=.03: s.cover(x0,x1,min(y),max(y))
        m=max(1,int(round((x1-x0)/step))); acc=0.
        for i in range(n-1):
            (z0,y0),(z1,y1)=pr[i],pr[i+1]; l=math.hypot(z1-z0,y1-y0)
            if l<1e-4: continue
            N0=s.z*vn[i][0][0]+UP*vn[i][0][1]; N1=s.z*vn[i][1][0]+UP*vn[i][1][1]
            for j in range(m):
                a=x0+(x1-x0)*j/m; b=x0+(x1-x0)*(j+1)/m; e0=(-ret_z(z0,ret) if j==0 else 0); e1=(ret_z(z0,ret) if j==m-1 else 0); g0=(-ret_z(z1,ret) if j==0 else 0); g1=(ret_z(z1,ret) if j==m-1 else 0)
                s.g.quad(k,[s.p(a+e0,y0,z0),s.p(b+e1,y0,z0),s.p(b+g1,y1,z1),s.p(a+g0,y1,z1)],[N0,N0,N1,N1],[s.uv(k,a,acc),s.uv(k,b,acc),s.uv(k,b,acc+l),s.uv(k,a,acc+l)],col,det=det)
            acc+=l
        if caps:
            zb=min(0.,min(z))
            for x,d in ((x0,-1),(x1,1)):
                for i in range(n-1):
                    (z0,y0),(z1,y1)=pr[i],pr[i+1]
                    if y1-y0<1e-3 or max(z0,z1)-zb<.004: continue
                    x_=x+d*0.; P=[s.p(x_,y0,zb),s.p(x_,y0,z0),s.p(x_,y1,z1),s.p(x_,y1,zb)]; U=[s.uv(k,zb,y0),s.uv(k,z0,y0),s.uv(k,z1,y1),s.uv(k,zb,y1)]
                    if d>0: P=[P[1],P[0],P[3],P[2]]; U=[U[1],U[0],U[3],U[2]]
                    s.g.quad(k,P,s.x*d,U,col,det=max(det,0))
    def rbox(s,k,x0,x1,y0,y1,d,col,det=0,b=.012,z0=0.):
        """a board with worn, rounded long edges"""
        s.sweep(k,[(z0,y0),(z0+d-b,y0),(z0+d,y0+b),(z0+d,y1-b),(z0+d-b,y1),(z0,y1)],x0,x1,col,det)
    def cyl(s,k,a,b,r0,r1,col,n=8,det=0,cap=False):
        """a tapered rod between two points given in the wall's frame"""
        tube(s.g,k,s.p(*a),s.p(*b),r0,r1,col,n,det,cap)
def ret_z(z,ret): return max(0.,z) if ret else 0.
def tube(g,k,A,B,r0,r1,col,n=8,det=0,cap=False,seg=1):
    A=np.asarray(A,float); B=np.asarray(B,float); d=B-A; ln=np.linalg.norm(d); d=d/ln; e=np.cross(d,[1,0,0] if abs(d[0])<.8 else [0,0,1]); e/=np.linalg.norm(e); f=np.cross(d,e); m=METRES[k]
    for q in range(seg):
        A1=A+(B-A)*q/seg; B1=A+(B-A)*(q+1)/seg; ra=r0+(r1-r0)*q/seg; rb=r0+(r1-r0)*(q+1)/seg
        for i in range(n):
            a0=2*math.pi*i/n; a1=2*math.pi*(i+1)/n; n0=e*math.cos(a0)+f*math.sin(a0); n1=e*math.cos(a1)+f*math.sin(a1); c=2*math.pi*max(r0,r1)
            g.quad(k,[A1+n0*ra,A1+n1*ra,B1+n1*rb,B1+n0*rb],[n0,n1,n1,n0],[(i/n*c/m,ln*q/seg/m),((i+1)/n*c/m,ln*q/seg/m),((i+1)/n*c/m,ln*(q+1)/seg/m),(i/n*c/m,ln*(q+1)/seg/m)],col,det=det)
            if cap and q==seg-1: g.quad(k,[B+n0*r1,B+n1*r1,B,B],d,[(0,0),(.02,0),(.01,.02),(.01,.02)],col,det=det)
def add_mesh(g,k,V,N,UV,F,M,col,det=0):
    """bring in a triangle mesh (F: tri indices); triangles are stored as quads with a doubled corner"""
    R=M[:3,:3]; V=V@R.T+M[:3,3]; Rn=R/np.linalg.norm(R[:,0]); N=N@Rn.T
    for t in F:
        i=[t[0],t[1],t[2],t[2]]; g.quad(k,V[i],N[i],UV[i],col,det=det)
