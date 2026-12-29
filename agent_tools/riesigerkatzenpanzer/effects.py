"""Particle effects of the Riesigerkatzenpanzer: one table, used for the game's .asset files and for the preview."""
CURVES={'fade':(0,1,.55,.8,1,0),'puff':(0,0,.08,1,.45,.7,1,0),'grow':(0,.35,.25,.65,1,1),'burst':(0,.3,.2,.8,1,1),'ring':(0,.05,.3,.5,1,1),'slowfade':(0,1,.3,1,1,0),'haze':(0,0,.15,1,.6,.65,1,0)}
FORCES={'fall':('planar',(0,-1,0),14),'rise':('planar',(0,1,0),.8),'drag':('friction',None,1.6),'heavydrag':('friction',None,2.6)}
def s(name,tex,add,rgb,alpha,fade,n,dur,rate,vel,pitch,yaw,life,size,grow='grow',pos=(0,0,0),force=(),grid=1,start=0,flat=None,box=None,ball=None,world=False,level=False):
    return dict(name=name,tex=tex,add=add,rgb=rgb,alpha=alpha,fade=fade,n=n,dur=dur,rate=rate,vel=vel,pitch=pitch,yaw=yaw,life=life,size=size,grow=grow,pos=pos,force=force,grid=grid,start=start,flat=flat,box=box,ball=ball,world=world,level=level)
