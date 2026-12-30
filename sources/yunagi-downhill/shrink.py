"""Pack rider and passers-by for the game: fewer cloth components, thinned hard parts, light stand-ins for shadows and distance.
usage: shrink.py <folder with rider/people .json+.bin as exported> <game assets folder>"""
import sys, json, zlib, numpy as np
src,dst=sys.argv[1:3]
def coarse(P,I,cell,part=None):
    """merge corners that share a small cell onto the one nearest their mean, drop what collapses"""
    k=np.round(P/cell).astype(np.int64); k=np.concatenate([k,(part if part is not None else np.zeros(len(P)))[:,None].astype(np.int64)],1); _,inv=np.unique(k,axis=0,return_inverse=True); inv=inv.ravel(); n=inv.max()+1; m=np.stack([np.bincount(inv,P[:,i],n) for i in range(3)],1)/np.bincount(inv,minlength=n)[:,None]; d=((P-m[inv])**2).sum(1); o=np.lexsort((d,inv)); f=np.ones(len(o),bool); f[1:]=inv[o][1:]!=inv[o][:-1]; rep=o[f]; T=rep[inv][I.reshape(-1,3)]; T=T[(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2])]; _,u=np.unique(np.sort(T,1),axis=0,return_index=True); return T[np.sort(u)]
class Out:
    def __init__(s): s.m={}; s.b=[]; s.o=0
    def add(s,k,a,delta=0,**kw):
        a=np.ascontiguousarray(a); f=a.ravel(); w=a.itemsize
        if delta: q=f.astype(np.int64).copy(); q[delta:]-=f.astype(np.int64)[:-delta]; f=(q&((1<<8*w)-1)).astype({1:np.uint8,2:np.uint16,4:np.uint32}[w])
        p=np.frombuffer(f.tobytes(),np.uint8).reshape(-1,w).T.tobytes(); s.m[k]=dict(o=s.o,n=a.size,t=str(a.dtype),d=delta,**kw); s.b.append(p); s.o+=len(p)
    def save(s,n,info): z=zlib.compress(b''.join(s.b),9); open(f'{dst}/{n}.bin','wb').write(z); json.dump(dict(info=info,a=s.m),open(f'{dst}/{n}.json','w'),separators=(',',':')); print(n,'%.2f MB'%(len(z)/1e6))
def load(n):
    m=json.load(open(f'{src}/{n}.json')); b=open(f'{src}/{n}.bin','rb').read(); return m,lambda k:np.frombuffer(b,m[k][2],m[k][1],m[k][0])
def pos(m,g,k): return np.array(m[k][3])+g(k).reshape(-1,3)/65535*np.array(m[k][4])
KEEP=dict(shirt=42,jeans=20,skin=16,glove=15); HARD=dict(helmet=.0042,shoeL=.0036,shoeR=.0036,puckL=.004,puckR=.004,board=.004,face=.0022)
m,g=load('rider'); o=Out(); I=m['info']
for k in m:
    if k=='info': continue
    n,e=k.rsplit('_',1); a=g(k); kw=dict(lo=m[k][3],sc=m[k][4]) if len(m[k])>3 else {}
    if n in KEEP and e in('B','NB','C'):
        K,nv=I[n]['K'],I[n]['nv']; q=KEEP[n]; a=a.reshape(-1,K)[:,:q] if e=='C' else a[:nv*3*(q+(e=='NB'))]
    if n in KEEP and e=='B': K=KEEP[n]; q=2**np.floor(np.log2(np.maximum(1,.0001*32767/np.array(I[n]['bs'])))).astype(int); L=I[n]['nv']*3; q=np.repeat(q[:K],L) if len(q)>=K else np.concatenate([np.repeat(q,L),np.full((K-len(q))*L,q[-1])]); a=np.concatenate([(np.round(a[:len(q)]/q)*q).clip(-32767,32767),a[len(q):]]).astype(np.int16)      # no finer than a tenth of a millimetre
    if n in KEEP and e=='NB': a=(np.round(a/2.)*2).clip(-126,126).astype(np.int8)
    if n in HARD and e=='I': T=coarse(pos(m,g,n+'_P'),a.astype(np.int64),HARD[n],(g(n+'_Cc').reshape(-1,3)[:,2]>247) if 'shoe' in n else None); print(n,len(a)//3,'->',len(T)); a=T.ravel().astype(np.uint16)
    o.add(k,a,3 if a.dtype.itemsize==2 and e!='B' and e!='C' else 0,**kw)
for n,c in dict(shirt=.034,jeans=.030,skin=.022,glove=.012).items(): T=coarse(pos(m,g,n+'_rest'),g(n+'_I').astype(np.int64),c); print('shadow',n,len(T)); o.add(n+'_S',T.ravel().astype(np.uint16),3)
for n,c in dict(helmet=.02,shoeL=.02,shoeR=.02,board=.03).items(): T=coarse(pos(m,g,n+'_P'),g(n+'_I').astype(np.int64),c); print('shadow',n,len(T)); o.add(n+'_S',T.ravel().astype(np.uint16),3)
for n,q in KEEP.items(): I[n]['K']=q
o.save('rider',I)
m,g=load('people'); o=Out()
for k in m:
    if k=='info': continue
    a=g(k); o.add(k,a,3 if k.endswith('_P') or k.endswith('_I') else 0,**(dict(lo=m[k][3],sc=m[k][4]) if len(m[k])>3 else {}))
for i in range(m['info']['n']):
    P=pos(m,g,f'p{i}_P'); T0=g(f'p{i}_I').astype(np.int64); C=g(f'p{i}_C')
    for e,c in (('M',.026),('L',.055)): T=coarse(P,T0,c,C); print(i,e,len(T0)//3,'->',len(T)); o.add(f'p{i}_{e}',T.ravel().astype(np.uint16),3)
o.save('people',m['info'])
