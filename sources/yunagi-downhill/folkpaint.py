"""Passers-by, step 3: light meshes in three sizes, one picture sheet each for colour and relief, painted from the full shapes.
usage: folkpaint.py <folder> <n> [picture size]"""
import sys, numpy as np, bpy
from mathutils.bvhtree import BVHTree
from PIL import Image, ImageDraw, ImageFont
from folk import *
d,i=sys.argv[1],int(sys.argv[2]); S=int(sys.argv[3]) if len(sys.argv)>3 else 1024; c=CAST[i]; A=np.load(f'{d}/a{i}.npz'); X=np.load(f'{d}/b{i}.npz'); J={b:A['J'][j] for j,b in enumerate(P.BN)}; E={b:A['E'][j] for j,b in enumerate(P.BN)}; hz,yc,k=X['head']; kind,legs=c['kind'],c['legs']; male=c['body']['sex']=='male'; race=c['body']['race']; sit=c.get('sit')
part={}
for n in ('skin','eyes','hair','top','collar','bottom','shoes','bag','hat','glasses'):
    Z=X if n+'_v' in X else A if n+'_v' in A else None
    if Z is not None: part[n]=(Z[n+'_v'].astype(float),Z[n+'_t'].astype(int))
RECT=dict(face=(0,.70,.42,1.),skin=(0,.52,.42,.70),hair=(.42,.52,.72,1.),shoes=(.72,.80,1.,1.),bag=(.72,.62,1.,.80),hat=(.72,.62,1.,.80),collar=(.72,.53,.94,.62),eyes=(.94,.57,1.,.62),glasses=(.94,.53,1.,.57),top=(0,0,.55,.52),bottom=(.55,0,1.,.52))
BUD=dict(skin=(1900,380,110),eyes=(90,0,0),hair=(1100 if c['hair'] in('curly','long','bob') else 760,190,64),top=(1350,330,110),collar=(300,70,24),bottom=(850,220,80),shoes=(560,120,40),bag=(380,90,36),hat=(300,80,40),glasses=(150,0,0)); SID={n:j for j,n in enumerate(BUD)}
rng=np.random.default_rng(i+5)
def ngrid(s,seed): q=gaussian_filter(np.random.default_rng(seed).standard_normal((48,48,48)),s,mode='wrap'); return q/q.std()
_g={}
def noise(p,sc,seed):
    from scipy.ndimage import map_coordinates as mc
    if seed not in _g: _g[seed]=ngrid(1.1,seed)
    return mc(_g[seed],(np.asarray(p)*sc).T,order=1,mode='grid-wrap')
fbm=lambda p,sc,seed:noise(p,sc,seed)*.55+noise(p,sc*2.1,seed+1)*.3+noise(p,sc*4.3,seed+2)*.15
# ---- weights ----
from scipy.spatial import cKDTree
Vb,Wb=A['V'],A['W']; tk=cKDTree(Vb[np.unique(A['T'])]); wb=Wb[np.unique(A['T'])]
def weights(n,v,t):
    if n in('hat','glasses','eyes'): W=np.zeros((len(v),len(P.BN))); W[:,BI['head']]=1; return W
    dd,j=tk.query(v,k=6); w=1/(dd+.004); w/=w.sum(1,keepdims=True); W=np.einsum('nk,nkb->nb',w,wb[j])
    if n=='hair': q=ss(J['neck'][2]+.06*k,J['neck'][2]-.05*k,v[:,2])[:,None]; H=np.zeros_like(W); H[:,BI['head']]=1; C=np.zeros_like(W); C[:,BI['chest']]=1; return H*(1-q*.75)+C*q*.75
    if n=='bag':
        b=c.get('bag'); R=np.zeros_like(W); R[:,BI[dict(pack='chest',shoulder='hips',tote='handL')[b]]]=1
        if b=='tote': return R
        far=ss(.015,.045,dd[:,0])[:,None]; q=v[:,[0,2]]; q=(1. if b=='pack' else ss(J['hips'][2]+.16*k,J['hips'][2]+.10*k,v[:,2]))*np.ones(len(v)); q=q*(far[:,0] if b=='pack' else 1); return W*(1-q[:,None])+R*q[:,None]
    if n=='shoes': 
        for s in 'LR': m=(v[:,0]*(1 if s=='L' else -1)>0); f=ss(J['foot'+s][2]+.06*k,J['foot'+s][2]-.005,v[m,2])[:,None]; R=np.zeros((m.sum(),len(P.BN))); R[:,BI['foot'+s]]=f[:,0]; R[:,BI['shin'+s]]=1-f[:,0]; W[m]=R
        return W
    if n in('top','bottom','collar'):
        for b in ('handL','handR'): W[:,BI['farm'+b[-1]]]+=W[:,BI[b]]; W[:,BI[b]]=0
        for s in 'LR': W[:,BI['shin'+s]]+=W[:,BI['foot'+s]]; W[:,BI['foot'+s]]=0
        X_=P.spread(v,t,W,10); low=ss(J['hips'][2]+.02,J['thighL'][2]-.12*k,v[:,2]) if (n=='top' and c.get('hem',1)<.75) or c.get('bottom')=='skirt' and n=='bottom' else 0*v[:,0]; Y_=P.spread(v,t,W,90); q=low[:,None]; W=X_*(1-q)+Y_*q
        if (n=='top' and c.get('hem',1)<.75) or (n=='bottom' and c.get('bottom')=='skirt'):       # a skirt or coat follows both legs a little and never the knee sharply
            for s in 'LR': m_=W[:,BI['shin'+s]]*.55; W[:,BI['thigh'+s]]+=m_; W[:,BI['shin'+s]]-=m_
        return W
    return W
# ---- occlusion on the full shapes ----
allv=[];allt=[];o=0
for n,(v,t) in part.items(): allv.append(v); allt.append(t+o); o+=len(v)
g0=np.array([[-9,-9,-.021],[9,-9,-.021],[9,9,-.021],[-9,9,-.021]]); BV=BVHTree.FromPolygons(np.concatenate(allv+[g0]).tolist(),np.concatenate(allt+[np.array([[0,1,2],[0,2,3]])+o]).tolist()); RD=rng.standard_normal((40,3)); RD/=np.linalg.norm(RD,axis=1,keepdims=True)
def occ(v,n,m=18,far=.40):
    out=np.zeros(len(v)); rc=BV.ray_cast
    for a in range(len(v)):
        s=0.; w=0.; p=(v[a]+n[a]*.004).tolist(); cs=RD[(a*7)%22:(a*7)%22+m]@n[a]
        for r,q in zip(RD[(a*7)%22:(a*7)%22+m],cs):
            r_=r if q>0 else -r; q=abs(q); h=rc(p,r_.tolist(),far)[3]; w+=q; s+=q*(1. if h is None else min(1.,(h/far)**.7))
        out[a]=s/w
    return out
