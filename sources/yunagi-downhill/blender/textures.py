"""Pack the photographed surfaces into matching layers: colour (tint mask in alpha) and normal.xy / roughness / height."""
import sys, os, json, urllib.request, concurrent.futures as cf, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter
from geo import LAYERS
SRC,OUT=sys.argv[1],sys.argv[2]; N=1024; os.makedirs(SRC,exist_ok=True); os.makedirs(OUT,exist_ok=True)
SET=dict(brick_a='factory_brick',brick_b='red_brick_03',brick_c='yellow_brick',brick_p='brick_wall_13',stone='white_sandstone_blocks_02',plaster='painted_plaster_wall',plaster2='plastered_wall_04',slate='roof_slates_03',trim='concrete_wall_007',pave='concrete_pavement',cobble='cobblestone_square',asphalt='asphalt_04',metal='metal_plate',stucco='white_stucco_02',fabric='denim_fabric_04',paint='wood_table_worn')
NEUTRAL=dict(brick_p=.72,plaster=.86,plaster2=.86,trim=.85,metal=.85,stucco=.86,fabric=.85)   # recoloured by the tint
H={'User-Agent':'asset-fetch'}; get=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=90).read()
def fetch(k):
    f=json.loads(get('https://api.polyhaven.com/files/'+k)); out={}
    for m,ks in dict(c=['Diffuse','diffuse'],n=['nor_gl'],r=['Rough'],h=['Displacement'],a=['AO']).items():
        for q in ks:
            if q in f and '1k' in f[q] and 'jpg' in f[q]['1k']:
                p=f'{SRC}/{k}_{m}.jpg'
                if not os.path.exists(p): open(p,'wb').write(get(f[q]['1k']['jpg']['url']))
                out[m]=p
    return out
im=lambda p,m='RGB':np.asarray(Image.open(p).convert(m).resize((N,N),Image.LANCZOS),np.float32)/255
toL=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); toS=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-9,None)**(1/2.4)-.055)
def save(n,col,nr): Image.fromarray((np.clip(col,0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/{n}.jpg',quality=84,subsampling=0 if n in('signs','props') else 2); Image.fromarray((np.clip(nr,0,1)*255+.5).astype(np.uint8)).save(f'{OUT}/{n}_n.jpg',quality=86,subsampling=0)
def surface(n,files):
    c=toL(im(files['c'])); nm=im(files['n']); ro=im(files['r'],'L') if 'r' in files else np.full((N,N),.8,np.float32); h=im(files['h'],'L') if 'h' in files else np.full((N,N),.5,np.float32); ao=im(files['a'],'L') if 'a' in files else np.ones((N,N),np.float32)
    # flatten slow brightness drift so repeats don't show
    lum=c.mean(2); lo=gaussian_filter(lum,N/7,mode='wrap'); c=c*(lum.mean()/lo)[...,None]**.8
    if n in NEUTRAL: m=c.mean((0,1)); c=c/m; g=c.mean(2,keepdims=True); c=(g+(c-g)*.6)*NEUTRAL[n]
    c=c*(.35+.65*ao[...,None]); lo,hi=np.percentile(h,[1,99]); h=np.clip((h-lo)/(hi-lo+1e-6),0,1)
    save(n,toS(np.clip(c,0,1)),np.dstack([nm[...,0],nm[...,1],ro])); Image.fromarray((h*255).astype(np.uint8)).save(f'{OUT}/{n}_h.png'); print(n,c.mean((0,1)).round(3),'rough',ro.mean().round(2))
def wrapnoise(kx,ky,seed):
    r=np.random.default_rng(seed); f=np.fft.fft2(r.normal(size=(N,N))); a=np.abs(np.fft.fftfreq(N)*N)[None]; b=np.abs(np.fft.fftfreq(N)*N)[:,None]; x=np.fft.ifft2(f*np.exp(-(a/kx)**2-(b/ky)**2)).real; return (x-x.mean())/x.std()
def nrm(h,k): return np.dstack([.5-k*(np.roll(h,-1,1)-np.roll(h,1,1)),.5+k*(np.roll(h,-1,0)-np.roll(h,1,0))])
def paint():            # old gloss on joinery: brush marks, dust, a few chips
    h=.55*wrapnoise(150,6,1)+.35*wrapnoise(320,20,2)+.3*wrapnoise(14,10,3); d=wrapnoise(20,5,4)*.5+wrapnoise(90,60,5)*.5; chip=np.clip((wrapnoise(55,38,6)+.35*wrapnoise(200,150,7)-3.0)*4,0,1)
    c=np.repeat((.84+.030*h+.045*d)[...,None],3,2)*(1-chip[...,None]*np.array([.35,.45,.55])); n=nrm(h*.6-chip*3,.055); return c,np.dstack([n,.46+.07*d+.3*chip])
def metal():
    d=wrapnoise(14,14,14)*.6+wrapnoise(110,20,15)*.4; c=.82+.07*d; n=nrm(wrapnoise(10,10,16)*2,.05); return np.repeat(c[...,None],3,2),np.dstack([n,.50+.09*d])
def fabric():
    y,x=np.mgrid[0:N,0:N]/N*2*np.pi; w=np.sin(x*180)*.5+np.sin(y*180)*.5; d=wrapnoise(12,9,24); c=.84+.035*w+.05*d; n=nrm(w*.4+wrapnoise(9,5,25)*4,.05); return np.repeat(c[...,None],3,2),np.dstack([n,np.full((N,N),.9)])
def signs():
    from facade import SIGNS
    g=Image.new('L',(N*2,N*2),0); d=ImageDraw.Draw(g)
    for i,t in enumerate(SIGNS):
        caps=t==t.upper(); f=ImageFont.truetype('Carlito-Bold.ttf' if caps else 'Caladea-BoldItalic.ttf',84 if caps else 92); y=(i+.5)*128
        if caps:
            sp=16; w=sum(d.textlength(ch,f)+sp for ch in t)-sp; x=N-w/2
            for ch in t: d.text((x,y),ch,255,f,anchor='lm'); x+=d.textlength(ch,f)+sp
        else: d.text((N,y),t,255,f,anchor='mm')
    m=np.asarray(g.resize((N,N),Image.LANCZOS),np.float32)/255; sh=np.asarray(Image.fromarray((np.roll(m,(3,1),(0,1))*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2)),np.float32)/255
    b=np.asarray(Image.fromarray((m*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)),np.float32)/255; p,pn=paint(); gold=np.array([.66,.52,.27])
    c=p*(1-.45*sh[...,None])*(1-m[...,None])+gold*(.85+.15*wrapnoise(40,30,31)[...,None]*.3)*m[...,None]; n=nrm(b*9,.10)+pn[...,:2]-.5
    save('signs',toS(np.clip(c,0,1)),np.dstack([n,np.where(m>.5,.34,pn[...,2])])); Image.fromarray(((1-m)*255).astype(np.uint8)).save(f'{OUT}/signs_t.png'); Image.fromarray((128+b*100).astype(np.uint8)).save(f'{OUT}/signs_h.png')
if __name__=='__main__':
    todo={n:k for n,k in SET.items() if n not in('paint','metal','fabric')}
    with cf.ThreadPoolExecutor(8) as ex: F=dict(zip(todo,ex.map(fetch,todo.values())))
    for n,f in F.items(): surface(n,f)
    for n,fn in (('paint',paint),('metal',metal),('fabric',fabric)): c,m=fn(); save(n,toS(np.clip(c,0,1)),m); Image.fromarray(np.full((N,N),128,np.uint8)).save(f'{OUT}/{n}_h.png')
    signs()
