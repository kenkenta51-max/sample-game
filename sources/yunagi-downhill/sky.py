import numpy as np
from PIL import Image
def rd(p):
    f=open(p,'rb');
    while f.readline().strip():pass
    _,h,_,w=f.readline().split();h=int(h);w=int(w);d=np.frombuffer(f.read(),np.uint8);o=0;out=np.zeros((h,w,4),np.uint8)
    for y in range(h):
        assert d[o]==2;o+=4
        for c in range(4):
            x=0
            while x<w:
                k=int(d[o]);o+=1
                if k>128:out[y,x:x+k-128,c]=d[o];o+=1;x+=k-128
                else:out[y,x:x+k,c]=d[o:o+k];o+=k;x+=k
    return out[...,:3].astype(np.float32)*np.exp2(out[...,3:].astype(np.float32)-136)
a=rd('ph/table_mountain_1_puresky_4k.hdr');np.save('sky.npy',a);h,w,_=a.shape
L=a@[.2126,.7152,.0722];iy,ix=np.unravel_index(L.argmax(),L.shape);print(a.shape,'max',L.max(),'sun az(u)',ix/w,'elev deg',90-180*(iy+.5)/h)
for q in(50,90,99,99.9,99.99):print(q,np.percentile(L[:h//2],q))
m=L>L.max()*.1;print('sunpix',m.sum(),a[m].mean(0))
om=np.cos((np.arange(h)+.5)/h*np.pi-np.pi/2)[:,None]*(np.pi/h)*(2*np.pi/w)
hi=np.maximum(L-20,0);print('sun irradiance',((a*(L>20)[...,None])*om[...,None]).sum((0,1)),'sky irr',((np.minimum(a,20))[:h//2]*om[:h//2,:,None]*np.sin(np.pi/2-(np.arange(h//2)+.5)/h*np.pi)[:,None,None]).sum((0,1)))