# the inside of the mouth and nose, and scalp under thick hair, are never seen
v,t=part['skin']; N_=P.vnorm(v,t); hd=v[:,2]>J['neck'][2]+.02
if 'hat' in part: v=v-N_*(.016*ss(part['hat'][0][:,2].min()+.004,part['hat'][0][:,2].min()+.022,v[:,2]))[:,None]; part['skin']=(v,t)
oc=np.ones(len(v)); w_=np.nonzero(hd)[0]; oc[w_]=occ(v[w_],N_[w_],18,.14); bad=(oc<.10)&(v[:,1]>v[hd&(v[:,2]<hz-.10*k)&(np.abs(v[:,0])<.012),1].min()+.036); t=t[~bad[t].all(1)]
if 'hair' in part: hk=BVHTree.FromPolygons(part['hair'][0].tolist(),part['hair'][1].tolist()); cv=np.zeros(len(v),bool); [cv.__setitem__(a,(lambda r:r[0] is not None and r[3]>.006)(hk.ray_cast((v[a]-N_[a]*.002).tolist(),N_[a].tolist(),.12))) for a in w_]; t=t[~cv[t].all(1)]
t=big(v,t,1 if 0 else 8); part['skin']=t
if not sit:                                  # trousers step back where the shirt covers them
    v,t=part['bottom']; tv=part['top'][0]; lo_=tv[np.abs(tv[:,0])<.2,2].min(); part['bottom']=(v-P.vnorm(v,t)*(.013*ss(lo_+.012,lo_+.035,v[:,2]))[:,None],t)
if c.get('bottom','trousers')=='trousers' and not (kind=='coat' and not male): v,t=part['shoes']; lw_=v[:,2].min(); part['shoes']=(v-P.vnorm(v,t)*(.012*ss(.060,.080,v[:,2]-lw_))[:,None],t)
# ---- light meshes and their place on the sheet ----
def mesh(n,v,t): bpy.ops.wm.read_factory_settings(use_empty=True); o=obj(n,v,t); bpy.context.view_layer.objects.active=o; o.select_set(True); return o
def dec(o,n):
    cnt=len(o.data.polygons)
    if n<cnt: m=o.modifiers.new('d','DECIMATE'); m.ratio=n/cnt; m.use_collapse_triangulate=True; bpy.ops.object.modifier_apply(modifier='d')
def grab(o):
    me=o.data; me.calc_loop_triangles(); v=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3); L=np.zeros(len(me.loop_triangles)*3,int); me.loop_triangles.foreach_get('loops',L); lv=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',lv); uv=np.zeros(len(me.loops)*2); me.uv_layers[0].data.foreach_get('uv',uv); return v,lv[L].reshape(-1,3),uv.reshape(-1,2)[L].reshape(-1,3,2)
def fit(uv,r): a,b=uv.reshape(-1,2).min(0),uv.reshape(-1,2).max(0); m=.006; return np.array([r[0]+m,r[1]+m])+(uv-a)/(b-a)*np.array([r[2]-r[0]-2*m,r[3]-r[1]-2*m])
mz0=Vb[np.unique([a for g in('helper-upper-teeth','helper-lower-teeth') for f in P.grp[g] for a in f])][:,2].mean(); LOD=[[],[],[]]; chin=J['neck'][2]-.035*k
for n,(v,t) in part.items():
    if n=='skin':      # the head on its own, unrolled like a label, so that the face has no seam
        cen=v[t].mean(1); hd=(cen[:,2]>chin)&(np.abs(cen[:,0])<.14*k); jobs=[('face',*[a for a in (lambda u:(v[u[0]],u[1].reshape(-1,3)))(np.unique(t[hd],return_inverse=True))],.56),('skin',*[a for a in (lambda u:(v[u[0]],u[1].reshape(-1,3)))(np.unique(t[~hd|(cen[:,2]<chin+.02)],return_inverse=True))],.44)]
    else: jobs=[(n,v,t,1.)]
    for q,vv,tt,sh in jobs:
        b=BUD[n]; o=mesh(q,vv,tt)
        if q=='face': g=o.vertex_groups.new(name='w'); f_=ss(-.0,.05,yc-vv[:,1])*ss(J['neck'][2]+.05,J['neck'][2]+.09,vv[:,2]); f_=np.maximum(f_,1.25*ss(.036,.022,np.hypot(vv[:,0],(vv[:,2]-mz0)*1.3))*(vv[:,1]<yc-.05)); [g.add([int(a)],float(max(.04,1-.75*f_[a])),'REPLACE') for a in range(len(vv))]; m=o.modifiers.new('d','DECIMATE'); m.vertex_group='w'; m.vertex_group_factor=1.; m.ratio=min(1,b[0]*sh/len(tt)); bpy.ops.object.modifier_apply(modifier='d')
        else: dec(o,int(b[0]*sh))
        if q=='face':
            me=o.data; me.uv_layers.new(name='u'); lv=np.zeros(len(me.loops),int); me.loops.foreach_get('vertex_index',lv); w=np.zeros(len(me.vertices)*3); me.vertices.foreach_get('co',w); w=w.reshape(-1,3); az=np.arctan2(w[:,0],-(w[:,1]-yc-.015)); u=az[lv].reshape(-1,3); u=np.where((u.max(1)-u.min(1)>np.pi)[:,None]&(u<0),u+2*np.pi,u); u=u*2.5/(1+1.5*np.abs(u)/np.pi); zz=w[lv,2].reshape(-1,3); me.uv_layers[0].data.foreach_set('uv',np.stack([(u+3.35)/6.7,(zz-chin+.03)/(hz-chin+.04)],-1).astype(np.float32).ravel())
        else: bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(72 if n in('top','bottom') else 62),island_margin=.012); bpy.ops.object.mode_set(mode='OBJECT')
        for l in range(3):
            if l and not b[l]: continue
            if l: dec(o,int(b[l]*sh))
            a,f,uv=grab(o)
            if l==0: base=(uv.reshape(-1,2).min(0),uv.reshape(-1,2).max(0)); base=(np.array([0.,0.]),np.array([1.,1.])) if q=='face' else base
            r=RECT[q]; m=.006; uv=np.array([r[0]+m,r[1]+m])+(uv-base[0])/(base[1]-base[0])*np.array([r[2]-r[0]-2*m,r[3]-r[1]-2*m]); LOD[l].append((q,n,a,f,uv))
