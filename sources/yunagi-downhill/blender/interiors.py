"""Furnish 8 shops and 6 flats, light them with ordinary warm lamps and photograph each as a panorama. The game looks into them through the glass."""
import bpy, sys, math, numpy as np
from mathutils import Vector
from geo import lin
MOD,TEX,OUT=sys.argv[1:4]; WH=[int(x) for x in sys.argv[4].split(',')]; SPP=int(sys.argv[5])
SHOP=(7.,3.1,5.5); FLAT=(4.,2.6,4.)
def go(n):
    g=np.random.default_rng(100+n); shop=n<8; W,H,D=SHOP if shop else FLAT; bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; mats={}; batch={}
    U=lambda a,b:a+(b-a)*g.random(); pick=lambda l:l[int(g.random()*len(l))]
    def mat(c,rough=.6,tex=None,em=0,metal=0,scale=1.):
        c=tuple(np.round(lin(c) if isinstance(c,int) else c,3)); k=(c,rough,tex,em,metal,scale)
        if k in mats: return mats[k]
        m=bpy.data.materials.new('m'); m.use_nodes=True; t=m.node_tree; b=t.nodes['Principled BSDF']; b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal; b.inputs['Base Color'].default_value=(*c,1)
        if em: b.inputs['Emission Color'].default_value=(*c,1); b.inputs['Emission Strength'].default_value=em
        if tex:
            i=t.nodes.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(f'{TEX}/{tex}.jpg',check_existing=True); i.projection='BOX'; i.projection_blend=.1; tc=t.nodes.new('ShaderNodeTexCoord'); mp=t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value=(scale,)*3; x=t.nodes.new('ShaderNodeMix'); x.data_type='RGBA'; x.blend_type='MULTIPLY'; x.inputs[0].default_value=1; x.inputs[7].default_value=(*c,1); t.links.new(tc.outputs['Object'],mp.inputs[0]); t.links.new(mp.outputs[0],i.inputs[0]); t.links.new(i.outputs[0],x.inputs[6]); t.links.new(x.outputs[2],b.inputs['Base Color'])
        mats[k]=m; return m
    # every box/can goes to one mesh per material: x right, y up, z towards the window (0) / back (-D)
    def add(m,V,F): b=batch.setdefault(m,([],[])); o=len(b[0]); b[0].extend([(v[0],-v[2],v[1]) for v in V]); b[1].extend([[i+o for i in f] for f in F])
    def box(m,x0,x1,y0,y1,z0,z1,rot=0):
        cx,cz=(x0+x1)/2,(z0+z1)/2; c,s=math.cos(rot),math.sin(rot); V=[]
        for y in (y0,y1):
            for x,z in ((x0,z0),(x1,z0),(x1,z1),(x0,z1)): dx,dz=x-cx,z-cz; V.append((cx+dx*c-dz*s,y,cz+dx*s+dz*c))
        add(m,V,[(0,1,2,3),(7,6,5,4),(4,5,1,0),(5,6,2,1),(6,7,3,2),(7,4,0,3)])
    def lathe(m,x,y,z,pr,n=12):
        V=[(x+r*math.cos(6.2832*i/n),y+h,z+r*math.sin(6.2832*i/n)) for r,h in pr for i in range(n)]; F=[(j*n+i,(j+1)*n+i,(j+1)*n+(i+1)%n,j*n+(i+1)%n) for j in range(len(pr)-1) for i in range(n)]; add(m,V,F+[tuple(range((len(pr)-1)*n,len(pr)*n))])
    def light(x,y,z,p,size=.12,c=(1.,.68,.38)): l=bpy.data.lights.new('l','POINT'); l.energy=p; l.color=c; l.shadow_soft_size=size; o=bpy.data.objects.new('l',l); o.location=(x,-z,y); sc.collection.objects.link(o)
    def pendant(x,z,y,p,col,r=.16):
        m=mat(col,.4,metal=.3); box(mat(0x111111),x-.006,x+.006,y+.2,H,z-.006,z+.006); lathe(m,x,y,z,[(r,0),(r*.95,.03),(r*.55,.14),(.03,.2)],20); lathe(mat((1.,.66,.34),.5,em=9),x,y-.03,z,[(.02,0),(.045,.03),(.045,.06),(.02,.09)],10); light(x,y-.10,z,p)
    wallc=[0xcdbb98,0xd8cfba,0xb9c4b0,0x5a4632,0xd6d2c8,0x8c8a80,0x6a3f33,0xb5bfc4][n] if shop else pick([0xd4c6a8,0xc7b59a,0xb8c0b4,0xd9cbb8,0xbfa58c,0xa9b2ba]); floor=mat(0x9a6d44 if n not in(1,5) else 0xb0a898,.35,'paint' if n not in(1,5) else 'pave',scale=.8)
    wm=mat(wallc,.85,'plaster',scale=.5) if n!=3 else mat(0x7a5537,.6,'paint'); 
    box(floor,-W/2,W/2,-.05,0,-D,0); box(mat(0xe2ddd0,.9),-W/2,W/2,H,H+.05,-D,0); box(wm if n not in(0,6) else mat((1.1,1.05,1.),.8,'brick_a',scale=.66),-W/2,W/2,0,H,-D-.05,-D); box(wm,-W/2-.05,-W/2,0,H,-D,0); box(wm,W/2,W/2+.05,0,H,-D,0)
    for q in ((-W/2,W/2,0,.12,-D,-D+.02),(-W/2,-W/2+.02,0,.12,-D,0),(W/2-.02,W/2,0,.12,-D,0),(-W/2,W/2,H-.1,H,-D,-D+.05)): box(mat(0xd8d2c4,.5),*q)
    wood=mat(0x9c6a3e,.45,'paint',scale=1.3); dark=mat(0x3a2618,.4,'paint',scale=1.3); steel=mat(0x9a9a98,.25,metal=1.)
    def shelf(x0,x1,z,y0,y1,levels,m,fill,d=.32,side=0):
        """side 0 back wall, -1/1 side walls (then x runs along z)"""
        T=(lambda a,b,c,e,f,h:(a,b,c,e,f,h)) if side==0 else (lambda a,b,c,e,f,h:((-W/2+(f-z) if side<0 else W/2-(h-z)),(-W/2+(h-z) if side<0 else W/2-(f-z)),c,e,a,b))
        put=lambda mm,a,b,c,e,f,h: box(mm,*T(a,b,c,e,f,h))
        for x in np.linspace(x0,x1,max(2,int((x1-x0)/1.1)+1)): put(m,x-.015,x+.015,y0,y1,z,z+d)
        ys=np.linspace(y0,y1,levels+1); put(m,x0,x1,y0,y1,z,z+.01)
        for i,y in enumerate(ys):
            put(m,x0,x1,y-.012,y+.012,z,z+d)
            if i<levels: fill(put,x0+.03,x1-.03,y+.012,ys[i+1]-.03,z+.03,z+d-.02,lambda a,yy,f:(lambda q:((q[0]+q[1])/2,yy,(q[4]+q[5])/2))(T(a,a,yy,yy,f,f)))
    def books(put,a,b,y0,y1,z0,z1,_):
        x=a
        while x<b-.05:
            w=U(.018,.05); h=min(y1-y0,U(.20,.30)); 
            if g.random()<.05: x+=U(.05,.2); continue
            put(mat(pick([0x7a2b22,0x2b4a5c,0x20382c,0xc2b391,0x3a3028,0x8a6a2c,0x54616a,0xa6452c,0xd8d2c2,0x3c2c4a]),.7),x,x+w*.94,y0,y0+h,z0+U(0,.05),z1-.02); x+=w
    def bottles(put,a,b,y0,y1,z0,z1,pt):
        x=a+.04
        while x<b-.03:
            if g.random()<.93:
                h=min(y1-y0-.02,.30); m=mat(pick([0x1c2a16,0x25160e,0x20301e,0x4a2a10,0x6b1f1a]),.12); 
                for f in (z0+.06,z1-.05): X,Y,Z=pt(x,y0,f); lathe(m,X,Y,Z,[(.037,0),(.037,h*.6),(.014,h*.76),(.014,h)],9); lathe(mat(pick([0xe6dfcc,0xd9c9a0,0xc8c2b0]),.7),X,Y+h*.16,Z,[(.0378,0),(.0378,h*.28)],9)
            x+=.088
    def jars(put,a,b,y0,y1,z0,z1,pt):
        x=a+.08
        while x<b-.06:
            r=U(.045,.075); h=min(y1-y0-.02,U(.12,.26)); X,Y,Z=pt(x,y0,(z0+z1)/2); lathe(mat(pick([0xb8803a,0x8c3a24,0xd8c8a0,0x5e6a3a,0x9aa6a0,0xc8a060,0xe0dccf]),.35),X,Y,Z,[(r,0),(r,h*.85),(r*.8,h*.9)],10); lathe(mat(pick([0x2a2a2a,0xa88844,0xd0cabc]),.4),X,Y+h*.9,Z,[(r*.85,0),(r*.85,h*.1)],10); x+=r*2+U(.01,.06)
    def bread(put,a,b,y0,y1,z0,z1,pt):
        x=a+.1
        while x<b-.1: r=U(.06,.12); X,Y,Z=pt(x,y0,U(z0+.08,z1-.06)); lathe(mat(pick([0xb06a2c,0x94501e,0xc88844,0xd09a58]),.7),X,Y,Z,[(r*.8,0),(r,r*.35),(r*.8,r*.75),(r*.35,r*.95)],10); x+=r*1.9
    def boxes(put,a,b,y0,y1,z0,z1,_):
        x=a
        while x<b-.1:
            w=U(.10,.32); h=min(y1-y0,U(.10,.36)); put(mat(pick([0x9c3324,0x2f5a72,0xcfc4a8,0x6a7a4a,0xc58a2c,0x3c3c3c,0xa88c68,0xe0dcd0]),.6),x,x+w*.95,y0,y0+h,z0,z1-U(0,.08)); x+=w+U(0,.04)
    person=lambda *a:None                              # people belong in the street; a stand-in doll would spoil the room
    def counter(x0,x1,z,m,h=1.0,d=.65): box(m,x0,x1,0,h-.04,z,z+d); box(mat(0xd6cfc0,.2),x0-.03,x1+.03,h-.04,h,z-.02,z+d+.04); [box(mat(0x1a1410),x,x+.01,.1,h-.12,z+d,z+d+.004) for x in np.arange(x0+.5,x1,.5)]
    def frame(x,y,w,h,c,z=-D): box(mat(pick([0x2a2018,0xa88844,0xe0dcd0]),.4),x-w/2,x+w/2,y-h/2,y+h/2,z,z+.03); box(mat(0xe8e4da,.8),x-w/2+.02,x+w/2-.02,y-h/2+.02,y+h/2-.02,z,z+.033); box(mat(c,.8),x-w/2+.07,x+w/2-.07,y-h/2+.07,y+h/2-.07,z,z+.036); box(mat(pick([0x2b4a5c,0x8a6a2c,0x5c6a4c]),.8),x-w/4,x+w/5,y-h/4,y+h/8,z,z+.039)
    def table(x,z,r=.34): lathe(dark,x,.70,z,[(r,0),(r,.035)],24); lathe(mat(0x1c1c1c,.4,metal=.6),x,0,z,[(.2,0),(.18,.03),(.025,.05),(.025,.7)],12); lathe(mat(0xe8e4d8,.3),x+.1,.735,z,[(.03,0),(.045,.07)],12); lathe(mat(0xe8e4d8,.3),x-.12,.735,z+.05,[(.07,0),(.08,.012)],14)
    def chair(x,z,rot): c,s=math.cos(rot),math.sin(rot); P=lambda a,b:(x+a*c-b*s,z+a*s+b*c); m=dark; q=P(0,0); box(m,q[0]-.2,q[0]+.2,.43,.46,q[1]-.2,q[1]+.2,rot); [box(m,P(a,b)[0]-.015,P(a,b)[0]+.015,0,.45 if b>0 else .88,P(a,b)[1]-.015,P(a,b)[1]+.015,rot) for a in(-.17,.17) for b in(-.18,.18)]; q=P(0,-.18); box(m,q[0]-.18,q[0]+.18,.70,.86,q[1]-.01,q[1]+.01,rot)
    def plant(x,y,z,k=1.):
        lathe(mat(pick([0x9a5a3a,0xd6d0c2,0x3a4448]),.7),x,y,z,[(.09*k,0),(.13*k,.22*k),(.12*k,.22*k)],14)
        for i in range(int(26*k)+8): a=U(0,6.28); t=U(.3,1.25); L_=U(.18,.42)*k; p=np.array([x,y+.2*k,z]); d=np.array([math.cos(a)*math.sin(t),math.cos(t),math.sin(a)*math.sin(t)]); sd=np.array([-math.sin(a),0,math.cos(a)])*.045*k; q=p+d*L_; e=q+(d+np.array([0,-.8,0]))*L_*.5; m=mat(pick([0x35521f,0x46662a,0x2a4420,0x5a7434]),.5); add(m,[p,q-sd,e,q+sd],[(0,1,2,3)])
    if n==0:                                             # café
        counter(-.6,3.2,-D+1.1,wood,1.1); shelf(-.4,3.2,-D,1.35,2.5,3,dark,lambda *a:(bottles if g.random()<.5 else jars)(*a)); box(steel,.7,1.5,1.1,1.55,-D+1.2,-D+1.65); person(2.2,-D+.75,0,0x2a3a34,0x222222); [table(x,z) or chair(x-.55,z,1.57) or chair(x+.55,z,-1.57) for x,z in((-2.5,-1.1),(-.5,-1.2),(1.8,-1.1),(-2.4,-3.),(2.4,-2.7))]; person(-1.95,-1.12,1.57,0x7a3a30,0x2a2a35); [frame(-2.4+i*.8,1.75,.5,.65,pick([0xc8b080,0x6a7a80,0xa86a4a])) for i in range(2)]; [pendant(x,-1.3,2.05,26,0x20302a) for x in(-2.4,-.4,1.8)]; [pendant(x,-D+1.5,2.1,24,0x20302a,.13) for x in(.2,1.4,2.6)]; plant(3.1,0,-.5,1.5)
    elif n==1:                                           # bakery, deli
        shelf(-3.3,3.3,-D,.9,2.4,4,wood,bread,.45); counter(-3.,2.2,-2.6,mat(0xe2dccd,.3),.95,.7); box(mat(0xcfe0e0,.05),-3.,2.2,.95,.96,-2.6,-1.9); [lathe(mat(pick([0xb06a2c,0xc88844,0xe6d8b0,0x6a2a22,0xd8b0a0]),.6),x,.97,z,[(.05,0),(.06,.03),(.04,.07)],10) for x in np.arange(-2.9,2.1,.15) for z in(-2.45,-2.25,-2.05)]; person(-.9,-3.2,0,0xe0dcd2,0x2a2a2a); person(1.2,-1.2,0,0x46566a,0x3a3028); [pendant(x,-2.2,2.15,34,0xd8d2c4,.17) for x in(-2.4,-.8,.8,2.4)]; [lathe(wood,x,0,-.6,[(.2,0),(.26,.4)],16) or [box(mat(0xb87838,.7),x-.15+i*.05,x-.11+i*.05,.3,.95+U(-.1,.05),-.65+U(-.06,.06),-.61,U(-.2,.2)) for i in range(6)] for x in(-2.6,2.7)]
    elif n==2:                                           # flowers
        for z,y in ((-.6,.0),(-1.1,.35),(-1.6,.7)):
            box(wood,-3.2,3.2,y-.03 if y else 0,y+.001,z-.25,z+.25)
            for x in np.arange(-3.,3.05,.42):
                lathe(mat(pick([0x8a9094,0x3a4448,0xb8b0a0]),.3,metal=.7),x,y,z,[(.10,0),(.13,.28)],14); c=pick([0xd9a0a8,0xc23a44,0xe8dcc0,0xd8a030,0x8a5aa8,0xe07a50])
                for i in range(16): a=U(0,6.28); r=U(0,.17); yy=y+.42+U(-.06,.12); lathe(mat(c,.7),x+r*math.cos(a),yy,z+r*math.sin(a),[(.012,0),(.036,.02),(.030,.045),(.01,.05)],7); box(mat(0x3a5a26,.6),x+r*.6*math.cos(a)-.004,x+r*.6*math.cos(a)+.004,y+.2,yy,z+r*.6*math.sin(a)-.004,z+r*.6*math.sin(a)+.004)
        [plant(x,0,-D+.5,2.2) for x in(-3,-2,2.1,3.)]; [plant(x,U(1.6,1.9),-D+.3,1.) for x in np.arange(-1.4,1.6,.5)]; box(wood,-1.7,1.7,1.55,1.59,-D,-D+.4); counter(-1.4,1.2,-3.6,wood); person(.3,-4.3,0,0x52663a,0x22303a); [pendant(x,-1.5,2.3,40,0x3a4448,.18) for x in(-2.3,0,2.3)]
    elif n==3:                                           # books, records
        shelf(-3.4,3.4,-D,.1,2.75,8,dark,books); shelf(-D+.4,-.5,0,.1,2.75,8,dark,books,.3,-1); shelf(-D+.4,-.5,0,.1,2.75,8,dark,books,.3,1); [box(dark,x-.7,x+.7,0,.8,-2.2,-1.4) or [box(mat(pick([0xa6452c,0x2b4a5c,0xd8d2c2,0x20382c,0xc58a2c]),.5),x-.65+i*.21,x-.48+i*.21,.8,.8+U(.03,.16),-2.1+j*.27,-1.88+j*.27,U(-.1,.1)) for i in range(6) for j in range(3)] for x in(-1.6,1.4)]; person(.1,-3.1,.4,0x6a5a48,0x2a2a35); [pendant(x,-1.8,2.05,34,0x20382c) for x in(-1.8,1.6)]; [pendant(x,-4.,2.2,30,0x20382c) for x in(-1.6,1.6)]
    elif n==4:                                           # clothes
        for x in(-2.6,2.0): 
            box(steel,x-1,x+1,1.55,1.57,-D+.7,-D+.72)
            for q in np.arange(x-.95,x+.95,.07): c=mat(pick([0x2b3a4c,0x8a7a64,0x20302a,0xc8bca4,0x6a2f2a,0x3a3a3a,0xa89478]),.95); box(c,q,q+.045,U(.65,.85),1.5,-D+.48,-D+.94)
        for x,c1,c2 in((-2.4,0x26344a,0x3a3a40),(-.7,0x7a5a3a,0x2a2520),(1.5,0x8a8a80,0x22262c)): lathe(steel,x,0,-.8,[(.2,0),(.2,.02),(.015,.04),(.015,.9)],14); lathe(mat(c1,.9),x,.72,-.8,[(.20,0),(.17,.3),(.22,.55),(.21,.68),(.07,.78)],20); lathe(mat(0xd8cbb4,.6),x,1.48,-.8,[(.05,0),(.05,.12)],12); [lathe(mat(c1,.9),x+s*.25,.8,-.8,[(.045,0),(.06,.35),(.065,.6)],10) for s in(-1,1)]
        box(wood,-1.2,1.2,0,.78,-3.,-2.2); [box(mat(pick([0x26344a,0xc8bca4,0x6a2f2a,0xe0dcd0]),.95),x,x+.34,.78,.78+U(.06,.2),-2.85,-2.4) for x in np.arange(-1.1,.9,.4)]; frame(-.3,1.7,1.,1.4,0x9aa6a0); [pendant(x,-1.2,2.35,36,0x9a9a98,.12) for x in(-2.4,-.6,1.4,2.9)]; [pendant(x,-3.4,2.35,34,0x9a9a98,.12) for x in(-2,0,2)]
    elif n==5:                                           # hardware, groceries
        shelf(-3.4,3.4,-D,.1,2.6,6,mat(0x8a8d88,.5),boxes); shelf(-D+.4,-.6,0,.1,2.3,5,wood,jars,.35,-1); shelf(-D+.4,-.6,0,.1,2.3,5,wood,boxes,.35,1)
        for x in(-2.2,-.9,.4,1.7): 
            box(wood,x-.55,x+.55,.0,.55,-1.3,-.5); [lathe(mat(c,.45),x-.48+i*.1,.55+(j%2)*.04,-1.22+j*.1,[(.02,0),(.045,.03),(.045,.06),(.015,.085)],8) for c in [pick([0xb83224,0xd8902c,0x7a9a34,0xd8c04a,0x6a3a5a])] for i in range(10) for j in range(8)]
        person(1.1,-3.4,0,0x3a5a6a,0x2a2a2a); [box(mat((1.,.86,.66),.5,em=7),x-.6,x+.6,H-.08,H-.05,z-.06,z+.06) or light(x,H-.2,z,46,.3,(1.,.84,.62)) for x in(-1.8,1.8) for z in(-1.4,-3.7)]
    elif n==6:                                           # wine
        shelf(-3.4,3.4,-D,.1,2.7,7,dark,bottles); shelf(-D+.4,-.6,0,.1,2.5,6,dark,bottles,.3,1); [lathe(wood,x,0,-1.5,[(.24,0),(.31,.25),(.33,.45),(.31,.68),(.25,.92)],22) or lathe(mat(0x2a2a2a,.4,metal=.7),x,.2,-1.5,[(.315,0),(.325,.06)],22) or [lathe(mat(0x1c2a16,.12),x+a,.92,-1.5+b,[(.037,0),(.037,.18),(.014,.23),(.014,.3)],10) for a,b in((0,0),(.12,.05),(-.1,.08))] for x in(-2.3,.0,2.1)]; person(-1.1,-3.2,.3,0x3a2a2a,0x222222); [pendant(x,-1.5,1.95,24,0x8a5a2c,.12) for x in(-2.3,0,2.1)]; [pendant(x,-4.,2.1,26,0x8a5a2c,.12) for x in(-2,0,2)]; [frame(-3.2+i*.001,1.6,.01,.01,0) for i in range(1)]
    elif n==7:                                           # barber, studio
        [box(mat(0x2a2018,.4),x-.5,x+.5,.9,2.3,-D,-D+.05) or box(mat(0xe8eef0,.03,metal=1.),x-.44,x+.44,.96,2.24,-D,-D+.06) or box(wood,x-.6,x+.6,.8,.86,-D,-D+.4) or lathe(steel,x,0,-D+1.3,[(.28,0),(.28,.04),(.05,.06),(.05,.45)],20) or box(mat(0x5a2620,.35),x-.28,x+.28,.45,.6,-D+1.05,-D+1.6) or box(mat(0x5a2620,.35),x-.26,x+.26,.6,1.25,-D+1.55,-D+1.68) or light(x,2.45,-D+.4,34) or lathe(mat((1.,.72,.42),.5,em=9),x,2.4,-D+.2,[(.03,0),(.07,.05),(.03,.12)],12) for x in(-2.3,0,2.3)]; person(-.55,-D+1.25,0,0xd8d4c8,0x22262c); [chair(x,-.8,3.14) for x in(-2.6,-2.0,-1.4)]; plant(2.9,0,-.8,2.); [frame(1.2+i*.7,1.6,.5,.7,0x8a6a5a) for i in range(0)]; [pendant(x,-1.8,2.2,36,0x222222,.17) for x in(-1.8,1.4)]
    else:                                                # flats
        q=n-8; sofa=mat(pick([0x5a6a5c,0x7a4a3a,0x4a5668,0x8a7a62]),.95,'fabric'); box(sofa,-1.3,.7,.0,.42,-D+.1,-D+1.); box(sofa,-1.3,.7,.42,.85,-D+.1,-D+.35); [box(sofa,x,x+.2,.0,.6,-D+.1,-D+1.) for x in(-1.4,.65)]; [frame(x,1.62,U(.4,.8),U(.4,.7),pick([0x8aa0a0,0xc89a6a,0x6a7a5a,0xb06a5a])) for x in((-.9,.1) if q%2 else (-.4,))]; shelf(-D+1.1,-.9,0,.05,2.1,5,wood if q%3 else mat(0xe0dcd0,.5),books,.28,1 if q%2 else -1)
        lathe(mat(0xe8d8b8,.9,em=1.6),1.35,1.25,-D+.5,[(.20,0),(.13,.26)],20); lathe(mat(0x2a2a2a,.4),1.35,0,-D+.5,[(.13,0),(.13,.02),(.012,.03),(.012,1.3)],12); light(1.35,1.62,-D+.5,16,.05); light(1.35,1.18,-D+.5,10,.05)
        if q%2==0: pendant(0,-1.7,1.75,46,pick([0xd8d2c4,0x3a4448,0xa8603a]),.22); lathe(wood,0,.72,-1.7,[(.55,0),(.55,.04)],28); lathe(dark,0,0,-1.7,[(.06,0),(.06,.72)],10); [chair(x,z,r) for x,z,r in((-.8,-1.7,1.57),(.8,-1.7,-1.57))]
        else: light(0,2.3,-2.,40,.2)
        plant(-1.55,0,-.7,1.6); box(mat(pick([0x8a4a3a,0x6a7a80,0xa89a7a]),.95,'fabric'),-1.2,1.2,0,.015,-2.6,-1.); 
        if q in(1,4): person(U(-.6,.6),-2.2,.3,pick([0x6a4a5a,0x4a6a72]),0x2a2a30)
    for i,(m,(V,F)) in enumerate(batch.items()): me=bpy.data.meshes.new('b'); me.from_pydata(V,[],F); me.validate(); me.materials.append(m); o=bpy.data.objects.new('b',me); sc.collection.objects.link(o)
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.10,.12,.16,1)
    c=bpy.data.cameras.new('c'); c.type='PANO'; c.panorama_type='EQUIRECTANGULAR'; o=bpy.data.objects.new('c',c); o.location=(0,D*.42,H*.5); o.rotation_euler=(math.pi/2,0,0); sc.collection.objects.link(o); sc.camera=o
    sc.render.engine='CYCLES'; y=sc.cycles; y.samples=SPP; y.use_denoising=True; y.max_bounces=5; sc.render.resolution_x=1024; sc.render.resolution_y=512; sc.view_settings.view_transform='Raw'; sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='16'; sc.render.filepath=f'{OUT}/room_{n}.exr'; bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(f'{OUT}/room_{n}.exr'); im.colorspace_settings.name='Non-Color'; a=np.array(im.pixels[:],np.float32).reshape(512,1024,4)[::-1,:,:3]; np.save(f'{OUT}/room_{n}.npy',a); print('room',n,'mean',a.mean((0,1)).round(3),'p99',np.percentile(a,99).round(2),flush=True)
for n in WH: go(n)
