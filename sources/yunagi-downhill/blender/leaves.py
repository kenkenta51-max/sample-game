"""Leaf sheet: twigs put together from photographed leaves. Four tiles: two tree twigs, flowering window-box plants, hedge."""
import sys, numpy as np
from PIL import Image, ImageFilter
SRC,OUT=sys.argv[1:3]; rng=np.random.default_rng(5); T=1024
def cut(path,boxes):
    im=Image.open(path).convert('RGB'); a=np.asarray(im).astype(int).max(2); m=Image.fromarray(((np.clip((a-26)/34,0,1))*255).astype(np.uint8)).filter(ImageFilter.MinFilter(3)); im=im.convert('RGBA'); im.putalpha(m); w,h=im.size
    return [im.crop((int(x0*w),int(y0*h),int(x1*w),int(y1*h))) for x0,y0,x1,y1 in boxes]
isl=cut(f'{SRC}/island_tree_02/textures/island_tree_02_leaves_diff_1k.jpg',[(.01,.01,.15,.42),(.16,.01,.34,.40),(.36,.01,.48,.36),(.51,.03,.66,.37),(.69,.01,.82,.42),(.01,.62,.18,.97),(.21,.57,.36,.97),(.41,.60,.57,.97)])
per=cut(f'{SRC}/periwinkle_plant/textures/periwinkle_plant_diff_1k.jpg',[(.30,.78,.62,.97),(.59,.78,.89,.97),(.56,.64,.76,.76),(.58,.26,.77,.36),(.59,.06,.77,.15)]); flo=cut(f'{SRC}/periwinkle_plant/textures/periwinkle_plant_diff_1k.jpg',[(.29,.23,.54,.49),(.78,.58,.98,.78)])
per=[p.rotate(90,expand=True) for p in per]
def tone(im,k,warm=0,sat=1.):
    a=np.asarray(im).astype(np.float32); c=a[...,:3]; g=c.mean(2,keepdims=True); c=(g+(c-g)*sat)*k; c[...,0]*=1+warm; c[...,2]*=1-warm; a[...,:3]=np.clip(c,0,255); return Image.fromarray(a.astype(np.uint8))
def put(cv,im,x,y,size,ang,shade):
    w,h=im.size; s=size/h; q=im.resize((max(2,int(w*s)),max(2,int(h*s))),Image.LANCZOS).rotate(ang,expand=True,resample=Image.BICUBIC); sh=Image.new('RGBA',q.size,(8,12,4,0)); sh.putalpha(q.getchannel('A').filter(ImageFilter.GaussianBlur(4)).point(lambda v:int(v*.45))); X,Y=int(x-q.size[0]/2),int(y-q.size[1]/2)
    a=np.asarray(cv.getchannel('A')); cv.alpha_composite(sh,(max(0,X+4),max(0,Y+6))); 
    cv.putalpha(Image.fromarray(a)); q=tone(q,shade); cv.alpha_composite(q,(max(0,X),max(0,Y)))
def twig(kind,n,size,seed):
    r=np.random.default_rng(seed); cv=Image.new('RGBA',(T,T),(46,60,22,0)); st=[]
    for i in range(n): a=r.random()*6.283; d=np.sqrt(r.random())*T*.345; st.append((d,a))
    st.sort(key=lambda q:-q[0])
    for j,(d,a) in enumerate(st):
        x=T/2+np.cos(a)*d; y=T/2+np.sin(a)*d*.95; k=.55+.55*(j/n)**.7
        if kind=='tree': im=tone(isl[int(r.integers(8))],1.,-.02+.10*(r.random()<.12),.92)
        elif kind=='hedge': im=tone(per[int(r.integers(3))],.72,-.03,.8)
        else: im=per[int(r.integers(5))] if r.random()<.62 else flo[int(r.integers(2))]
        put(cv,im,x,y,size*(.75+.5*r.random()),-np.degrees(a)-90+r.normal()*42,k*(.85+.3*r.random()))
    return cv
S=Image.new('RGBA',(2*T,2*T))
for i,c in enumerate([twig('tree',58,250,1),twig('tree',46,280,2),twig('flower',70,190,3),twig('hedge',120,170,4)]):
    a=np.asarray(c).astype(np.float32); al=a[...,3:]/255; rgb=np.dstack([np.asarray(Image.fromarray(np.clip(a[...,k]*al[...,0],0,255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(24)),np.float32) for k in range(3)]); w=np.asarray(Image.fromarray((al[...,0]*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(24)),np.float32)[...,None]/255; fill=rgb/np.maximum(w,.02); a[...,:3]=a[...,:3]*al+fill*(1-al); S.paste(Image.fromarray(np.clip(a,0,255).astype(np.uint8)),((i%2)*T,(i//2)*T))
S=S.resize((T,T),Image.LANCZOS); S.convert('RGB').save(f'{OUT}/leaves.jpg',quality=86); S.getchannel('A').save(f'{OUT}/leaves_a.jpg',quality=80); S.save(f'{OUT}/leaves.png'); print('ok')