# ---- paint ----
lin=lambda h:np.array([(((h>>s)&255)/255)**2.2 for s in (16,8,0)])
tone=sum(w*np.array(dict(caucasian=(.56,.315,.215),asian=(.53,.325,.21),african=(.115,.054,.032))[r]) for r,w in race.items()); HAIR=np.array(c['hue']); old=c['body'].get('old',0)
line=lambda x,w:np.exp(-(x/w)**2); inr=lambda x,a,b,s=.0015:C01((x-a)/s+.5)*C01((b-x)/s+.5)
STY=dict(shirt=0,knit=1,tee=2,denim=3,coat=4,hoodie=5,blazer=6)[kind]
ec=X['eyec']; teeth=Vb[np.unique([a for g in('helper-upper-teeth','helper-lower-teeth') for f in P.grp[g] for a in f])]; fr=part['skin'][0]; q=fr[(np.abs(fr[:,0])<.012)&(fr[:,2]>chin+.05*k)&(fr[:,2]<ec[0,2])]; nose=q[q[:,1].argmin()]; mz=teeth[:,2].mean()+.001; front=fr[(np.abs(fr[:,0])<.006)]; 
def armpos(p):
    """which arm, how far down it (0 shoulder, 1 elbow, 2 wrist)"""
    r=np.full(len(p),9.); m=np.zeros(len(p))
    g_=np.zeros(len(p))
    for s in 'LR':
        a,b,e=J['uarm'+s],J['farm'+s],J['hand'+s]
        for o,q,off in ((a,b,0),(b,e,1)): x=q-o; l=np.linalg.norm(x); u=C01((p-o)@x/l/l*1.0); dd=np.linalg.norm(p-o-u[:,None]*x,axis=1); z=dd<r; r=np.where(z,dd,r); m=np.where(z,u+off,m); ax_=x/l; s1=np.cross(ax_,[0,1,0]); s1/=np.linalg.norm(s1); s2=np.cross(ax_,s1); q_=p-o; g_=np.where(z,np.arctan2(q_@s1,q_@s2),g_)
    armpos.g=g_; return r,m