FX={
# the Sturmer: a white-hot ball with orange tongues, half as long as the vehicle, then a slow bank of smoke
'sturmer_blast':[
 s('ball','fire04',1,(255,214,130),255,'fade',30,.18,170,(17,13),(0,17),(0,17),(.6,.2),(6.5,1.5),'burst'),
 s('fire','fire03',1,(255,170,90),255,'fade',46,.22,210,(23,14),(0,21),(0,21),(.75,.25),(6,1.5),'burst',force=('drag',)),
 s('tongues','fire_08',1,(255,190,120),255,'fade',40,.16,250,(36,16),(0,27),(0,27),(.6,.2),(4.5,1.5),'burst',force=('drag',),grid=2),
 s('embers','glow',1,(255,150,60),255,'fade',90,.2,450,(34,20),(4,32),(0,32),(1.2,.5),(.42,.15),'grow',force=('fall',))],
'sturmer_flash':[   # on its own point ahead of the muzzle
 s('core','glow',1,(255,236,190),255,'fade',6,.12,50,(2,1),(0,6),(0,6),(.5,.1),(15,2),'burst'),
 s('flash','muzzle_flash',1,(255,205,120),255,'fade',5,.06,80,(16,0),(0,0),(0,0),(.32,0),(20,2),'burst',flat='forward'),
 s('glare','glow',1,(255,130,50),110,'fade',3,.1,30,(0,0),(0,0),(0,0),(.9,.1),(34,2),'burst')],
'sturmer_smoke':[
 s('bank','cloud_7',0,(150,136,120),175,'puff',64,.4,160,(21,15),(2,18),(0,20),(5.5,1.6),(10,2.5),force=('heavydrag','rise'),start=.12),
 s('dark','cloud_2',0,(84,74,66),110,'puff',24,.35,70,(12,9),(5,16),(0,18),(3.4,1),(7,2),force=('heavydrag','rise'),start=.15),
 s('muzzle','cloud_2',0,(140,134,128),70,'puff',30,4.5,6,(1.6,.6),(35,20),(0,30),(2.6,.6),(2.4,.6),force=('rise',),start=.6)],
'sturmer_shock':[   # the ground jumps under the tank: a dust ring and rubble thrown outwards from its middle
 s('ring','cloud_7',0,(210,184,144),205,'puff',170,.14,1200,(38,4),(4,4),(0,180),(3.3,.7),(7.5,2),force=('drag','rise')),
 s('wall','cloud_7',0,(168,138,100),195,'puff',80,.2,400,(33,7),(15,8),(0,180),(3,.7),(5.5,1.6),force=('drag',)),
 s('wave','blast',1,(255,226,180),80,'fade',1,.05,20,(0,0),(0,0),(0,0),(.6,0),(80,0),'burst',(0,.3,0),flat='ground'),
 s('spray','sand',0,(120,98,72),255,'fade',70,.15,480,(16,8),(58,24),(0,180),(1.7,.4),(4.2,1.4),force=('fall',),box=(6,0,13.5)),
 s('dirt','shards',0,(150,128,100),255,'fade',130,.15,870,(16,8),(64,22),(0,180),(2.1,.5),(.8,.42),force=('fall',),grid=2,box=(6,0,13.5))],
'sturmer_end_dirt':[
 s('burst','cloud_7',0,(176,146,108),190,'puff',34,.18,190,(13,6),(46,24),(0,180),(3,.7),(4.8,1.4),force=('heavydrag',),box=(4.6,0,.6)),
 s('clods','shards',0,(135,112,86),255,'fade',28,.12,240,(13,6),(62,22),(0,180),(1.9,.4),(.6,.3),force=('fall',),grid=2,box=(4.6,0,.6))],
'sturmer_hull_dust':[s('skirt','cloud_7',0,(196,168,128),165,'puff',110,.15,740,(13,5),(7,6),(0,180),(3.4,.8),(5.4,1.4),force=('heavydrag','rise'),box=(4.5,0,11))],
'sturmer_flank_dirt':[
 s('burst','cloud_7',0,(176,146,108),185,'puff',30,.18,170,(13,6),(48,24),(0,180),(3,.7),(4.6,1.4),force=('heavydrag',),box=(.6,0,4.5),start=.12),
 s('clods','shards',0,(135,112,86),255,'fade',26,.12,220,(13,6),(64,20),(0,180),(1.9,.4),(.55,.28),force=('fall',),grid=2,box=(.6,0,4.5),start=.12)],
# the shockwave off the barrel: rings that stand across the shot and race outwards, with a collar of torn vapour
'sturmer_shockwave':[
 s('front','bubble_512',1,(255,240,220),78,'slowfade',1,.05,20,(10,0),(90,0),(0,0),(.8,0),(58,0),'ring',flat='ground'),
 s('second','bubble_512',1,(255,220,180),64,'slowfade',1,.05,20,(17,0),(90,0),(0,0),(.8,0),(34,0),'ring',flat='ground',start=.1),
 s('streaks','blast',1,(255,226,186),150,'slowfade',1,.05,20,(9,0),(90,0),(0,0),(.6,0),(66,0),'ring',flat='ground'),
 s('vapour','cloud_7',0,(236,232,226),120,'fade',120,.06,2000,(48,3),(8,4),(0,180),(1.05,.2),(4.2,1),force=('drag',))],
# missiles
'launch':[
 s('flash','glow',1,(255,196,120),255,'fade',2,.05,40,(1,0),(0,0),(0,0),(.22,.03),(3.2,.3),'burst'),
 s('smoke','cloud_2',0,(214,210,204),165,'puff',20,.35,57,(2.6,1.8),(0,40),(0,40),(1.9,.5),(2.1,.7),force=('drag','rise'))],
'missile':[
 s('motor','glow',1,(255,176,84),255,'fade',75,1.25,30,(0,0),(0,0),(0,0),(.12,.02),(1.9,.3)),
 s('flame','fire04',1,(255,206,130),255,'fade',75,1.25,34,(-3,1),(0,8),(0,8),(.16,.04),(1.0,.25)),
 s('trail','cloud',0,(232,228,222),185,'puff',150,1.25,115,(.35,.25),(0,90),(0,180),(1.5,.3),(1.15,.3),world=True)],
'airburst':[
 s('flash','glow',1,(255,216,150),255,'fade',2,.05,40,(0,0),(0,0),(0,0),(.26,.04),(9,1),'burst'),
 s('fire','fire04',1,(255,186,100),255,'fade',16,.08,200,(9,4),(0,90),(0,180),(.42,.1),(3,.8),'burst'),
 s('sparks','glow',1,(255,190,96),255,'fade',46,.06,770,(17,6),(-8,60),(0,180),(.9,.25),(.36,.1),'burst',force=('drag','fall')),
 s('smoke','cloud_2',0,(92,86,82),200,'puff',16,.1,160,(5,2.5),(0,90),(0,180),(2.1,.5),(3.4,1),force=('heavydrag',),start=.05)],
# the small turrets along the decks: light, brief fire
'side_gun':[
 s('flash','muzzle_flash',1,(255,214,140),255,'fade',2,.05,40,(10,0),(0,0),(0,0),(.12,0),(1.7,.2),'burst',flat='forward'),
 s('glow','glow',1,(255,196,110),210,'fade',1,.05,20,(0,0),(0,0),(0,0),(.14,0),(1.6,.2),'burst'),
 s('smoke','cloud_2',0,(170,164,156),80,'puff',4,.08,50,(2.4,1),(4,10),(0,10),(1.1,.3),(1,.3),force=('heavydrag','rise'))],
'gun':[
 s('glow','glow',1,(255,196,110),235,'fade',2,.05,40,(1,0),(0,0),(0,0),(.2,.03),(4.2,.4),'burst'),
 s('flash','muzzle_flash',1,(255,205,125),255,'fade',2,.05,40,(18,0),(0,0),(0,0),(.17,0),(4.6,.4),'burst',flat='forward'),
 s('fire','fire04',1,(255,170,80),255,'fade',7,.06,110,(9,5),(0,10),(0,10),(.24,.06),(1.7,.4),'burst'),
 s('smoke','cloud_2',0,(150,142,134),120,'puff',8,.1,80,(5,3),(4,9),(0,9),(1.7,.5),(2.1,.5),force=('heavydrag','rise'))],
'ciws':[
 s('flash','fire04',1,(255,190,100),255,'fade',12,1.9,26,(1,.5),(0,8),(0,8),(.08,.02),(1.0,.3),'burst'),
 s('rounds','glow',1,(255,190,90),255,'fade',30,1.9,28,(46,3),(1,1.6),(0,1.8),(.28,.05),(.34,.05)),
 s('smoke','cloud_2',0,(165,160,152),55,'puff',16,1.9,8,(2.5,1),(12,12),(0,12),(1.2,.3),(1.1,.3),force=('rise',))],
'aircraft':[
 s('flash','fire04',1,(255,200,110),255,'fade',10,1.0,24,(1,.5),(0,8),(0,8),(.08,.02),(.8,.2),'burst'),
 s('rounds','glow',1,(255,205,110),255,'fade',24,1.0,24,(36,3),(-14,2),(0,2),(.55,.05),(.3,.05))],
'rocket':[
 s('motor','glow',1,(255,170,70),255,'fade',4,.3,14,(30,1),(-14,1.5),(0,3),(.62,.05),(1.0,.1)),
 s('trail','cloud',0,(215,210,204),130,'puff',34,.45,76,(14,11),(-14,1.5),(0,3),(1.3,.3),(.8,.2))],
'impact':[
 s('glow','glow',1,(255,180,90),220,'fade',2,.05,40,(0,0),(0,0),(0,0),(.3,.05),(6,.5),'burst',(0,.8,0)),
 s('fire','fire03',1,(255,190,110),255,'fade',9,.1,100,(4,3),(60,30),(0,180),(.45,.12),(2.6,.6),'burst',(0,.5,0)),
 s('dirt','cloud_7',0,(140,118,90),170,'puff',16,.12,140,(7,4),(68,20),(0,180),(2.4,.6),(3,.8),force=('heavydrag',)),
 s('clods','shards',0,(130,110,88),255,'fade',14,.08,180,(10,4),(68,18),(0,180),(1.5,.3),(.38,.15),force=('fall',),grid=2)],
# driving: a little dust at the tracks and nowhere else
'track_dust':[
 s('dust','cloud_7',0,(214,188,148),180,'puff',46,-1,14,(3.8,1.6),(10,9),(180,24),(2.6,.6),(3.4,.9),pos=(0,.5,0),force=('rise',)),
 s('clods','shards',0,(120,100,78),255,'fade',10,-1,7,(6,2.5),(40,16),(180,20),(.8,.15),(.26,.12),force=('fall',),grid=2)],
'side_dust':[s('dust','cloud_7',0,(214,190,152),90,'puff',14,-1,5,(1.4,.7),(8,8),(180,70),(1.7,.4),(1.9,.5),pos=(0,.4,0),force=('rise',),box=(.3,0,3))]}
def pair(v): return '{ %.3f %.3f }'%tuple(v)
def asset(name,size=1.):
    """The game's file. size shrinks the effect with the vehicle."""
    o=['particle={','\tname="lok_riesiger_%s_file"'%name];cur,fo=set(),set()
    for p in FX[name]:
        p=dict(p);z=lambda v:tuple(x*size for x in v)
        # The game turns offsets a quarter round from the direction of flight: a z offset lands to the side, not ahead. Only height is safe,
        # so anything ahead of a muzzle needs its own locator, and a box swaps its width and length.
        assert not p['pos'][0] and not p['pos'][2],(name,p['name'],'offset')
        p.update(pos=z(p['pos']),vel=z(p['vel']),size=z(p['size']))
        if p['box']: p['box']=z(p['box'][::-1])
        if p['ball']: p['ball']=(z(p['ball'][0]),p['ball'][1])
        cur|={p['fade'],p['grow']};fo|=set(p['force'])
        o+=['\tsubsystem={','\t\tname="%s"'%p['name'],'\t\tmax_amount=%d'%p['n'],'\t\tslave_particles=0','\t\tsort="depth"','\t\temitter_type="%s"'%('sphere' if p['ball'] else 'box' if p['box'] else 'point')]
        if p['box']: o+=['\t\tbox_emitter_%s={ 0.000 %.3f }'%(a,b) for a,b in zip('xyz',p['box'])]
        if p['ball']: (r0,r1),(p0,p1)=p['ball'];o+=['\t\tsphere_emitter_radius={ %.3f %.3f }'%(r0,r1),'\t\tsphere_emitter_yaw={ 0.000 180.000 }','\t\tsphere_emitter_pitch={ %.3f %.3f }'%(p0,p1)]
        o+=['\t\tinvert=no','\t\ttrail=no','\t\tlocal_space=%s'%('no' if p['world'] else 'yes'),'\t\tbillboard=%s'%('no' if p['flat'] else 'yes'),'\t\thide=no','\t\ttexture={','\t\t\tfile="gfx/particles/%s.dds"'%p['tex'],'\t\t\tx=%d'%p['grid'],'\t\t\ty=%d'%p['grid'],'\t\t\tshader="%s"'%('ParticleAdditive' if p['add'] else 'ParticleAlphaBlend'),'\t\t}']
        o+=['\t\tcolor={',*['\t\t\t%s=%.3f'%(a,b) for a,b in zip('xyz',p['rgb'])],'\t\t\talpha=%.3f,%s'%(p['alpha'],p['fade']),'\t\t}','\t\tposition={',*['\t\t\t%s=%.3f'%(a,b) for a,b in zip('xyz',p['pos'])],'\t\t}']
        o+=['\t\tstart=%.3f'%p['start'],'\t\tduration=%.3f'%p['dur'],'\t\temitter_yaw={ 0.000 0.000 }','\t\temitter_pitch={ 0.000 0.000 }','\t\tvelocity_pitch='+pair(p['pitch']),'\t\tvelocity_yaw='+pair(p['yaw']),'\t\tvelocity='+pair(p['vel']),'\t\tlife='+pair(p['life']),'\t\temission=%.3f'%p['rate'],'\t\tsize={ %.3f,%s %.3f }'%(p['size'][0],p['grow'],p['size'][1])]
        if p['flat']=='forward': o+=['\t\tparticle_yaw=-90.000','\t\tparticle_pitch={ 90.000 180.000 }','\t\trotation=0.000']
        elif p['flat']=='ground': o+=['\t\tparticle_pitch=90.000','\t\trotation={ 0.000 180.000 }']
        else: o+=['\t\trotation={ 0.000 %s }'%('0.000' if p['level'] else '180.000')]
        if p['force']: o+=['\t\tforce='+','.join(p['force'])]
        o+=['\t}']
    for c in sorted(cur): o+=['\tanimation={','\t\tname="%s"'%c,'\t\tstart=0.000','\t\tduration=1.000','\t\trepeat=no','\t\tminValue=0.000','\t\tmaxValue=1.000','\t\tcurve={','\t\t\t'+' '.join('%.3f'%v for v in CURVES[c]),'\t\t}','\t\top="MUL"','\t\ttime="life"','\t}']
    for f in sorted(fo):
        k,d,a=FORCES[f];a*=size if d else 1;o+=['\tforce={','\t\ttype="%s"'%k,'\t\tname="%s"'%f]+(['\t\tposition={','\t\t\t0.000 0.000 0.000','\t\t}','\t\tdirection={','\t\t\t%.3f %.3f %.3f'%d,'\t\t}','\t\tlocal_force=yes','\t\tyaw=0.000','\t\tdivision=16'] if d else [])+['\t\tamount=%.3f'%a,'\t}']
    return '\n'.join(o+['}',''])
