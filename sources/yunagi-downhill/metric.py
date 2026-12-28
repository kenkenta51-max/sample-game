import numpy as np,sys
from build_util import normals
def folds(X,Q):            # fraction of neighbouring quads whose normals oppose, and stretched edges
    Q=np.asarray(Q);fn=np.cross(X[Q[:,2]]-X[Q[:,0]],X[Q[:,3]]-X[Q[:,1]]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12
    e={};pr=[]
    for i,q in enumerate(Q):
        for a in range(4):
            k=(min(q[a],q[(a+1)%4]),max(q[a],q[(a+1)%4]))
            if k in e:pr.append((e[k],i))
            else:e[k]=i
    pr=np.array(pr);return pr,(fn[pr[:,0]]*fn[pr[:,1]]).sum(1)
if __name__=='__main__':
    z=np.load('dress.npz')
    for g in('jeans','shirt'):
        for f in(24,62,95,130,150):print(g,f,'folds',int((folds(z[g][f],z[g+'_q'])[1]<0).sum()))