def paint(q,p,n):
    """colour, share of the wearer's own cloth colour (0 none .5 top 1 legs), roughness, height in metres"""
    N=len(p); x,y,z=p.T; ax=np.abs(x); C=np.ones((N,3))*.7; sel=np.zeros(N); r=np.full(N,.85); h=np.zeros(N); frn=n[:,1]<0
    def put(m,col,s=None,ro=None):
        nonlocal C,sel,r
        m=C01(m); C=C*(1-m[:,None])+np.asarray(col)*m[:,None]
        if s is not None: sel=np.where(m>.5,s,sel)
        if ro is not None: r=r*(1-m)+ro*m
    if q in('face','skin'):
        C[:]=tone; C*=(1+.05*fbm(p,60,11)+.035*noise(p,260,14))[:,None]; r[:]=.52; red=np.array([1.12,.80,.76]) if tone[0]>.3 else np.array([1.10,.92,.88]); mul=lambda m,cc:put_mul(m,cc)
        def put_mul(m,cc): nonlocal C; C=C*(1+(np.asarray(cc)-1)*C01(m)[:,None])
        h+=.00012*noise(p,420,15)
        if q=='face':
            for e in ec:
                dx,dz=x-e[0],z-e[2]; f=ss(.03,.0,y-e[1]); sg=np.sign(e[0]); ou=dx*sg
                put_mul(line(np.hypot(dx,dz*1.35),.021*k)*.55*f,(.80,.70,.70)); br=dz-.0205*k-(.0035*k*np.cos(ou/(.020*k)*1.2)); wd=np.interp(ou,[-.020*k,-.012*k,.008*k,.024*k],[.0030,.0046,.0036,.0012])*k*(1.25 if male else .75); bm=line(br,wd)*inr(ou,-.019*k,.025*k,.006)*f; bm*=C01(.86+.14*noise(np.c_[x*3,y,z],160,16)); put(bm*.85,HAIR*.75+.003); lid=line(dz-.0062*k+ (ou/(.017*k))**2*.0052*k,.0011*k)*inr(ou,-.015*k,.017*k,.003)*f; put(lid*(.55 if male else .85),(.012,.008,.007)); put_mul(line(dz-.0105*k+(ou/(.018*k))**2*.004*k,.0010*k)*inr(ou,-.014*k,.016*k,.004)*f*.6,(.6,.5,.48))
                put_mul(line(np.hypot(dx-sg*.012*k,z-nose[2]-.002),.022*k)*(.55 if male else .75)*ss(.05,.0,y-e[1]),red)
            put_mul(line(np.linalg.norm(p-nose,axis=1),.014*k)*.8,red); put_mul(ss(.062*k,.075*k,ax)*ss(.07,.0,np.abs(z-ec[0,2]+.02))*.6,red)
            lw=.0245*k; u=C01(ax/lw); up=.0072*k*(1-u**2.2)*(1-.16*line(ax,.003*k)); lo_=.0088*k*(1-u**2); lz=z-mz; f=ss(.05,.0,y-nose[1]-.012); lip=inr(lz,-lo_,up,.0016)*(ax<lw*1.02)*f; put_mul(lip*(.75 if male else .95),(1.0,.56,.55) if tone[0]>.3 else (1.05,.66,.66)); put_mul(line(lz+.0008,.0011*k)*(ax<lw*1.05)*f*.8,(.35,.25,.25)); h-=.0006*line(lz+.0008,.0013*k)*(ax<lw)*f; r-=.14*lip
            jaw=ss(ec[0,2]-.040*k,ec[0,2]-.062*k,z)*ss(.065*k,.03*k,y-nose[1]-.02)*(1-lip); jaw=np.maximum(jaw,ss(ec[0,2]-.03*k,ec[0,2]-.06*k,z)*ss(.0,-.025,y-yc)*(ax>.045*k))*ss(chin+.01,chin+.035,z)
            if male and not c.get('beard'): put_mul(jaw*(.32 if tone[0]>.3 else .15)*(.8+.3*noise(p,330,17)),(.62,.64,.68))
            if c.get('beard'): f2=ss(.075,.02,y-nose[1]-.012); mus=ss(.002*k,.007*k,lz)*ss(.021*k,.013*k,lz+.10*ax)*ss(.036*k,.026*k,ax)*f2; bd=C01(np.maximum(jaw*np.maximum(ss(-.006*k,-.014*k,lz),ss(.026*k,.038*k,ax)),mus)*(1-lip)); fz=noise(p*[1,1,.55],210,18); put(C01(bd*(1.0+.22*fz)-.06)*.92,HAIR*1.2+.006,ro=.8); h+=.0008*bd*fz
            if old: h+=-.0008*old*line(np.sin((z*1.0+.12*ax**2/.06)*360),.35)*ss(ec[0,2]+.028*k,ec[0,2]+.04*k,z)*ss(.05,.03,ax)*ss(.05,.0,y-nose[1]-.03); put_mul(line(np.hypot((ax-.024*k-(mz+.028*k-z)*.35)*2.2,(z-mz-.012*k)*.5),.008*k)*old*.7*f,(.72,.62,.6))
            if c.get('hair')=='bald': put(ss(.42,.5,(z-hz+.225*k)/(.225*k))*ss(.95,.72,(z-hz+.225*k)/(.225*k))*ss(.35,.0,-(y-yc)/(.1*k))*(.55+.3*noise(np.c_[x,y,z*.3],300,19)),HAIR*.8*np.array([1.05,1.,.92]))
            if 'hair' in part: dd=cKDTree(part['hair'][0]).query(p)[0]; root=C01(ss(.011,.001,dd)*1.1+.35*noise(np.c_[x,y*.6,z*.5],420,20)*ss(.012,.002,dd)-.05); put(root*(1. if HAIR.max()<.15 else .75)*((z>ec[0,2]+.02*k)|(y>nose[1]+.075*k)),HAIR*.75)
        else:
            rr_,am_=armpos(p); hn_=np.min([np.linalg.norm(p-J['hand'+s]-(E['hand'+s]-J['hand'+s])*f_,axis=1) for s in 'LR' for f_ in (0,.6,1.2,1.8)],axis=0); under=(rr_>.075*k)&(hn_>(.14 if sit else .085)*k)&(z<J['chest'][2]+.06*k)&(z>J['thighL'][2]-(.10 if sit else .02)*k)      # what a gap in the clothes would show is cloth as well
            put(under*(z>J['hips'][2]+.02*k),(.40,.40,.40),.5,.9); put(under*(z<=J['hips'][2]+.02*k),(.40,.40,.40),1.,.9)
            for s in 'LR':
                hd_=np.linalg.norm(p-J['hand'+s]-(E['hand'+s]-J['hand'+s])*.9,axis=1); put_mul(line(hd_,.05*k)*.45,red); put_mul(line(np.linalg.norm(p-J['shin'+s],axis=1),.06)*.35,red)
    elif q=='eyes':
        for e in ec: a=np.arccos(C01(-(p-e)[:,1]/np.linalg.norm(p-e,axis=1))); m=np.abs(x-e[0])<.02; col=np.array((.72,.68,.64)); put(m*1.,col,ro=.08); put(m*ss(.56,.50,a),(.10,.055,.025) if tone[0]<.4 or i%2 or 'caucasian' not in race else (.09,.14,.17)); put(m*line(a-.52,.05),(.02,.015,.012)); put(m*ss(.24,.20,a),(.003,.003,.003))
        C*=(1-.55*ss(.002,.007,z-ec[0,2]))[:,None]
    elif q=='hair':
        s1=noise(np.c_[x*1.6,y*.5,z*.30],210,21); s2=noise(np.c_[x*1.6,y*.6,z*.35],420,22); s2=noise(p,230,22) if c['hair'] in('curly','crop') else s2; C[:]=HAIR; C*=np.clip(1+(.38 if HAIR.max()<.15 else .20)*s1+(.30 if HAIR.max()<.15 else .15)*s2,.35,2.2)[:,None]; r[:]=.7; h+=.0007*s1+.0005*s2
        if i==8: pass
    elif q=='top' or q=='collar':
        sel[:]=.5; C[:]=.80; rr,am=armpos(p); ga=armpos.g*.055; arm=(am>.12)&(ax>abs(J['uarmL'][0])*.98)&(rr<.13*k); wri=(2-am)*np.linalg.norm(J['handL']-J['farmL']); hemz=part['top'][0][:,2].min(); hm=z-hemz-(0 if not sit else 9.); bod=~arm; wv=noise(p,520,23); az=np.arctan2(x,-(y-J['chest'][1])); fx=x; col=q=='collar'
        cuff=c.get('sleeve','long')=='long'; cu=np.where(arm,wri if cuff else (c['slen']-am)*np.linalg.norm(J['farmL']-J['uarmL']),9.)
        stitch=lambda dd,w=.0009:line(dd,w)
        if kind=='shirt':
            r[:]=.8; C*=(1+.03*wv)[:,None]; pat=i%3
            if pat==0: st=line((np.where(arm,ga,x if not col else az*.07)%.024)-.012,.0021); C*=(1+.55*st)[:,None]; C*=.72
            else: a1=((x%.036)<.012); b1=((z%.036)<.012); C*=(1-.20*a1-.20*b1)[:,None]
            if not col: pl=inr(x,-.016,.016)*frn*bod; h+=.0012*pl; C*=(1-.25*stitch(np.abs(x)-.0125)*frn*bod)[:,None]; bt=np.hypot(x,((z-J['neck'][2]+.02)%.088)-.044); put(ss(.0055,.0045,bt)*frn*bod,(.72,.70,.64),0.,.3); h+=.0015*ss(.0056,.004,bt)*frn*bod-.0012*ss(.0014,.0008,np.abs(np.hypot(bt,0)-.0))*0; pk=np.maximum(np.abs(x-.085*k)-.052*k,np.abs(z-J['chest'][2]-.035*k)-.060*k)*1.; h+=.0009*ss(.001,-.001,pk)*frn*bod; C*=(1-.3*stitch(pk+.003)*frn*bod)[:,None]; yk=z-J['chest'][2]-.13*k; h-=.0010*line(yk,.002)*(~frn)*bod; C*=(1-.25*line(yk,.002)*(~frn)*bod)[:,None]
            h-=.0014*line(cu-.055,.0022); h+=.0008*(cu<.055)*(cu>-.02); C*=(1-.25*stitch(cu-.058)-.2*stitch(cu-.006))[:,None]; C*=(1-.3*stitch(hm-.010))[:,None]
        elif kind=='knit':
            ang=np.where(arm,ga,az*.155); rib=np.sin(ang*2*np.pi/.0125); ry=np.where(arm,wri,z); vk=np.abs(((ang/.0125*2)%1)-.5); wale=line(((ry-vk*.008)%.0105)-.0052,.0026); low=(hm<.055)&bod|(cu<.055)|col; h+=np.where(low,.0014*rib,.0010*np.abs(rib)-.0008*wale); C*=np.where(low,.86+.14*rib,.90+.10*np.abs(rib)-.14*wale)[:,None]; cb=(np.abs(np.abs(x)-.075*k)-.0)*1.; ph=(z%.085)/.085*2*np.pi; tw=np.maximum(line(cb-.010*np.sin(ph)*1.-.0,.007),line(cb+.010*np.sin(ph),.007))*bod*frn*(~low); h+=.0035*tw; C*=(1+.10*tw-.16*line(np.abs(cb)-.024,.003)*bod*frn*(~low))[:,None]
        elif kind=='tee':
            r[:]=.85; C*=(1+.03*wv)[:,None]; h-=.0009*(line(hm-.022,.0012)+line(cu-.020,.0012)); C*=(1-.22*(stitch(hm-.022)+stitch(hm-.018)+stitch(cu-.020)+stitch(cu-.016)))[:,None]
            if i==8: C[:]=.80; st=((z if True else 0)%.030)<.0125; st=np.where(arm,((am*.28)%.030)<.0125,st); put(st*1.*(~col if isinstance(col,bool) and False else 1.)*(0. if col else 1.),(.045,.055,.085),0.)
            elif not col: t_=np.hypot(x,(z-J['chest'][2]-.03*k)); put(ss(.075*k,.073*k,t_)*ss(-.03,-.028,z-J['chest'][2]-.03*k)*frn*bod*.9,(.55,.16,.06),0.); put(inr((z-J['chest'][2]-.03*k)%.016,.0,.0065,.001)*inr(z-J['chest'][2]-.03*k,-.075*k,-.034*k)*(ax<np.sqrt(np.maximum((.078*k)**2-(z-J['chest'][2]-.03*k)**2,0)))*frn*bod*.9,(.75,.72,.66),0.)
        elif kind in('denim',):
            r[:]=.88; tw=np.sin((x+z+y)*2*np.pi/.0032); C[:]=.62; C*=(1+.10*tw+.16*fbm(p,18,24))[:,None]; sd=lambda dd:line(dd-.004,.0008)+line(dd+.004,.0008); O=(.55,.27,.08); pl=inr(x,-.018,.018)*frn*bod*(not col); h+=.0016*pl; put(stitch(np.abs(x)-.0145)*frn*bod*(.0 if col else .8),O,0.); bt=np.hypot(x,((z-J['neck'][2]+.02)%.082)-.041); put(ss(.0072,.006,bt)*frn*bod*(not col),(.42,.33,.22),0.,.28); h+=.0022*ss(.0075,.005,bt)*frn*bod*(not col)
            for g in (-1,1):
                pk=np.maximum(np.abs(x-g*.082*k)-.052*k,np.abs(z-J['chest'][2]-.045*k)-.055*k); fl=np.maximum(np.abs(x-g*.082*k)-.053*k,np.abs(z-J['chest'][2]-.082*k)-.020*k+.10*np.abs(x-g*.082*k)); mm=frn*bod*(not col); h+=(.0009*ss(.001,-.001,pk)+.0014*ss(.001,-.001,fl))*mm; put((stitch(pk+.003)+stitch(fl+.003))*.75*mm,O,0.); vs=x-g*(.060*k+.18*(z-hemz)*.3); put(sd(vs)*(z<J['chest'][2]-.01*k)*.6*mm,O,0.); h-=.0010*line(vs,.0025)*(z<J['chest'][2]-.01*k)*mm
            yk=z-J['chest'][2]-.095*k; h-=.0014*line(yk,.0025)*bod*(not col); put(sd(yk)*.6*bod*(not col),O,0.); h+=.0014*((hm<.045)&bod|(cu<.050)); put((sd(hm-.045)*bod+sd(cu-.050))*.6,O,0.); wear=line(hm-.044,.006)*bod+line(cu-.002,.006)+(ss(.60,.0,np.abs(am-1.))*arm*.35); C*=(1+.45*C01(wear*(.6+.5*fbm(p,40,25))))[:,None]
        elif kind=='hoodie':
            r[:]=.95; C*=(1+.05*noise(p,330,26)+.05*fbm(p,30,27))[:,None]; h+=.0004*noise(p,330,26); mm=frn*bod*(not col); pk=np.maximum(np.abs(x)-.150*k+.32*np.maximum(z-hemz-.12*k,0),np.abs(z-hemz-.145*k)-.085*k); h+=.0026*ss(.002,-.002,pk)*mm; C*=(1-.3*stitch(pk+.006,.0012)*mm-.45*line(pk,.0022)*mm)[:,None]; rib=np.sin(np.where(arm,ga,az*.16)*2*np.pi/.007); low=(hm<.055)&bod|(cu<.055); low=low&(not col); h+=.0011*rib*low; C*=np.where(low,.88+.10*rib,1.)[:,None]; h-=.002*(line(hm-.057,.003)*bod+line(cu-.057,.003))*(not col)
            for g in (-1,1): cd=np.hypot(x-g*(.030*k+.006*np.sin(z*40)),0*z); on=inr(z,J['neck'][2]-.20*k,J['neck'][2]+.02*k)*mm; put(ss(.0042,.0030,cd)*on,(.72,.70,.66),0.); h+=.0035*ss(.0045,.002,cd)*on; put(ss(.0052,.004,np.maximum(cd,np.abs(z-J['neck'][2]+.205*k)-.006))*mm,(.5,.5,.5),0.,.25)
        else:
            co=kind=='coat'; r[:]=.92; C*=(1+.055*noise(p,420,28)+.025*fbm(p,25,29))[:,None]; h+=(.00025 if co else .00012)*noise(p,420,28)
            if kind=='blazer': hb=np.sin((x+np.abs(((z/.012)%2)-1)*.010)*2*np.pi/.006); C*=(1+.08*hb)[:,None]
            if not col:
                nz=J['neck'][2]+.02*k; vz=J['chest'][2]+(-.02 if not co else .06)*k; mm=frn*bod; op=(.075*k if not co else .060*k)*C01((z-vz)/(nz-vz)); inn=ss(.001,-.001,ax-op)*(z>vz)*mm; shirt=(.62,.62,.60) if kind=='blazer' else (.20,.055,.045) if i==5 else (.10,.105,.12); put(inn,shirt,0.); h-=.006*inn
                if kind=='blazer': tw_=(.016+.10*np.maximum(nz-.03-z,0)*.25)*k; pass; bt=np.hypot(x,((z-nz)%.075)-.03); put(ss(.005,.004,bt)*inn,(.8,.8,.78),0.,.3); C*=(1-.3*line(x-.014,.0012)*inn)[:,None]
                elif i==5: C*=(1-.25*inn*line(np.sin(x*380+z*90),.4))[:,None]
                lw=(.060 if co else .048)*k; lap=np.maximum(ax-op-lw*np.interp((z-vz)/(nz-vz),[0,.55,.72,.74,1.],[.10,1.05,1.25,.80,.95]),op-ax); lm=ss(.001,-.001,lap)*(z>vz)*(z<nz+.04)*mm; h+=.0030*lm; C*=(1-.35*line(lap,.0022)*(z>vz)*mm)[:,None]
                sh=.012*k if not co else .055*k; edge=x-sh*1.; h+=.0016*ss(.001,-.001,-edge)*0; h-=.0022*line(edge,.0022)*(z<vz)*mm; C*=(1-.45*line(edge,.0016)*(z<vz)*mm)[:,None]
                bz=np.array([vz-.012*k,vz-.115*k]) if not co else vz-np.arange(4)*.115*k
                for b_ in bz:
                    for g in ((0,) if not co else (-1,1)): dd=np.hypot(x-(g*.055*k if co else 0.),z-b_); rb_=.0115 if co else .0085; put(ss(rb_,rb_-.0015,dd)*mm,(.045,.030,.020) if co else (.035,.03,.028),0.,.25); h+=.0030*ss(rb_,rb_-.003,dd)*mm-.0012*ss(.004,.002,dd)*mm
                pz=J['hips'][2]+(.02 if not co else -.02)*k
                for g in (-1,1): fl=np.maximum(np.abs(x-g*.105*k)-.068*k,np.abs(z-pz+.06*(ax-.10*k))-.024*k); h+=.0026*ss(.0015,-.0015,fl)*mm; C*=(1-.35*line(fl,.0022)*mm)[:,None]
                if kind=='blazer': fl=np.maximum(np.abs(x-.085*k)-.048*k,np.abs(z-J['chest'][2]-.045*k-.10*(x-.085*k))-.008*k); h-=.0012*line(fl,.0015)*mm; C*=(1-.4*line(fl,.0015)*mm)[:,None]
                if co: C*=(1-.4*line(x,.0016)*(~frn)*(z<J['hips'][2]))[:,None]
                if i==5: bl=z-J['spine'][2]-.05*k; bm=ss(.021*k,.0195*k,np.abs(bl))*bod; h+=.0035*bm; C*=(1-.35*line(np.abs(bl)-.0215*k,.0022)*bod)[:,None]; bk=np.maximum(np.abs(np.maximum(np.abs(x-.012)-.026*k,np.abs(bl)-.026*k))-.0045,0.); put(ss(.0012,0,bk)*mm,(.05,.03,.02),0.,.25)
                h-=.0012*line(cu-.04,.002); C*=(1-.3*line(cu-.004,.0015))[:,None]
            else: C*=(1-.25*line(np.sin(z*0),1)*0)[:,None]
        if col: C*=(1-.10)
        if kind in('shirt','denim') and col: C*=(1+.06*wv)[:,None]
    elif q=='bottom':
        sel[:]=1.; s_=np.where(x>0,1,-1); jh=J['hips'][2]; lower=part['bottom'][0][:,2].min(); hm=z-lower+(9 if sit else 0); cx=np.interp(z,[J['footL'][2],J['shinL'][2],J['thighL'][2]],[J['footL'][0],J['shinL'][0],J['thighL'][0]]); cy=np.interp(z,[J['footL'][2],J['shinL'][2],J['thighL'][2]],[J['footL'][1],J['shinL'][1],J['thighL'][1]]); lx,ly=ax-cx,y-cy; side=line(np.where(lx>0,ly,9.),.0035); ins=line(np.where((lx<0)&(z<J['thighL'][2]-.06),ly,9.),.0035)
        if sit: side=side*0; ins=ins*0; f_=n[:,2]>.2
        if legs=='jeans':
            r[:]=.88; tw=np.sin((x+z-y)*2*np.pi/.0032); C[:]=.60; fade=ss(.0,-.07,ly if not sit else -n[:,2]*.09)*ss(J['thighL'][2]+.02,J['thighL'][2]-.10,z if not sit else z*0)*ss(J['shinL'][2]-.12,J['shinL'][2]+.05,z if not sit else z*0+9); kn=line(np.linalg.norm(p-np.where(x[:,None]>0,J['shinL'],J['shinR']),axis=1),.11); C*=(1+.09*tw+.14*fbm(p,22,30)+.70*fade*(.8+.3*fbm(p,30,31))+.35*kn)[:,None]; O=(.50,.25,.075); put(line(np.where(lx>0,ly,9.)-.004,.0008)*.5*(not sit),O,0.); h+=.0016*side; h-=.0010*ins; C*=(1-.25*side-.2*ins+.25*side*fbm(p,90,32))[:,None]
            fly=(np.abs(x-.018*k-.10*np.maximum(jh-.02-z,0)*0)<.0009)&(z>J['thighL'][2]-.05)&frn; put(fly*.8,O,0.); put(inr(hm,.014,.0155,.0006)*.7,O,0.); h+=.0010*(hm<.016)
            for g in (-1,1): pb=np.maximum(np.abs(x-g*.085*k)-.062*k,np.abs(z-J['thighL'][2]-.015*k)-.070*k+.25*np.abs(x-g*.085*k)*(z<J['thighL'][2])); bk=(~frn)*(not sit); h+=.0013*ss(.001,-.001,pb)*bk; put((line(pb+.003,.0008)+line(pb+.009,.0008))*.6*bk,O,0.); pf=np.abs(np.hypot(x-g*.150*k,z-jh-.05*k)-.072*k); on=frn*(z<jh+.055*k)*(ax<.16*k)*(not sit); h-=.0016*line(pf,.002)*on; put(line(pf-.004,.0008)*.6*on,O,0.); C*=(1-.4*line(pf,.0016)*on)[:,None]
        elif legs=='skirt':
            ang=np.arctan2(x,-(y-cy)); pl=np.abs(((ang*3.4)%1)-.5)*2; h+=.0050*pl*ss(jh+.02,jh-.12,z); C*=(.80+.24*pl*ss(jh+.02,jh-.12,z)+.03*noise(p,300,33))[:,None]; pk=line(((z)%.052)-.026,.0045)*.28+line(((ang*.17)%.052)-.026,.0045)*.28; C*=(1-pk)[:,None]; C*=(1-.3*line(hm-.022,.001))[:,None]; r[:]=.9
        else:
            r[:]=.88; C[:]=.72; C*=(1+.05*np.sin((x+z-y)*2*np.pi/.003)+.06*fbm(p,24,34))[:,None]; cr=line(np.where(ly<0,lx,9.),.0025)*(z<J['thighL'][2]-.06)*(not sit); h+=.0022*line(np.where(ly<0,lx,9.),.006)*(z<J['thighL'][2]-.06)*(not sit); C*=(1+.10*cr-.22*side-.15*ins)[:,None]; h-=.0010*side
            for g in (-1,1): sl=np.abs((ax-.115*k)+.35*(z-jh-.01*k)); on=frn*inr(z,jh-.085*k,jh+.065*k)*(x*g>0)*(not sit); h-=.0022*line(sl,.002)*on; C*=(1-.45*line(sl,.0016)*on)[:,None]; bw=np.maximum(np.abs(x-g*.080*k)-.058*k,np.abs(z-jh+.015*k)-.0035); on=(~frn)*(not sit); C*=(1-.5*ss(.001,-.001,bw)*on)[:,None]; h-=.0014*ss(.001,-.001,bw)*on
            C*=(1-.25*line(hm-.030,.001))[:,None]
        wz=part['bottom'][0][:,2].max(); belt=(z>wz-.036)&(not sit); put(belt*1.,(.055,.028,.014),0.,.45); C*=(1-.12*(hm<.03)*(.5+.5*fbm(p,50,35)))[:,None]
    elif q=='shoes':
        low=part['shoes'][0][:,2].min(); zz=z-low; fs=np.where(x[:,None]>0,J['footL'],J['footR']); toe=np.where(x>0,part['shoes'][0][part['shoes'][0][:,0]>0][:,1].min(),part['shoes'][0][part['shoes'][0][:,0]<0][:,1].min()); t_=y-toe; cxs=fs[:,0]+np.sign(x)*.022*ss(.16,.0,t_)
        snk=kind in('tee','hoodie','denim') or legs=='jeans' and kind=='shirt'; U=[(.62,.61,.58),(.03,.03,.033),(.10,.13,.20),(.45,.09,.06)][i%4] if snk else [(.085,.038,.017),(.022,.016,.014),(.13,.065,.03)][i%3]; C[:]=U; r[:]=.6 if snk else .33; C*=(1+.10*fbm(p,45,40))[:,None]; so=ss(.030,.028,zz); put(so,(.60,.58,.54) if snk else (.028,.022,.018),0.,.7); h-=.0016*line(zz-.030,.0018); C*=(1-.3*line(zz-.030,.0014))[:,None]
        if snk: put(ss(.050,.047,t_)*ss(.028,.030,zz)*(i%2),(.62,.6,.57),0.); h+=.001*ss(.052,.050,t_)
        else: h-=.001*line(t_-.075,.002); C*=(1-.35*line(t_-.075,.0014))[:,None]
        ln=(np.abs(x-cxs)<.020)&(t_>.080)&(t_<.165)&(zz>.055); la=line(((t_+zz*.6)%.0135)-.0067,.0024)*ln; put(la,(.72,.71,.68) if snk else tuple(np.array(U)*.5),0.); h+=.0018*la; C*=(1-.4*line(np.abs(x-cxs)-.0215,.0016)*(t_>.08)*(zz>.05))[:,None]
        if c['kind']=='coat' and not male: C[:]=np.array((.030,.018,.013))*(1+.15*fbm(p,40,41))[:,None]; put(ss(.016,.014,zz),(.012,.01,.009),0.); C*=(1-.4*line(y-fs[:,1]-.012,.0014))[:,None]
    elif q=='bag':
        b=c['bag']; U=dict(pack=(.045,.055,.050),shoulder=(.16,.060,.024),tote=(.56,.50,.40))[b]; C[:]=U; r[:]=dict(pack=.8,shoulder=.38,tote=.92)[b]; C*=(1+.10*fbm(p,35,42)+.08*noise(p,300,43))[:,None]; h+=.0003*noise(p,300,43)
        v=part['bag'][0]; bc=(np.percentile(v,2,axis=0)+np.percentile(v,98,axis=0))/2
        if b=='pack': zc=J['chest'][2]+.02*k; h-=.0018*line(z-zc-.105*k,.0025)*(y>J['chest'][1]); C*=(1-.5*line(z-zc-.105*k,.002)*(y>J['chest'][1]))[:,None]; put(ss(.016,.014,np.maximum(np.abs(x)-.010,np.abs(z-zc+.02*k)))*(y>J['chest'][1]),(.16,.06,.025),0.,.5)
        elif b=='tote': bz=J['handL'][2]-.40*k; m=(z<bz+.17*k); t_=np.hypot(y-J['handL'][1]+.01,z-bz); put(ss(.075,.073,t_)*ss(.052,.054,t_)*m*(np.abs(n[:,0])>.6),(.05,.10,.09),0.); put(ss(.030,.028,t_)*m*(np.abs(n[:,0])>.6),(.45,.13,.05),0.); C*=(1-.25*line(z-bz-.155*k,.0012))[:,None]
        else: bz=J['hips'][2]-.02*k; fl=z-bz+.018*k; C*=(1-.45*line(fl,.0022)*(z<bz+.07*k)*(z>bz-.08*k))[:,None]; put(ss(.012,.010,np.hypot(y-J['hips'][1]-.02,z-bz+.022*k))*(z<bz+.1),(.55,.42,.20),0.,.2)
    elif q=='hat': tw=np.sin((x+z)*2*np.pi/.007)*np.sin((x-z+y)*2*np.pi/.007); C[:]=(.115,.105,.090); C*=(1+.28*tw+.15*fbm(p,30,44))[:,None]; r[:]=.95; a=np.arctan2(x,-(y-yc)); seam=line(np.sin(a*4),.05)*(z>hz-.01); h-=.0012*seam; C*=(1-.3*seam)[:,None]
    elif q=='glasses': C[:]=(.02,.014,.010); r[:]=.2
    return np.clip(C,.002,1.),sel,r,h
