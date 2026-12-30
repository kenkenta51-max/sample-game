"""Squeeze the town, its light and its textures into what the browser loads."""
import sys, os, json, math, zlib, numpy as np, course as C
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
from geo import LAYERS, L
out,tex,rooms,dst=sys.argv[1:5]; what=sys.argv[5] if len(sys.argv)>5 else 'geo,light,tex'; os.makedirs(dst,exist_ok=True); CH=json.load(open(out+'/charts.json')); rgb=lambda f:np.load(f'{out}/bake_{f}.npy').astype(np.float32)[...,:3]; TOP=1.
enc=lambda x:np.sqrt(np.clip(x/TOP,0,1))
class Bin:
    """named arrays, byte planes apart so they compress well, deflated"""
    def __init__(s): s.m={}; s.b=[]; s.o=0
    def add(s,k,a,delta=0,**kw):
        a=np.ascontiguousarray(a); n=a.size; f=a.ravel(); w=a.itemsize
        if delta: q=f.astype(np.int64).copy(); q[delta:]-=f.astype(np.int64)[:-delta]; f=(q&((1<<8*w)-1)).astype({1:np.uint8,2:np.uint16,4:np.uint32}[w])
        p=np.frombuffer(f.tobytes(),np.uint8).reshape(-1,w).T.tobytes(); s.m[k]=dict(o=s.o,n=n,t=str(a.dtype),d=delta,**kw); s.b.append(p); s.o+=len(p)
    def save(s,n,info): raw=b''.join(s.b); z=zlib.compress(raw,9); open(f'{dst}/{n}.bin','wb').write(z); json.dump(dict(info=info,a=s.m),open(f'{dst}/{n}.json','w'),separators=(',',':')); print(n,'raw %.1f MB'%(len(raw)/1e6),'packed %.1f MB'%(len(z)/1e6),flush=True)
