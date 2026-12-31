"""Who walks the street: body, clothes, hair, bearing."""
AV='averagemuscle-averageweight'; MN='averagemuscle-minweight'; MX='averagemuscle-maxweight'
CAST=[
 # walkers and people standing about
 dict(body=dict(sex='male',race={'caucasian':1.},wt={AV:.8,MN:.2},h=1.80),gait=dict(swing=1.1,hold=dict(R='pocket')),kind='shirt',hem=.86,ease=.011,taper=.10,ltaper=.09,lease=.009,legs='jeans',hair='side',hue=(.10,.055,.03),neckz=.014,scoop=.30),
 dict(body=dict(sex='female',race={'caucasian':.6,'asian':.4},wt={AV:.7,MN:.3},h=1.67),gait=dict(swing=.7,sway=1.8,hold=dict(R='bag')),kind='knit',hem=.92,ease=.014,taper=.16,bottom='skirt',bz=.44,flare=-.12,lease=.006,legs='skirt',hair='long',hue=(.055,.028,.018),bag='shoulder'),
 dict(body=dict(sex='male',race={'african':1.},wt={AV:1.},h=1.83),gait=dict(swing=1.25,out=9,sway=.8),kind='tee',sleeve='short',slen=.60,hem=.87,ease=.014,taper=.06,bottom='shorts',bz=.05,ltaper=-.02,lease=.016,legs='chino',hair='crop',hue=(.012,.009,.008),neckz=.012),
 dict(body=dict(sex='female',race={'african':.5,'caucasian':.5},wt={AV:1.},h=1.70),gait=dict(swing=.9,sway=1.7,hold=dict(L='bag')),kind='denim',hem=.98,ease=.016,taper=.10,ltaper=.07,lease=.010,legs='chino',hair='curly',neckz=.020,scoop=.04,hue=(.030,.016,.010),stiff=14.,bend=1.5,bag='tote'),
 dict(body=dict(sex='male',race={'caucasian':1.},wt={AV:.5,MX:.5},old=.8,h=1.74),gait=dict(swing=.65,stoop=7,out=10,hold=dict(L='pocket',R='pocket')),kind='coat',hem=.60,ease=.024,taper=.05,flare=-.03,ltaper=.09,mass=.5,stiff=20.,bend=3.,grow=.025,legs='chino',hair='bald',hue=(.42,.40,.37),hat='flat',neckz=.030),
 dict(body=dict(sex='female',race={'caucasian':1.},wt={AV:.8,MN:.2},h=1.72),gait=dict(swing=.85,sway=1.9),kind='coat',hem=.50,ease=.018,taper=.17,flare=-.12,ltaper=.10,lease=.006,mass=.4,stiff=16.,bend=2.,grow=.025,legs='jeans',hair='bob',hue=(.30,.17,.07),bag='shoulder',neckz=.030),
 dict(body=dict(sex='male',race={'asian':1.},wt={AV:.7,MN:.3},h=1.75),gait=dict(swing=.8,stoop=4,out=3,hold=dict(L='strap')),kind='hoodie',hem=.85,ease=.026,taper=.10,slv=.006,ltaper=.08,lease=.014,legs='jeans',hair='mop',hue=(.014,.011,.010),bag='pack',mass=.35,stiff=12.,bend=1.),
 dict(body=dict(sex='male',race={'caucasian':.7,'african':.3},wt={AV:.6,MX:.4},h=1.78),gait=dict(swing=1.,out=6),kind='blazer',hem=.80,ease=.018,taper=.12,ltaper=.09,lease=.011,mass=.4,stiff=22.,bend=4.,grow=.018,legs='chino',hair='side',hue=(.022,.014,.010),beard=1,neckz=.028),
 # already seated
 dict(sit=1,body=dict(sex='female',race={'caucasian':1.},wt={AV:.8,MN:.2},h=1.68),kind='tee',sleeve='short',slen=.55,ease=.010,taper=.14,lease=.008,legs='jeans',hair='bun',hue=(.16,.075,.03),neckz=.010,scoop=.10),
 dict(sit=1,body=dict(sex='male',race={'asian':.3,'caucasian':.7},wt={AV:.7,MX:.3},old=.4,h=1.77),kind='shirt',ease=.016,taper=.08,lease=.012,legs='chino',hair='side',neckz=.014,scoop=.22,hue=(.16,.15,.14),glasses=1),
]