# ---- bring it all onto the sheet ----
col=np.zeros((S,S,3)); se=np.zeros((S,S)); nr=np.zeros((S,S,3)); ao=np.ones((S,S)); ro=np.full((S,S),.85); done=np.zeros((S,S),bool); HI_={}
for n,(v,t) in part.items(): HI_[n]=(BVHTree.FromPolygons(v.tolist(),t.tolist()),P.vnorm(v,t),occ(v,P.vnorm(v,t)) if n not in('eyes','glasses') else np.ones(len(v))*.8)
for q,n,a,f,uv in LOD[0]:
    N=P.vnorm(a,f); px=np.stack([uv[...,0]*S-.5,(1-uv[...,1])*S-.5],-1); I=[];PP=[];NN=[]
    for tr,g in zip(px,f):
        A0,B0,C0=tr; dt=(B0[0]-A0[0])*(C0[1]-A0[1])-(B0[1]-A0[1])*(C0[0]-A0[0])
        if abs(dt)<1e-7: continue
        x0,y0=np.floor(tr.min(0)-.7).astype(int).clip(0,S-1); x1,y1=np.ceil(tr.max(0)+.7).astype(int).clip(0,S-1); GX,GY=np.meshgrid(np.arange(x0,x1+1),np.arange(y0,y1+1)); u=((GX-A0[0])*(C0[1]-A0[1])-(GY-A0[1])*(C0[0]-A0[0]))/dt; w=((B0[0]-A0[0])*(GY-A0[1])-(B0[1]-A0[1])*(GX-A0[0]))/dt; e=.8/np.sqrt(abs(dt)); m=(u>=-e)&(w>=-e)&(u+w<=1+e)
        if m.any(): u,w=u[m][:,None],w[m][:,None]; I.append(GY[m]*S+GX[m]); PP.append(a[g[0]]*(1-u-w)+a[g[1]]*u+a[g[2]]*w); NN.append(N[g[0]]*(1-u-w)+N[g[1]]*u+N[g[2]]*w)
    I=np.concatenate(I); PP=np.concatenate(PP); NN=np.concatenate(NN); 
    if q=='face': o_=np.argsort(-np.hypot(PP[:,0],PP[:,1]-yc-.015),kind='stable'); I,PP,NN=I[o_],PP[o_],NN[o_]     # where the unrolled head overlaps, the outermost skin counts
    I,u=np.unique(I,return_index=True); PP,NN=PP[u],NN[u]; NN/=np.maximum(np.linalg.norm(NN,axis=1,keepdims=True),1e-9)
    v,t=part[n]; tree,vn,va=HI_[n]; near=tree.find_nearest; lo=np.zeros_like(PP); fi=np.zeros(len(PP),int)
    for j,p in enumerate(PP.tolist()): r_=near(p); lo[j]=r_[0]; fi[j]=r_[2]
    T3=v[t[fi]]; e0,e1,e2=T3[:,1]-T3[:,0],T3[:,2]-T3[:,0],lo-T3[:,0]; d00,d01,d11,d20,d21=[(a_*b_).sum(1) for a_,b_ in ((e0,e0),(e0,e1),(e1,e1),(e2,e0),(e2,e1))]; dn=np.maximum(d00*d11-d01*d01,1e-18); bu=((d11*d20-d01*d21)/dn)[:,None]; bw=((d00*d21-d01*d20)/dn)[:,None]; g=t[fi]; hn=vn[g[:,0]]*(1-bu-bw)+vn[g[:,1]]*bu+vn[g[:,2]]*bw; hn/=np.maximum(np.linalg.norm(hn,axis=1,keepdims=True),1e-9); hn=np.where(((hn*NN).sum(1)<-.2)[:,None],-hn,hn); oc=va[g[:,0]]*(1-bu-bw)[:,0]+va[g[:,1]]*bu[:,0]+va[g[:,2]]*bw[:,0]
    if q=="hair": oc=.5+.5*oc
    C,s_,r,h=paint(q,lo,hn); t1=np.cross(hn,[.31,.17,.93]); t1/=np.linalg.norm(t1,axis=1,keepdims=True); t2=np.cross(hn,t1); e=.0011; h1=paint(q,lo+t1*e,hn)[3]; h2=paint(q,lo+t2*e,hn)[3]; nn=hn-t1*np.clip((h1-h)/e,-1.2,1.2)[:,None]-t2*np.clip((h2-h)/e,-1.2,1.2)[:,None]; nn/=np.linalg.norm(nn,axis=1,keepdims=True)
    dv=nn-NN; Y=lambda a_:np.stack([a_[:,0],a_[:,2],-a_[:,1]],1); fl=lambda Z,x_:Z.reshape(-1,*Z.shape[2:]).__setitem__(I,x_); fl(col,C); fl(se,s_); fl(nr,Y(dv)); fl(ao,oc); fl(ro,r); fl(done,True)