if 'geo' in what:
    Z=np.load(out+'/town.npz'); keep=np.load(out+'/keep.npy'); S=np.load(out+'/points.npz'); g={k[2:]:Z[k][keep] for k in Z.files if k[0]=='g'}; off=S['off']; sk=rgb('sky_pt').reshape(-1,3); su=rgb('sun_pt').reshape(-1,3)[:,0]; m=S['mask'][keep]; n=len(m); lt=np.zeros((n,4,4),np.uint8)
    t=np.dstack([enc(sk[off[0,0]:off[0,0]+off[0,1]])[S['inv']].reshape(-1,4,3),np.clip(su[off[0,0]:off[0,0]+off[0,1]],0,1)[S['inv']].reshape(-1,4)]); lt[m]=(np.round(t*63)*4).clip(0,255).astype(np.uint8); uv=np.round(np.clip(g['A'][~m],0,1)*65535).astype(np.int64); lt[~m]=np.stack([uv[...,0]>>8,uv[...,0]&255,uv[...,1]>>8,uv[...,1]&255],-1).astype(np.uint8)
    def chunks(K,det,P,fine=1):
        e=np.linalg.norm(np.roll(P,-1,1)-P,axis=2); e.sort(1); rank=np.where(det>0,2,np.where(e[:,1]<.10,1,0)); o=np.lexsort((rank,K)); info=[]; k=K[o]; a=0
        for c in np.unique(k): i=np.where(k==c)[0]; q=P[o[i]]; lo,hi=q.reshape(-1,3).min(0),q.reshape(-1,3).max(0); mid=(lo+hi)/2; sc=(hi-lo).max()/2/32700*fine; info.append(dict(a=int(i[0]),n=int(len(i)),far=int((det[o[i]]==0).sum()),mid=int((rank[o[i]]==0).sum()),c=[round(float(x),4) for x in mid],k=float(sc),lo=[round(float(x),2) for x in lo],hi=[round(float(x),2) for x in hi]))
        return o,info
    def pos(P,o,info): Q=np.zeros((len(o),4,3),np.int16); [Q.__setitem__(slice(c['a'],c['a']+c['n']),np.round((P[o[c['a']:c['a']+c['n']]]-c['c'])/c['k']).astype(np.int16)) for c in info]; return Q
    o,info=chunks(g['K'],g['Det'],g['P'],1.5); U=g['U'][o]; U=U-np.floor(U.min(1,keepdims=True)); print('uv span',U.max(),'over 16:',int((U.max((1,2))>=16).sum())); B=Bin(); q=pos(g['P'],o,info)
    for i,a in enumerate('xyz'): B.add('p'+a,q[...,i],4)
    N=(np.round(g['N'][o]*63)*2).clip(-126,126).astype(np.int8)
    for i,a in enumerate('xyz'): B.add('n'+a,N[...,i],1)
    B.add('la',g['La'][o]); B.add('fl',(np.where(m[o],np.minimum(126,np.round(g['em'][o]*30)),127)).astype(np.int8)); uu=np.round(np.clip(U/32,0,1)*65535).astype(np.uint16); B.add('u',uu[...,0],4); B.add('v',uu[...,1],4)
    T=np.round(np.sqrt(np.clip(g['T'][o]/1.6,0,1))*255).astype(np.uint8); [B.add('t'+a,T[...,i],1) for i,a in enumerate('rgb')]; Lq=lt[o]; [B.add(f'l{i}',Lq[...,i],1) for i in range(4)]; B.save('town',dict(chunks=info,layers=LAYERS)); print('tris',*(sum(c[k] for c in info)*2 for k in ('n','far','mid')))
    # glass and plants
    w={k[2:]:Z[k] for k in Z.files if k[0]=='w'}; l={k[2:]:Z[k] for k in Z.files if k[0]=='l'}; B=Bin(); o,info=chunks(w['K'],np.zeros(len(w['K'])),w['P']); q=pos(w['P'],o,info); [B.add('p'+a,q[...,i],4) for i,a in enumerate('xyz')]; B.add('n',np.round(w['N'][o][:,0]*127).astype(np.int8)); B.add('uv',w['U'][o].astype(np.float32)); B.add('d',w['D'][o].astype(np.float32))
    a,b=off[1]; li=np.concatenate([enc(sk[a:a+b]),np.clip(su[a:a+b],0,1)[:,None]],1)[o]; B.add('l',(li*255).astype(np.uint8)); B.save('glass',dict(chunks=info))
    B=Bin(); o,info=chunks(l['K'],l['Det'],l['P']); q=pos(l['P'],o,info); [B.add('p'+a,q[...,i],4) for i,a in enumerate('xyz')]; B.add('n',np.round(l['N'][o][:,0]*127).astype(np.int8)); B.add('uv',np.round(l['U'][o]*65535).astype(np.uint16)); B.add('t',np.round(np.clip(l['T'][o]/1.6,0,1)*255).astype(np.uint8)); a,b=off[2]; li=np.concatenate([enc(sk[a:a+b]),np.clip(su[a:a+b],0,1)[:,None]],1)[o]; B.add('l',(li*255).astype(np.uint8)); B.save('plants',dict(chunks=info))
    # lattice for moving things: ambient cube and where the sun reaches; plus a map from the ground to (s,u,road height)
    B=Bin(); ns=off[3,1]//90; q=enc(rgb('sky_lat').reshape(-1,3)[:off[3,1]]).reshape(ns,3,5,6,3); q=np.moveaxis(q,0,2); B.add('cube',(np.transpose(q,(0,3,1,2,4))*255+.5).astype(np.uint8)); lo=np.clip(rgb('sun_lat').reshape(-1,3)[:off[4,1],0],0,1).reshape(3,34,-1); hi=np.clip(rgb('sun_hi').reshape(-1,3)[:2*34*lo.shape[2],0],0,1).reshape(2,34,-1); sv=np.concatenate([lo,hi]); sv=np.stack([gaussian_filter(x,.6) for x in sv]); B.add('sun',(sv*255+.5).astype(np.uint8))
    ss=np.arange(-60,800,.5); cp=np.array([C.on_road(s,0) for s in ss]); hd=np.array([C.heading(s) for s in ss]); lo_=np.floor(cp[:,::2].min(0)-40); hi_=np.ceil(cp[:,::2].max(0)+40); st=3.; nx,nz=(np.ceil((hi_-lo_)/st)+1).astype(int); X,Zz=np.meshgrid(lo_[0]+np.arange(nx)*st,lo_[1]+np.arange(nz)*st); f=np.stack([X.ravel(),Zz.ravel()],1); from scipy.spatial import cKDTree; i=cKDTree(cp[:,::2]).query(f)[1]; d=f-cp[i][:,::2]; s=ss[i]+d[:,0]*np.sin(hd[i])-d[:,1]*np.cos(hd[i]); u=d[:,0]*np.cos(hd[i])+d[:,1]*np.sin(hd[i]); B.add('map',np.stack([s,u,cp[i][:,1],hd[i]],1).astype(np.float32)); B.save('field',dict(ns=int(ns),sunw=int(lo.shape[2]),sunh=34,lo=lo_.tolist(),step=st,nx=int(nx),nz=int(nz)))
    # trees, cars
    D=np.load(sys.argv[7]); B=Bin(); inf=[]
    for i in range(3):
        for k in 'PNUF': B.add(f'{k}{i}',D[f'{k}{i}'].astype(np.float16) if k!='F' else D[f'F{i}'].astype(np.uint16),0 if k!='F' else 3)
        for k in ('LP','LN','LU','LC'): B.add(f'{k}{i}',D[f'{k}{i}'].astype(np.float16))
    B.save('trees',{}); D=np.load(sys.argv[8]+"/cars.npz"); B=Bin()
    for i in range(6): P,N,U=D[f'P{i}'],D[f'N{i}'],D[f'U{i}']; B.add(f'P{i}',np.round(P*4000).astype(np.int16),12); B.add(f'N{i}',np.round(N*127).astype(np.int8),3); B.add(f'U{i}',np.round(np.clip(U,-3,1)*8000).astype(np.int16),8)
    B.add('WP',np.round(D['WP']*16000).astype(np.int16)); B.add('WN',np.round(D['WN']*127).astype(np.int8)); B.add('WK',np.round(D['WK']*255).astype(np.uint8)); B.save('cars',{})
    lay=json.load(open(out+'/layout.json')); P=lay.pop('props'); D=np.load(sys.argv[9]); names=sorted({p[0] for p in P}); B=Bin(); [B.add(f'{n}_{k}',(np.round(D[f'{n}_{k}']*4000).astype(np.int16) if k=='V' else np.round(D[f'{n}_N']*127).astype(np.int8) if k=='N' else np.round(np.clip(D[f'{n}_U'],0,1)*65535).astype(np.uint16))) for n in names for k in 'VNU']; B.save('props',dict(at={n:[p[1:] for p in P if p[0]==n] for n in names})); json.dump(lay,open(dst+'/layout.json','w'),separators=(',',':'))
