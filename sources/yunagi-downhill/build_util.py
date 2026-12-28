import numpy as np
src=open('build.py').read();a=src.index('def subdiv');b=src.index("tq=[f for");exec(src[a:b])
def smooth_in(V,Q,it):      # smooth but keep open edges on their own curve
    from collections import Counter
    Q=np.array(Q);E=np.sort(np.concatenate([Q[:,[i,(i+1)%4]] for i in range(4)]),1);E,c=np.unique(E,axis=0,return_counts=True)
    bd=np.zeros(len(V),bool);be=E[c==1];bd[be.ravel()]=True;S0=smooth_mat(len(V),E);
    for _ in range(it):
        U=S0(V);W=V.copy();s=np.zeros_like(V);n=np.zeros(len(V));np.add.at(s,be[:,0],V[be[:,1]]);np.add.at(s,be[:,1],V[be[:,0]]);np.add.at(n,be.ravel(),1)
        W[~bd]+=.5*(U[~bd]-V[~bd]);W[bd]+=.4*(s[bd]/n[bd,None]-V[bd]);V=W
    return V
def smooth_mat(n,E):
    from scipy.sparse import coo_matrix
    A=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr();d=np.asarray(A.sum(1)).ravel()
    return lambda V:(A@V)/d[:,None]