from scipy.ndimage import distance_transform_edt
j=distance_transform_edt(~done,return_distances=False,return_indices=True)
for Z in (col,se,nr,ao,ro): Z[:]=Z[j[0],j[1]]
srgb=lambda c_:np.where(c_<=.0031308,c_*12.92,1.055*np.clip(c_,1e-9,None)**(1/2.4)-.055); im=lambda a_:Image.fromarray((np.clip(a_,0,1)*255+.5).astype(np.uint8))
im(srgb(col)).save(f'{d}/folk{i}.png'); im(se).save(f'{d}/folk{i}_s.png'); im(nr*.5+.5).save(f'{d}/folk{i}_n.png'); im(ao).save(f'{d}/folk{i}_o.png'); im(ro).save(f'{d}/folk{i}_r.png')
D={}
for l in range(3):
    PV=[];NV=[];UV=[];WV=[];TV=[];PC=[];o=0
    for q,n,a,f,uv in LOD[l]:
        v,t=part[n]; W=weights(n,a,f); N=P.vnorm(a,f)
        if l: _,jn=cKDTree(v).query(a); N=HI_[n][1][jn]
        key=np.c_[f.ravel(),np.round(uv.reshape(-1,2)*8192).astype(int)]; u,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); g=f.ravel()[first]; PV.append(a[g]); NV.append(N[g]); UV.append(uv.reshape(-1,2)[first]); WV.append(W[g]); PC.append(np.full(len(g),SID[n])); TV.append(inv.reshape(-1,3)+o); o+=len(g)
    D.update({f'P{l}':np.concatenate(PV),f'N{l}':np.concatenate(NV),f'U{l}':np.concatenate(UV),f'W{l}':np.concatenate(WV),f'I{l}':np.concatenate(TV),f'C{l}':np.concatenate(PC)}); print(i,'size',l,o,'corners',len(D[f'I{l}']),'triangles',flush=True)
