"""How each passer-by carries themselves: the common walk of people.pose, changed by a few habits per person."""
import numpy as np, people as P
from people import Rx,Ry,Rz,rad
def pose(cl,p,HD,TL,c):
    g=dict(swing=1.,sway=1.,stoop=0.,knee=1.,out=0.,hold=None); g.update(c.get('gait',{})); R,pos=P.pose(cl,p,HD,TL); w=2*np.pi*p
    if cl in('walk','stand','chat','phone'):
        S=Rx(rad(g['stoop'])); H=Rz(rad(3.)*(g['sway']-1)*np.cos(w))@Ry(rad(2.8)*(g['sway']-1)*np.sin(w)) if cl=='walk' else np.eye(3); R['hips']=H@R['hips']
        for b in ('spine','chest'): R[b]=S@R[b]
        R['neck']=Rx(rad(g['stoop']*.4))@R['neck']; walk=cl=='walk'
        for s in 'LR':
            sg=1 if s=='L' else -1; q=(p+(0 if s=='L' else .5))%1
            if walk: R['thigh'+s]=R['thigh'+s]@Ry(-sg*rad(g['out'])*.5); R['foot'+s]=Rz(sg*rad(g['out']))@R['foot'+s]
            hold=g['hold'] or {}; hs=hold.get(s)
            if hs is None and (not walk): continue
            sw=-22*np.cos(2*np.pi*q)*g['swing'] if walk else 2*np.sin(w); ab=9; eb=16-12*np.cos(2*np.pi*q)*g['swing'] if walk else 14
            if hs=='pocket': ab,sw,eb=17,-14+(3*np.cos(2*np.pi*q) if walk else 0),52
            if hs=='strap': ab,sw,eb=10,16+2*np.sin(w),118
            if hs=='bag': ab,sw,eb=12,(-6*np.cos(2*np.pi*q) if walk else 0),4
            if cl in('phone','chat') and hs!='bag' and not(cl=='phone' and s=='L'): continue
            ua=np.array([sg*np.sin(rad(ab)),-np.sin(rad(sw)),-np.cos(rad(sw))]); fa=np.array([sg*(.02 if hs is None else .10 if hs=='bag' else -.16 if hs=='pocket' else -.22),-np.sin(rad(sw+eb)),-np.cos(rad(sw+eb))]); ur=TL['uarm'+s]-HD['uarm'+s]; fr=TL['farm'+s]-HD['farm'+s]; Cc=R['chest']; R['uarm'+s]=P.align(ur,Cc@ua); R['farm'+s]=P.align(R['uarm'+s]@fr,Cc@fa)@R['uarm'+s]; R['hand'+s]=R['farm'+s] if hs!='bag' else P.align(R['farm'+s]@fr,np.array([sg*.05,-.03,-1.]))@R['farm'+s]
        pos={'hips':pos['hips']}
        for b in P.BN[1:]: pos[b]=pos[P.PAR[b]]+R[P.PAR[b]]@(HD[b]-HD[P.PAR[b]])
    return R,pos
