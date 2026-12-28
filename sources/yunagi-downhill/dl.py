import json,urllib.request,os,sys,concurrent.futures as cf
H={'User-Agent':'asset-fetch'}
def get(u):return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=120).read()
def files(k):return json.loads(get('https://api.polyhaven.com/files/'+k))
jobs=[]
def save(u,p):
    if os.path.exists(p) and os.path.getsize(p)>0:return
    os.makedirs(os.path.dirname(p) or '.',exist_ok=True);open(p,'wb').write(get(u))
def model(k,r='1k'):
    f=files(k)['gltf'][r]['gltf'];d='models/'+k+'/'
    jobs.append((f['url'],d+k+'.gltf'))
    for n,x in f['include'].items():
        assert '..' not in n;jobs.append((x['url'],d+n))
def tex(k,r='1k',maps=('Diffuse',)):
    f=files(k)
    for m in maps:
        jobs.append((f[m][r]['jpg']['url'],f'tex/{k}_{m}_{r}.jpg'))
for a in sys.argv[1:]:
    p=a.split(':')
    if p[0]=='m':model(*p[1:3])
    elif p[0]=='t':tex(p[1],p[2],p[3].split(','))
    elif p[0]=='h':jobs.append((files(p[1])['hdri'][p[2]]['hdr']['url'],p[1]+'_'+p[2]+'.hdr'))
with cf.ThreadPoolExecutor(8) as ex:
    for f in [ex.submit(save,*j) for j in jobs]:f.result()
