import numpy as np
def subdiv(V,Wm,Q):
    e={};V=list(V);Wl=list(Wm);Q2=[]
    def mid(a,b):
        k=(min(a,b),max(a,b))
        if k not in e:e[k]=len(V);V.append((V[a]+V[b])/2);Wl.append((Wl[a]+Wl[b])/2)
        return e[k]
    for q in Q:
        m=[mid(q[i],q[(i+1)%4]) for i in range(4)];c=len(V);V.append(sum(V[i] for i in q)/4);Wl.append(sum(Wl[i] for i in q)/4)
        for i in range(4):Q2.append([q[i],m[i],c,m[i-1]])
    return np.array(V),np.array(Wl),Q2
def normals(V,Q):
    Q=np.array(Q);nn=np.cross(V[Q[:,2]]-V[Q[:,0]],V[Q[:,3]]-V[Q[:,1]]);N=np.zeros_like(V)
    for i in range(4):np.add.at(N,Q[:,i],nn)
    return N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
def smooth(V,Q,it,l=.5,fixb=False):
    Q=np.array(Q);E=np.concatenate([Q[:,[i,(i+1)%4]] for i in range(4)]);E=np.unique(np.sort(E,1),axis=0)
    c=np.zeros(len(V));np.add.at(c,E[:,0],1);np.add.at(c,E[:,1],1)
    for _ in range(it):
        S=np.zeros_like(V);np.add.at(S,E[:,0],V[E[:,1]]);np.add.at(S,E[:,1],V[E[:,0]]);V=V+l*(S/c[:,None]-V)
    return V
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