def timeline(rig):
    """Every effect of the attack: (time, node, effect, sound)."""
    ev=[];T=rig['shot'];big={'big','flak','bow','cas'}
    for k,(t,n) in enumerate(rig['shots']): ev.append((t,n,'gun','heavy_armour_fire' if k%4==0 else None))
    for t,n in rig['case']: ev.append((t,n,'gun','heavy_armour_fire' if n.endswith('L') else None))
    for v in rig['vol']:
        for k,q in enumerate(('FL','FR')): ev+=[(round(v+.15*k,2),f'ciws{q}1','ciws','mechanized_units_mg_fire' if k==0 else None),(round(v+.3+.15*k,2),f'ciws{q}2','ciws',None)]
    ev+=[(T,'sturmer','sturmer_blast','super_railway_gun'),(T,'sturmer_front','sturmer_flash',None),(T,'sturmer','sturmer_smoke','nuke'),(T+.05,'shock','sturmer_shock','explosion_big'),(T+.05,'skirtdust','sturmer_hull_dust',None)]
    ev+=[(T,'muzzle_ring','sturmer_shockwave',None),(T+.1,'end1','sturmer_end_dirt',None),(T+.1,'end2','sturmer_end_dirt',None)]+[(T,f'flank{k}','sturmer_flank_dirt',None) for k in(1,2,3,4)]
    for t,fly,k,tube,end in rig['missiles']:
        ev+=[(t,tube,'launch','missile_fire' if k%2==0 else None),(round(t+.05,2),f'missile{k+1}','missile',None),(round(t+fly,2),end,'airburst' if end[0]=='a' else 'impact','explosion_big' if k%2 else None)]
    ev+=[(t,n,'side_gun','light_armour_fire' if i%3==0 else None) for i,(t,n) in enumerate(rig['side'])]
    for q,ts in (('FL',(6.0,8.0,9.4,11.0,12.4)),('FR',(6.4,8.4,9.9,11.5,12.8)),('RL',(6.2,8.7,10.4,12.1)),('RR',(6.6,9.1,10.8,12.5))):
        for k,t in enumerate(ts): ev.append((t,'heli'+q,'rocket' if k%2 else 'aircraft',None))
    ev+=rig['strafe']
    aimed=dict(heliFR=1,heliFL=2,heliRR=3,heliRL=4,jet1=5,jet2=8,jet3=7,jet4=6)   # rockets burst where they were sent
    ev+=[(round(t+.65,2),f'target{aimed[n]}','impact','explosion_big' if n[0]=='j' else None) for t,n,e,_ in list(ev) if e=='rocket']
    hits=[(6.6,1),(8.9,2),(9.6,5),(12.3,2),(14.9,5)]
    ev+=[(t,f'target{k}','impact','explosion_big' if i%4==0 else None) for i,(t,k) in enumerate(hits)]
    return sorted(ev,key=lambda e:e[0])
MOVE=[(f'tracks{k}','track_dust') for k in range(1,7)]+[(f'side{k}','side_dust') for k in range(1,7)]
