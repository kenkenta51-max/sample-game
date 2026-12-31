"""Pack the passers-by for the game. usage: folkpack.py <folder with c*.npz and folk*.png> <game assets>"""
import sys, json, zlib, numpy as np
from PIL import Image
src,dst=sys.argv[1:3]; m={}; bl=[]; o=0; N=10
def add(k,a,delta=0,**kw):
    global o
    a=np.ascontiguousarray(a); f=a.ravel(); w=a.itemsize
    if delta: q=f.astype(np.int64).copy(); q[delta:]-=f.astype(np.int64)[:-delta]; f=(q&((1<<8*w)-1)).astype({1:np.uint8,2:np.uint16}[w])
    p=np.frombuffer(f.tobytes(),np.uint8).reshape(-1,w).T.tobytes(); m[k]=dict(o=o,n=a.size,t=str(a.dtype),d=delta,**kw); bl.append(p); o+=len(p)
info=dict(n=N,bones=17,frames=24,clips=[],tris=[]); I16=lambda a,s:np.round(np.clip(a*s,-32767,32767)).astype(np.int16)
for i in range(N):
    D=np.load(f'{src}/c{i}.npz'); Y=lambda v:np.stack([v[:,0],v[:,2],-v[:,1]],1); n0=0; I=[]; P=[]; Q=[]; U=[]; J=[]; W=[]; C=[]
    for l in range(3):
        w=D[f'W{l}']; j=np.argsort(-w,1)[:,:4]; q=np.take_along_axis(w,j,1); q=np.round(q/q.sum(1,keepdims=True)*255).astype(int); q[:,0]+=255-q.sum(1); n=Y(D[f'N{l}']); n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
        P.append(I16(Y(D[f'P{l}']),16000)); Q.append(np.round(n*127).astype(np.int8)); U.append(np.round(np.clip(D[f'U{l}'],0,1)*65535).astype(np.uint16)); J.append(j.astype(np.uint8)); W.append(q.astype(np.uint8)); C.append(D[f'C{l}'].astype(np.uint8)); I.append((D[f'I{l}']+n0).astype(np.uint16)); n0+=len(w)
    add(f'p{i}_P',np.concatenate(P),3); add(f'p{i}_N',np.concatenate(Q)); add(f'p{i}_U',np.concatenate(U),2); add(f'p{i}_J',np.concatenate(J)); add(f'p{i}_W',np.concatenate(W)); add(f'p{i}_C',np.concatenate(C)); add(f'p{i}_I',np.concatenate(I),3); A=D['A']; add(f'p{i}_A',I16(np.moveaxis(A,1,-1),16000),1); info['clips'].append(len(A)); info['tris'].append([len(x) for x in I])
    op=lambda s:Image.open(f'{src}/folk{i}{s}.png'); op('').save(f'{dst}/folk{i}.jpg',quality=86,subsampling=0); op('_s').save(f'{dst}/folk{i}_s.jpg',quality=80); op('_n').resize((512,512),Image.LANCZOS).save(f'{dst}/folk{i}_n.jpg',quality=88,subsampling=0); op('_o').resize((512,512),Image.LANCZOS).save(f'{dst}/folk{i}_o.jpg',quality=80)
z=zlib.compress(b''.join(bl),9); open(dst+'/people.bin','wb').write(z); json.dump(dict(info=info,a=m),open(dst+'/people.json','w'),separators=(',',':')); print('people.bin %.2f MB'%(len(z)/1e6),info['tris'])