# ---- movement, from the pose the clothes were cut in ----
HD={b:A['HD'][j] for j,b in enumerate(P.BN)}; TL={b:A['TL'][j] for j,b in enumerate(P.BN)}; Mb=A['M']; inv=np.zeros_like(Mb)
for b in range(len(P.BN)): R=Mb[b,:,:3]; inv[b,:,:3]=R.T; inv[b,:,3]=-R.T@Mb[b,:,3]
sh=np.isin(D['C2'],[SID['shoes']]); p4=np.c_[D['P2'][sh],np.ones(sh.sum())]; w2=D['W2'][sh]; CL=['sit'] if sit else ['walk','stand','phone','chat']; an=np.zeros((len(CL),24,len(P.BN),3,4)); C3=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)
import gait
for a,cl in enumerate(CL):
    for f in range(24):
        R,pos=gait.pose(cl,f/24,HD,TL,c); M=mats(R,pos,HD)
        for b in range(len(P.BN)): Q=M[b,:,:3]@inv[b,:,:3]; o_=M[b,:,:3]@inv[b,:,3]+M[b,:,3]; M[b,:,:3]=Q; M[b,:,3]=o_
        z=np.einsum('nk,kij,nj->ni',w2,M,p4)[:,2]; M[:,2,3]-=z.min()
        for b in range(len(P.BN)): an[a,f,b,:,:3]=C3@M[b,:,:3]@C3.T; an[a,f,b,:,3]=C3@M[b,:,3]
D['A']=an; np.savez(f'{d}/c{i}.npz',**D)