def fill(a,ok,r=14):
    """spread good texels over the ones hidden behind sills and signs"""
    i=distance_transform_edt(~ok,return_distances=False,return_indices=True); return a[i[0],i[1]]
if 'light' in what:
    sky=rgb('sky_at'); sun=rgb('sun_at')[...,0]; H,W=sun.shape; ex=np.zeros((H,W),np.float32); wet=np.zeros((H,W),np.float32); g=np.random.default_rng(4); cov=np.load(f'{out}/bake_sky_at.npy')[...,3]>0; bad=np.zeros((H,W),bool)
    for c in CH:
        x,y,w,h=c['x'],c['y'],c['pw'],c['ph']; X,Y=np.meshgrid((np.arange(w)+.5)/w*c['w'],(np.arange(h)+.5)/h*c['h']); sl=(slice(y,y+h),slice(x,x+w)); d=w/c['w']
        if c['kind']=='wall':
            yy=Y+c['info']['y0']; sd=c['info']['seed']; hh=c['info']['H']; n1=C.fbm(X*.9+sd,yy*.7+sd,4); st=C.fbm(X*5.5+sd*3,yy*.22,3); G=.55*np.clip(1-(yy+.1)/(.35+.9*n1),0,1)**1.2+.30*np.clip((n1-.52)*3.2,0,1)+.42*np.clip((st-.55)*3.6,0,1)*np.clip(1-(hh-yy)/(1.5+4.5*n1),0,1)
            b=np.zeros((h,w),bool)
            for x0,x1,y0,y1 in c['covers']:
                x0,x1=max(0,x0),min(c['w'],x1)
                if x1<=x0: continue
                i0,i1,j0,j1=int(x0*d),int(math.ceil(x1*d)),max(0,int(y0*d)),int(math.ceil(y1*d)); b[j0:j1,max(0,i0):i1]=True
                if .3<x1-x0<3 and y1-y0<.25: L_=1.1+1.2*g.random(); q=(X>x0-.03)&(X<x1+.03)&(Y<y0)&(Y>y0-L_); ed=np.exp(-np.minimum(X-x0,x1-X).clip(0)/.10)*.8+.45; G=np.where(q,np.maximum(G,(ed*np.clip((C.fbm(X*13+sd,Y*.5,3)-.30)*2.0,0,1)*np.clip(1-(y0-Y)/L_,0,1)**1.1)),G)
            bad[sl]=b; ex[sl]=np.clip(G,0,1)
        else:
            if c['kind']=='main': s=X+c['info']['s0']; u=Y-9.2
            elif c['kind']=='side': s=X+C.KERB; u=Y-6.2
            else: s=X-100; u=Y
            a=np.abs(u); m=c['kind']=='main'; ed=C.KERB if m else C.SIDE; n1=C.fbm(s*.16+3,u*.38+7,5); n2=C.fbm(s*.55+31,u*1.2,4); gut=np.exp(-np.clip(ed-a,0,9)/.42)*(a<ed+.05); W_=np.clip((n1-.50)*4.6,0,1)*.9+gut*np.clip(.35+2.6*(n2-.34),0,1); rut=np.exp(-((np.abs(a-1.85)-.78)/.26)**2)*.35*np.clip((n1-.36)*4,0,1); W_=np.clip(W_+rut,0,1) if c['kind']!='quay' else np.clip((n1-.52)*6,0,1); W_=np.where(a>ed+.05,W_*.0+np.clip((n2-.50)*5,0,1)*.75,W_) if c['kind']!='quay' else W_; wet[sl]=W_; sd=np.full(s.shape,.3)
            if m:
                J=np.array(C.JUNCTIONS); k=np.abs(s[...,None]-J); jn=k.argmin(-1); jd=k.min(-1); js=J[jn]; box=lambda dx,dy:np.maximum(dx,dy); dash=box(a-.06,np.abs((s/6)%1-.75)*6-1.5); dash=np.where(jd>10.5,dash,.3); zb=box(np.abs(jd-4.75)-1.45,np.maximum((np.abs((u+.25)%1-.5)-.25),a-5.0)); sl2=box(np.abs(jd-7.1)-.16,np.maximum(np.where(s<js,-u,u)+.12,a-3.3)); bay=np.where((a>3.4)&(a<5.3)&(jd>12),np.maximum(np.abs(((s+2)%6.5)-3.25)-.045,.0),.3)*1.; sd=np.minimum.reduce([dash,zb,sl2,np.full(s.shape,.3)])
            ex[sl]=np.clip(.5-sd/.30*.5,0,1)
        # borders between charts carry the edge value
    ok=cov&~bad[::2,::2]&~bad[1::2,1::2]; k2=np.repeat(np.repeat(cov,2,0),2,1)&~bad; sky=fill(sky,ok); sun=fill(sun,k2); q=np.zeros_like(sky)
    for c in CH:                                              # even out the remaining sampling noise inside each chart, keeping contact shadows
        x,y,w,h=c['x']//2,c['y']//2,(c['pw']+1)//2,(c['ph']+1)//2; a=sky[y:y+h,x:x+w]; f=np.stack([gaussian_filter(a[...,i],.8,mode='nearest') for i in range(3)],-1); q[y:y+h,x:x+w]=f
    has=np.zeros(sky.shape[:2],bool)
    for c in CH: has[c['y']//2:c['y']//2+(c['ph']+1)//2,c['x']//2:c['x']//2+(c['pw']+1)//2]=True
    q=fill(q,has); print('indirect p50/p99/max',np.percentile(q[has],[50,99,100]).round(3)); Image.fromarray((enc(q)[::-1]*255+.5).astype(np.uint8)).save(dst+'/light.jpg',quality=93,subsampling=0); h2=np.repeat(np.repeat(has,2,0),2,1); mix=np.dstack([np.clip(sun,0,1),wet,ex]); mix=fill(mix,h2); Image.fromarray((mix[::-1]*255+.5).astype(np.uint8)).save(dst+'/shade.jpg',quality=86,subsampling=0); print('light.jpg',os.path.getsize(dst+'/light.jpg')//1000,'KB shade.jpg',os.path.getsize(dst+'/shade.jpg')//1000,'KB')
if 'tex' in what:
    for k in LAYERS:
        for e in ('','_n'):
            p=f'{tex}/{k}{e}.jpg'; q=f'{dst}/s_{k}{e}.jpg'
            if k=='plaster2': continue
            Image.open(p).save(q,quality=80 if e=='' else 76,subsampling=2 if (e=='' and k!='signs' and k!='props') else 0)
    Image.open(tex+'/signs_t.png').save(dst+'/s_signs_t.jpg',quality=85); Image.open(tex+'/leaves.jpg').save(dst+'/leaves.jpg',quality=84); Image.open(tex+'/leaves_a.jpg').save(dst+'/leaves_a.jpg',quality=82)
    b=Image.open(tex+'/bark_brown_02_Diffuse_1k.jpg').resize((512,512),Image.LANCZOS); b.save(dst+'/bark.jpg',quality=82)
    for i in range(14):
        a=np.load(f'{rooms}/room_{i}.npy'); a=a*(.22/np.median(a.mean(2)))**.75; a=a/(1+np.maximum(a.max(2,keepdims=True)-.6,0)*.6); Image.fromarray((np.sqrt(np.clip(a/2.,0,1))*255+.5).astype(np.uint8)).save(f'{dst}/room{i}.jpg',quality=80)
    car=sys.argv[8]
    for i in range(6):
        a=np.asarray(Image.open(f'{car}/car{i}.jpg').convert('RGB')); m=np.asarray(Image.open(f'{car}/car{i}_m.jpg').convert('RGB')); Image.fromarray(a).save(f'{dst}/car{i}.jpg',quality=80,subsampling=0); al=np.asarray(Image.open(f'{car}/car{i}_a.jpg').convert('L')); Image.fromarray(np.dstack([np.where(m[...,0]>127,255,al//2),m[...,1],m[...,2]]).astype(np.uint8)).save(f'{dst}/car{i}_m.jpg',quality=82,subsampling=0); Image.open(f'{car}/car{i}_h.png').convert('L').resize((512,512),Image.LANCZOS).save(f'{dst}/car{i}_h.png',optimize=True)
    print('textures %.1f MB'%(sum(os.path.getsize(f'{dst}/{f}') for f in os.listdir(dst) if f.endswith('.jpg'))/1e6))
if 'probe' in what:
    import bpy; S=np.zeros((2048,2048,3),np.uint8)
    for i in range(32):
        im=bpy.data.images.load(os.path.abspath(f'{sys.argv[10]}/p{i}.exr')); im.colorspace_settings.name='Non-Color'; a=np.array(im.pixels[:],np.float32).reshape(256,512,4)[::-1,:,:3]; S[(i//4)*256:(i//4)*256+256,(i%4)*512:(i%4)*512+512]=(np.sqrt(np.clip(a/3.,0,1))*255+.5).astype(np.uint8)
    Image.fromarray(S).save(dst+'/probes.jpg',quality=86,subsampling=0)
