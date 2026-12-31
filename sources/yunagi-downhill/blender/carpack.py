"""Pack the vehicles for the game. usage: carpack.py <cars> <game assets>"""
import sys, json, zlib, numpy as np
from PIL import Image
src,dst=sys.argv[1:3]; m={}; bl=[]; o=0
def add(k,a,delta=0):
    global o
    a=np.ascontiguousarray(a); f=a.ravel(); w=a.itemsize
    if delta: q=f.astype(np.int64).copy(); q[delta:]-=f.astype(np.int64)[:-delta]; f=(q&((1<<8*w)-1)).astype({1:np.uint8,2:np.uint16}[w])
    p=np.frombuffer(f.tobytes(),np.uint8).reshape(-1,w).T.tobytes(); m[k]=dict(o=o,n=a.size,t=str(a.dtype),d=delta); bl.append(p); o+=len(p)
info=dict(tris=[],wheel=[]); I16=lambda a,s:np.round(np.clip(a*s,-32767,32767)).astype(np.int16)
for i in range(6):
    D=np.load(f'{src}/car{i}.npz'); P,N,U,I=[[D[f'{a}{l}'] for l in (0,1)] for a in 'PNUI']; n0=len(P[0]); add(f'P{i}',I16(np.concatenate(P),4000),3); add(f'N{i}',I16(np.concatenate(N),32000),3); add(f'U{i}',I16(np.concatenate(U),8000),2); add(f'I{i}',np.concatenate([I[0],I[1]+n0]).astype(np.uint16),3); info['tris'].append([len(I[0]),len(I[1])])
    op=lambda s,z=1024:Image.open(f'{src}/car{i}{s}.png').resize((z,z),Image.LANCZOS) if z!=1024 else Image.open(f'{src}/car{i}{s}.png')
    op('').save(f'{dst}/car{i}.jpg',quality=84,subsampling=0); op('_a').save(f'{dst}/car{i}_a.jpg',quality=80); op('_n').save(f'{dst}/car{i}_n.jpg',quality=86,subsampling=0); op('_o',512).save(f'{dst}/car{i}_o.jpg',quality=80); op('_m',512).save(f'{dst}/car{i}_m.jpg',quality=86,subsampling=0); op('_d',512).save(f'{dst}/car{i}_d.jpg',quality=78)
W=np.load(src+'/wheels.npz')
for k in '012F': add('WP'+k,I16(W['P'+k],16000),3); add('WN'+k,np.round(W['N'+k]/np.maximum(np.linalg.norm(W['N'+k],axis=1,keepdims=True),1e-6)*127).astype(np.int8)); add('WK'+k,np.round(np.sqrt(np.clip(W['K'+k],0,1))*255).astype(np.uint8)); add('WI'+k,W['I'+k].astype(np.uint16),3); info['wheel'].append(len(W['I'+k]))
z=zlib.compress(b''.join(bl),9); open(dst+'/cars.bin','wb').write(z); json.dump(dict(info=info,a=m),open(dst+'/cars.json','w'),separators=(',',':')); print('cars.bin %.2f MB'%(len(z)/1e6),info)
