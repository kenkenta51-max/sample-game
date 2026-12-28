import numpy as np, json, gzip, os
D=os.environ.get('MAKEHUMAN_DATA','makehuman/makehuman/data/')
def load():
    V=[];UV=[];F=[];FT=[];G=[];g=None
    for l in open(D+'3dobjs/base.obj'):
        p=l.split()
        if not p: continue
        if p[0]=='v':V.append([float(x) for x in p[1:4]])
        elif p[0]=='vt':UV.append([float(x) for x in p[1:3]])
        elif p[0]=='g':g=p[1]
        elif p[0]=='f':
            q=[x.split('/') for x in p[1:]];F.append([int(x[0])-1 for x in q]);FT.append([int(x[1])-1 for x in q]);G.append(g)
    V=np.array(V)
    def tgt(n,w):
        for l in open(D+'targets/'+n+'.target'):
            if l[0]=='#' or not l.strip():continue
            i,x,y,z=l.split();V[int(i)]+=w*np.array([float(x),float(y),float(z)])
    tgt('macrodetails/asian-male-young',.5);tgt('macrodetails/caucasian-male-young',.5)
    tgt('macrodetails/universal-male-young-averagemuscle-averageweight',.6)
    tgt('macrodetails/universal-male-young-maxmuscle-averageweight',.2)
    tgt('macrodetails/universal-male-young-averagemuscle-minweight',.2)
    tgt('macrodetails/proportions/male-young-averagemuscle-averageweight-idealproportions',.6)
    sk=json.load(open(D+'rigs/default.mhskel'));J={k:V[v].mean(0) for k,v in sk['joints'].items()}
    # metres, z up, facing -y  (x, -z, y)
    c=lambda a:np.stack([a[...,0],-a[...,2],a[...,1]],-1)*.1
    V=c(V);J={k:c(v) for k,v in J.items()}
    W=json.load(open(D+'rigs/default_weights.mhw'))['weights']
    B={k:dict(parent=b['parent'],head=J[b['head']],tail=J[b['tail']]) for k,b in sk['bones'].items()}
    z0=V[[i for f,g in zip(F,G) if g=='body' for i in f]][:,2].min()
    V[:,2]-=z0
    for b in B.values(): b['head']=b['head']-[0,0,z0];b['tail']=b['tail']-[0,0,z0]
    return V,np.array(UV),F,FT,G,B,W
