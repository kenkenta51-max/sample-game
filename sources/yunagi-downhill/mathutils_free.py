import numpy as np
C=np.array([[1,0,0],[0,0,1],[0,-1,0]],float)      # z-up -> y-up
def quat(R):
    R=C@R@C.T;w,v=np.linalg.eigh(np.array([[R[0,0]-R[1,1]-R[2,2],0,0,0],[R[0,1]+R[1,0],R[1,1]-R[0,0]-R[2,2],0,0],[R[0,2]+R[2,0],R[1,2]+R[2,1],R[2,2]-R[0,0]-R[1,1],0],[R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1],np.trace(R)]])/3,UPLO='L');return v[:,-1]
