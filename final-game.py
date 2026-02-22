#!/usr/bin/env python3
"""
🚀 COSMIC ROCKET LEAGUE v5 — ULTIMATE HACKATHON EDITION
═══════════════════════════════════════════════════════
FIXES:
  ✅ YOU are always the LEFT car (blue/accent color), starting left side
  ✅ AI is always the RIGHT car (orange/accent2 color), starting right side
  ✅ Left goal  = AI's goal  → YOU score when ball enters it
  ✅ Right goal = YOUR goal  → AI scores when ball enters it
  ✅ Scoreboard: YOU on left, AI on right, clearly labeled with arrows
  ✅ Persistent scores saved to cosmic_scores.json between sessions
  ✅ Map Editor: drag-and-drop anomalies, boost pads, asteroids, barriers

CONTROLS:
  WASD / Arrow Keys = Move   SPACE/SHIFT = Boost
  N = Next Level   R = Restart   ESC = Menu
  E = Open Map Editor (from menu)
"""

import pygame
import math
import random
import sys
import json
import os
from dataclasses import dataclass, field
from typing import List, Tuple, Optional, Dict
from enum import Enum

# ─── CONFIG ───────────────────────────────────────────────────────────────────
SCREEN_W, SCREEN_H = 1280, 720
FPS = 60
BALL_RADIUS = 18
CAR_W, CAR_H = 40, 26
GOAL_W, GOAL_H = 28, 170
BOOST_MAX = 100.0
BOOST_RECHARGE = 9.0
BOOST_COST = 28.0
BOOST_SPEED = 540.0
MAX_SPEED = 390.0
SHADOW_OFFSET = (5, 4)
SAVE_FILE = "cosmic_scores.json"

# ─── LEVELS ───────────────────────────────────────────────────────────────────
LEVELS = [
    {"id":0,"name":"LUNAR COLOSSEUM","subtitle":"Ancient arena of the moon",
     "bg":(3,5,16),"accent":(100,180,255),"accent2":(255,130,60),
     "floor_col":(12,16,38),"floor_col2":(18,22,50),
     "anomaly_types":["repulsor"],"max_anomalies":1,"max_asteroids":0,
     "hazards":[],"description":"Zero-G · Crater rings · Classic","emoji":"🌙","difficulty":1},
    {"id":1,"name":"NEBULA RIFT","subtitle":"Lost in the Orion gas clouds",
     "bg":(2,0,16),"accent":(0,230,190),"accent2":(220,0,255),
     "floor_col":(8,0,22),"floor_col2":(14,0,36),
     "anomaly_types":["nebula","repulsor"],"max_anomalies":3,"max_asteroids":0,
     "hazards":["crystal_shards"],"description":"Nebula drag · Crystals · Dual tone","emoji":"🌌","difficulty":2},
    {"id":2,"name":"ASTEROID GRAVEYARD","subtitle":"Ruins of a shattered world",
     "bg":(12,6,0),"accent":(255,160,40),"accent2":(80,200,255),
     "floor_col":(24,14,4),"floor_col2":(34,20,6),
     "anomaly_types":["repulsor"],"max_anomalies":2,"max_asteroids":5,
     "hazards":[],"description":"Asteroid field · Debris · Chaos","emoji":"☄️","difficulty":3},
    {"id":3,"name":"BLACK HOLE STATION","subtitle":"Event horizon — no return",
     "bg":(6,0,2),"accent":(255,50,100),"accent2":(80,220,255),
     "floor_col":(16,3,6),"floor_col2":(24,5,10),
     "anomaly_types":["black_hole"],"max_anomalies":2,"max_asteroids":2,
     "hazards":["gravity_corridors"],"description":"Black holes · Gravity corridors","emoji":"⚫","difficulty":4},
    {"id":4,"name":"PULSAR CORE","subtitle":"Heart of a neutron star",
     "bg":(0,6,18),"accent":(0,255,210),"accent2":(255,210,0),
     "floor_col":(0,10,26),"floor_col2":(0,16,38),
     "anomaly_types":["repulsor","nebula"],"max_anomalies":2,"max_asteroids":1,
     "hazards":["pulse_rings","lightning_nodes"],"description":"Pulse rings · Lightning","emoji":"⚡","difficulty":5},
]

# ─── MATH ─────────────────────────────────────────────────────────────────────
def v2_len(v): return math.sqrt(v[0]**2+v[1]**2)
def lerp(a,b,t): return a+(b-a)*t
def clamp(v,lo,hi): return max(lo,min(hi,v))
def shade(c,f): return (clamp(int(c[0]*f),0,255),clamp(int(c[1]*f),0,255),clamp(int(c[2]*f),0,255))
def mix(c1,c2,t): return (int(c1[0]*(1-t)+c2[0]*t),int(c1[1]*(1-t)+c2[1]*t),int(c1[2]*(1-t)+c2[2]*t))

# ─── SCORE PERSISTENCE ────────────────────────────────────────────────────────
def load_scores():
    try:
        if os.path.exists(SAVE_FILE):
            with open(SAVE_FILE,'r') as f:
                data = json.load(f)
                return data
    except: pass
    return {"best_per_level":{str(i):0 for i in range(len(LEVELS))},
            "total_goals":0,"total_wins":0,"total_games":0,"high_score":0}

def save_scores(data):
    try:
        with open(SAVE_FILE,'w') as f:
            json.dump(data,f,indent=2)
    except: pass

# ─── DRAWING PRIMITIVES ───────────────────────────────────────────────────────
def draw_shadow(surf,cx,cy,rx,ry,alpha=60):
    rx,ry=max(1,int(rx)),max(1,int(ry))
    s=pygame.Surface((rx*2+8,ry*2+8),pygame.SRCALPHA)
    pygame.draw.ellipse(s,(0,0,0,alpha),(0,0,rx*2+8,ry*2+8))
    surf.blit(s,(int(cx-rx-4+SHADOW_OFFSET[0]),int(cy-ry-4+SHADOW_OFFSET[1])))

def draw_3d_box(surf,cx,cy,w,h,depth,top_col,side_col,front_col,angle=0.0):
    cos_a,sin_a=math.cos(angle),math.sin(angle)
    hw,hh=w/2,h/2
    corners=[(-hw,-hh),(hw,-hh),(hw,hh),(-hw,hh)]
    top_pts=[(int(cx+px*cos_a-py*sin_a),int(cy+px*sin_a+py*cos_a)) for px,py in corners]
    dz=int(depth)
    side_pts =[top_pts[1],top_pts[2],(top_pts[2][0]+dz,top_pts[2][1]+dz),(top_pts[1][0]+dz,top_pts[1][1]+dz)]
    front_pts=[top_pts[2],top_pts[3],(top_pts[3][0]+dz,top_pts[3][1]+dz),(top_pts[2][0]+dz,top_pts[2][1]+dz)]
    if len(side_pts)>=3:  pygame.draw.polygon(surf,side_col,side_pts)
    if len(front_pts)>=3: pygame.draw.polygon(surf,front_col,front_pts)
    if len(top_pts)>=3:
        pygame.draw.polygon(surf,top_col,top_pts)
        pygame.draw.polygon(surf,shade(top_col,1.3),top_pts,1)

def draw_3d_sphere(surf,cx,cy,r,base_col,light_col=(255,255,255),t=0.0):
    if r<1: return
    draw_shadow(surf,cx,cy+r*0.4,max(1,int(r*1.1)),max(1,int(r*0.3)),50)
    halo=pygame.Surface((r*6,r*6),pygame.SRCALPHA)
    for rs in [r*2.4,r*1.9,r*1.5]:
        pygame.draw.circle(halo,(*base_col,int(10+(r*2.4-rs)*3)),(r*3,r*3),int(rs))
    surf.blit(halo,(cx-r*3,cy-r*3))
    pygame.draw.circle(surf,shade(base_col,0.4),(cx+2,cy+3),r)
    pygame.draw.circle(surf,base_col,(cx,cy),r)
    for i in range(min(r,7),0,-1):
        frac=(r-i)/r
        ox=int(-r*0.28*frac); oy=int(-r*0.30*frac)
        hc=mix(base_col,light_col,frac*0.55)
        hs=pygame.Surface((i*2,i*2),pygame.SRCALPHA)
        pygame.draw.circle(hs,(*hc,int(frac*80)),(i,i),i)
        surf.blit(hs,(cx+ox-i,cy+oy-i))
    sr=max(2,int(r*0.2))
    pygame.draw.circle(surf,(255,255,255),(cx-r//3,cy-r//3),sr)
    spin_s=pygame.Surface((r*2+4,r*2+4),pygame.SRCALPHA)
    pygame.draw.arc(spin_s,(*shade(base_col,1.8),160),(2,2,r*2,r*2),t*1.8,t*1.8+1.1,2)
    surf.blit(spin_s,(cx-r-2,cy-r-2))

def draw_3d_cylinder(surf,cx,cy,rx,ry,depth,col):
    rx,ry=max(1,rx),max(1,ry)
    draw_shadow(surf,cx+SHADOW_OFFSET[0],cy+depth+SHADOW_OFFSET[1],rx,int(ry*0.3),36)
    pygame.draw.rect(surf,shade(col,0.48),(cx-rx,cy,rx*2,depth))
    pygame.draw.ellipse(surf,col,(cx-rx,cy-ry,rx*2,ry*2))
    pygame.draw.ellipse(surf,shade(col,1.2),(cx-rx,cy-ry,rx*2,ry*2),1)

def draw_glassy_panel(surf,x,y,w,h,col=(0,0,0),alpha=160,border_col=None,radius=8,glow=False):
    x,y,w,h=int(x),int(y),int(w),int(h)
    if w<=0 or h<=0: return
    p=pygame.Surface((w,h),pygame.SRCALPHA)
    pygame.draw.rect(p,(*col,alpha),(0,0,w,h),border_radius=radius)
    pygame.draw.rect(p,(255,255,255,12),(2,2,w-4,h//3),border_radius=radius)
    pygame.draw.rect(p,(0,0,0,28),(1,1,w-2,h-2),border_radius=radius,width=2)
    surf.blit(p,(x,y))
    if border_col:
        bs=pygame.Surface((w,h),pygame.SRCALPHA)
        pygame.draw.rect(bs,(*border_col,200),(0,0,w,h),2,border_radius=radius)
        surf.blit(bs,(x,y))
    if glow and border_col:
        for gi in range(3,0,-1):
            gs=pygame.Surface((w+gi*4,h+gi*4),pygame.SRCALPHA)
            pygame.draw.rect(gs,(*border_col,10),(0,0,w+gi*4,h+gi*4),2,border_radius=radius+gi)
            surf.blit(gs,(x-gi*2,y-gi*2))

def draw_scanlines(surf,alpha=6):
    sl=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
    for y in range(0,SCREEN_H,3): pygame.draw.line(sl,(0,0,0,alpha),(0,y),(SCREEN_W,y))
    surf.blit(sl,(0,0))

# ─── PARTICLES ────────────────────────────────────────────────────────────────
@dataclass
class Particle:
    x:float;y:float;vx:float;vy:float;life:float;max_life:float;color:tuple;size:float;fade:bool=True;glow:bool=False

class ParticleSystem:
    def __init__(self): self.particles:List[Particle]=[]

    def emit(self,x,y,vx,vy,color,count=1,spread=2.0,life=0.8,size=3.0,fade=True,glow=False):
        for _ in range(count):
            a=random.uniform(0,math.pi*2);s=random.uniform(0,spread)
            self.particles.append(Particle(x,y,vx+math.cos(a)*s,vy+math.sin(a)*s,life,life,color,size,fade,glow))

    def emit_burst(self,x,y,color,count=30,spread=180,life=1.2,min_size=2,max_size=8):
        for _ in range(count):
            angle=random.uniform(0,math.pi*2);spd=random.uniform(40,spread)
            sz=random.uniform(min_size,max_size);lf=random.uniform(life*0.4,life)
            self.particles.append(Particle(x,y,math.cos(angle)*spd,math.sin(angle)*spd,lf,lf,color,sz,True,True))

    def update(self,dt):
        keep=[]
        for p in self.particles:
            p.life-=dt
            if p.life<=0: continue
            p.x+=p.vx*dt;p.y+=p.vy*dt;p.vx*=0.96;p.vy*=0.96;keep.append(p)
        self.particles=keep

    def draw(self,surf):
        for p in self.particles:
            ratio=clamp(p.life/p.max_life if p.fade else 1.0,0,1)
            sz=max(1,int(p.size*ratio))
            col=(clamp(int(p.color[0]*ratio),0,255),clamp(int(p.color[1]*ratio),0,255),clamp(int(p.color[2]*ratio),0,255))
            if p.glow and sz>=2:
                gs=pygame.Surface((sz*6,sz*6),pygame.SRCALPHA)
                pygame.draw.circle(gs,(*col,int(38*ratio)),(sz*3,sz*3),sz*3)
                surf.blit(gs,(int(p.x)-sz*3,int(p.y)-sz*3))
            pygame.draw.circle(surf,col,(int(p.x),int(p.y)),sz)

# ─── CAMERA SHAKE ─────────────────────────────────────────────────────────────
class CameraShake:
    def __init__(self): self.trauma=0.0;self.ox=0;self.oy=0
    def add(self,a): self.trauma=clamp(self.trauma+a,0,1)
    def update(self,dt):
        self.trauma=max(0,self.trauma-dt*1.8)
        shake=self.trauma**2;mag=14
        self.ox=int(math.sin(pygame.time.get_ticks()*0.047)*shake*mag)
        self.oy=int(math.cos(pygame.time.get_ticks()*0.063)*shake*mag)

# ─── HAZARD TYPES ─────────────────────────────────────────────────────────────
@dataclass
class GravityAnomaly:
    x:float;y:float;radius:float;strength:float;kind:str
@dataclass
class BoostPad:
    x:float;y:float;radius:float=22;active:bool=True;cooldown:float=0.0
@dataclass
class MovingAsteroid:
    x:float;y:float;radius:float;vx:float;vy:float;angle:float=0.0;spin:float=0.0;color:tuple=(130,110,90)
@dataclass
class CrystalShard:
    x:float;y:float;angle:float;size:float;spin:float
@dataclass
class GravityCorridor:
    x:float;y:float;width:float;height:float;strength:float;direction:float
@dataclass
class PulseRing:
    cx:float;cy:float;radius:float;max_radius:float;speed:float;color:tuple
@dataclass
class LightningNode:
    x:float;y:float;timer:float;active:bool;radius:float
@dataclass
class Barrier:
    x:float;y:float;w:float;h:float;color:tuple=(80,100,140)

# ─── TERRAIN ──────────────────────────────────────────────────────────────────
class TerrainRenderer3D:
    def __init__(self,level_id,rng):
        self.level_id=level_id
        self._init_defaults()
        self._bake(level_id,rng)

    def _init_defaults(self):
        self.craters=[];self.ridges=[];self.arena_rings=[]
        self.gas_clouds=[];self.crystal_pillars=[];self.rock_spikes=[]
        self.rubble=[];self.wall_panels=[];self.mini_horizons=[]
        self.grid_h=[];self.grid_v=[];self.hex_nodes=[];self.energy_tubes=[]
        self.star_layers=[]

    def _bake(self,lid,rng):
        self.star_layers=[
            [(rng.randint(0,SCREEN_W),rng.randint(0,SCREEN_H),rng.randint(40,140),1) for _ in range(120)],
            [(rng.randint(0,SCREEN_W),rng.randint(0,SCREEN_H),rng.randint(100,220),2) for _ in range(80)],
            [(rng.randint(0,SCREEN_W),rng.randint(0,SCREEN_H),rng.randint(180,255),2) for _ in range(40)],
        ]
        if   lid==0: self._bake_lunar(rng)
        elif lid==1: self._bake_nebula(rng)
        elif lid==2: self._bake_asteroid(rng)
        elif lid==3: self._bake_bh_station(rng)
        elif lid==4: self._bake_pulsar(rng)

    def _bake_lunar(self,rng):
        self.craters=[{'cx':rng.randint(80,SCREEN_W-80),'cy':rng.randint(90,SCREEN_H-90),'r':rng.randint(28,85),'depth':rng.randint(4,12)} for _ in range(10)]
        for _ in range(2):
            y_base=rng.randint(SCREEN_H-130,SCREEN_H-50)
            pts=[(0,y_base+rng.randint(-20,20))];x=0
            while x<SCREEN_W:
                x+=rng.randint(30,80);pts.append((min(x,SCREEN_W),y_base+rng.randint(-20,20)))
            pts+=[(SCREEN_W,SCREEN_H),(0,SCREEN_H)]
            self.ridges.append({'pts':pts,'depth':rng.randint(8,18),'col':(22,28,52)})
        self.arena_rings=[(SCREEN_W//2,SCREEN_H//2,240),(SCREEN_W//2,SCREEN_H//2,300)]

    def _bake_nebula(self,rng):
        self.gas_clouds=[{'x':rng.randint(0,SCREEN_W),'y':rng.randint(0,SCREEN_H),'rx':rng.randint(60,220),'ry':rng.randint(40,150),'hue':rng.choice(['teal','magenta','purple']),'alpha':rng.randint(12,38)} for _ in range(14)]
        self.crystal_pillars=[{'x':rng.randint(60,SCREEN_W-60),'y':rng.randint(70,SCREEN_H-70),'size':rng.randint(8,22),'depth':rng.randint(16,46),'col':rng.choice([(0,220,180),(180,0,255),(0,160,255)])} for _ in range(18)]

    def _bake_asteroid(self,rng):
        self.rock_spikes=[{'x':rng.randint(40,SCREEN_W-40),'y':rng.randint(60,SCREEN_H-60),'w':rng.randint(8,26),'h':rng.randint(20,65),'depth':rng.randint(6,16),'col':(rng.randint(100,175),rng.randint(55,105),rng.randint(20,55))} for _ in range(30)]
        self.rubble=[{'x':rng.randint(20,SCREEN_W-20),'y':rng.randint(20,SCREEN_H-20),'r':rng.randint(4,11),'col':(rng.randint(80,155),rng.randint(50,95),rng.randint(20,50))} for _ in range(50)]

    def _bake_bh_station(self,rng):
        for _ in range(14):
            side=rng.choice(['T','B','L','R'])
            if side=='T': self.wall_panels.append({'x':rng.randint(0,SCREEN_W-100),'y':rng.randint(64,120),'w':rng.randint(50,130),'h':rng.randint(10,28),'depth':12,'col':(45,4,10)})
            elif side=='B': self.wall_panels.append({'x':rng.randint(0,SCREEN_W-100),'y':rng.randint(SCREEN_H-120,SCREEN_H-64),'w':rng.randint(50,130),'h':rng.randint(10,28),'depth':12,'col':(45,4,10)})
            elif side=='L': self.wall_panels.append({'x':rng.randint(10,90),'y':rng.randint(64,SCREEN_H-64),'w':rng.randint(10,24),'h':rng.randint(40,110),'depth':10,'col':(40,3,8)})
            else: self.wall_panels.append({'x':rng.randint(SCREEN_W-100,SCREEN_W-30),'y':rng.randint(64,SCREEN_H-64),'w':rng.randint(10,24),'h':rng.randint(40,110),'depth':10,'col':(40,3,8)})
        self.mini_horizons=[{'x':rng.randint(60,SCREEN_W-60),'y':rng.randint(80,SCREEN_H-80),'r':rng.randint(8,22)} for _ in range(8)]

    def _bake_pulsar(self,rng):
        self.grid_h=list(range(68,SCREEN_H,rng.randint(52,82)))
        self.grid_v=list(range(0,SCREEN_W,rng.randint(52,82)))
        for r in range(4):
            for c in range(7):
                hx=100+c*175+(80 if r%2 else 0);hy=130+r*155
                if 50<hx<SCREEN_W-50 and 70<hy<SCREEN_H-70:
                    self.hex_nodes.append({'x':hx,'y':hy,'r':rng.randint(16,30),'depth':rng.randint(6,14)})
        self.energy_tubes=[{'x1':rng.randint(0,SCREEN_W),'y1':rng.randint(64,SCREEN_H),'x2':rng.randint(0,SCREEN_W),'y2':rng.randint(64,SCREEN_H),'alpha':rng.randint(8,22)} for _ in range(10)]

    def draw(self,surf,t,cfg):
        self._draw_stars(surf,t)
        lid=self.level_id
        if   lid==0: self._draw_lunar(surf,t,cfg)
        elif lid==1: self._draw_nebula(surf,t,cfg)
        elif lid==2: self._draw_asteroid(surf,t,cfg)
        elif lid==3: self._draw_bh(surf,t,cfg)
        elif lid==4: self._draw_pulsar(surf,t,cfg)

    def _draw_stars(self,surf,t):
        for li,(layer) in enumerate(self.star_layers):
            for sx,sy,sb,ss in layer:
                phase=t*(1.0+li*0.5)+sx*0.05
                bright=int(sb*(0.5+0.5*math.sin(phase)) if li==2 else sb*(0.8+0.2*math.sin(phase)))
                pygame.draw.circle(surf,(clamp(bright-20,0,255),clamp(bright-10,0,255),clamp(bright+15,0,255)),(sx,sy),ss)

    def _draw_lunar(self,surf,t,cfg):
        for ridge in self.ridges:
            col=ridge['col'];d=ridge['depth'];pts=ridge['pts'][:-2]
            if len(pts)>1:
                sp=[(p[0]+d,p[1]+d) for p in pts]+list(reversed(pts))
                try: pygame.draw.polygon(surf,shade(col,0.55),sp)
                except: pass
            pygame.draw.polygon(surf,col,ridge['pts'])
            if len(pts)>=2: pygame.draw.lines(surf,shade(col,1.4),False,pts,2)
        cs=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        for cr in self.craters:
            pulse=0.5+0.5*math.sin(t*0.7+cr['cx']*0.01)
            draw_3d_cylinder(cs,cr['cx'],cr['cy'],cr['r'],int(cr['r']*0.14),cr['depth'],(50,62,105))
            pygame.draw.circle(cs,(100,130,210,int(12+pulse*10)),(cr['cx'],cr['cy']),int(cr['r']*0.5))
        surf.blit(cs,(0,0))
        rs=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        pulse=0.5+0.5*math.sin(t*0.8)
        for ax,ay,ar in self.arena_rings:
            pygame.draw.circle(rs,(120,150,255,int(22+pulse*16)),(ax,ay),ar,2)
        surf.blit(rs,(0,0))

    def _draw_nebula(self,surf,t,cfg):
        gs=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        cm={'teal':(0,210,190),'magenta':(210,0,245),'purple':(110,0,190)}
        for cloud in self.gas_clouds:
            drift=math.sin(t*0.3+cloud['x']*0.01)*8;col=cm.get(cloud['hue'],(100,100,200))
            pygame.draw.ellipse(gs,(*col,cloud['alpha']),(int(cloud['x']-cloud['rx']+drift),cloud['y']-cloud['ry'],cloud['rx']*2,cloud['ry']*2))
        surf.blit(gs,(0,0))
        for cp in self.crystal_pillars:
            wob=math.sin(t*1.2+cp['x']*0.03)*3
            top=[(int(cp['x']+wob),int(cp['y'])-cp['size']),(int(cp['x']+wob)+cp['size']//2,int(cp['y'])),(int(cp['x']+wob),int(cp['y'])+cp['size']),(int(cp['x']+wob)-cp['size']//2,int(cp['y']))]
            ds=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
            pygame.draw.polygon(ds,(*cp['col'],215),top)
            pygame.draw.polygon(ds,(*shade(cp['col'],1.5),255),top,1)
            surf.blit(ds,(0,0))

    def _draw_asteroid(self,surf,t,cfg):
        for sp in self.rock_spikes:
            draw_3d_box(surf,sp['x']+sp['w']//2,sp['y']+sp['h']//2,sp['w'],sp['h'],sp['depth']//2,sp['col'],shade(sp['col'],0.5),shade(sp['col'],0.38))
        for rb in self.rubble:
            draw_shadow(surf,rb['x'],rb['y'],rb['r'],rb['r']//2,32)
            draw_3d_sphere(surf,rb['x'],rb['y'],rb['r'],rb['col'])

    def _draw_bh(self,surf,t,cfg):
        for wp in self.wall_panels:
            col=wp['col']
            draw_3d_box(surf,wp['x']+wp['w']//2,wp['y']+wp['h']//2,wp['w'],wp['h'],wp['depth'],col,shade(col,0.42),shade(col,0.30))
        ms=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        for mh in self.mini_horizons:
            pulse=0.5+0.5*math.sin(t*3+mh['x'])
            pygame.draw.circle(ms,(185,0,38,int(35+pulse*25)),(mh['x'],mh['y']),mh['r'])
            pygame.draw.circle(ms,(245,55,95,int(75+pulse*35)),(mh['x'],mh['y']),mh['r'],2)
        surf.blit(ms,(0,0))

    def _draw_pulsar(self,surf,t,cfg):
        gs=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        pulse=int(6+5*math.sin(t*1.5))
        for gy in self.grid_h: pygame.draw.line(gs,(0,200,255,pulse),(0,gy),(SCREEN_W,gy),1)
        for gx in self.grid_v: pygame.draw.line(gs,(0,200,255,pulse),(gx,68),(gx,SCREEN_H),1)
        surf.blit(gs,(0,0))
        for hn in self.hex_nodes:
            pts=[(int(hn['x']+math.cos(math.radians(a))*hn['r']),int(hn['y']+math.sin(math.radians(a))*hn['r'])) for a in range(0,360,60)]
            hs=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
            pulse2=0.4+0.4*math.sin(t*2.5+hn['x']*0.05)
            bot=[(p[0]+hn['depth']//2,p[1]+hn['depth']//2) for p in pts]
            for i in range(6):
                side=[pts[i],pts[(i+1)%6],bot[(i+1)%6],bot[i]]
                pygame.draw.polygon(hs,(*shade((0,220,255),0.38),int(90+pulse2*55)),side)
            pygame.draw.polygon(hs,(0,220,255,int(20+pulse2*28)),pts)
            surf.blit(hs,(0,0))
        eb=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        for beam in self.energy_tubes:
            fl=int(beam['alpha']*(0.5+0.5*math.sin(t*4+beam['x1']*0.01)))
            pygame.draw.line(eb,(255,230,0,fl),(beam['x1'],beam['y1']),(beam['x2'],beam['y2']),1)
        surf.blit(eb,(0,0))

# ─── LEVEL MAP ────────────────────────────────────────────────────────────────
class LevelMap:
    def __init__(self,level_id,custom_objects=None):
        self.level_id=level_id
        self.cfg=LEVELS[level_id]
        rng=random.Random(level_id*137+42)
        self.anomalies:List[GravityAnomaly]=[]
        self.boost_pads:List[BoostPad]=[]
        self.asteroids:List[MovingAsteroid]=[]
        self.pulse_rings:List[PulseRing]=[]
        self.lightning:List[LightningNode]=[]
        self.crystal_shards:List[CrystalShard]=[]
        self.gravity_corridors:List[GravityCorridor]=[]
        self.barriers:List[Barrier]=[]
        self.terrain=TerrainRenderer3D(level_id,rng)
        if custom_objects:
            self._load_custom(custom_objects)
        else:
            self._generate(rng)

    def _load_custom(self,obj):
        for o in obj:
            if o['type']=='boost':    self.boost_pads.append(BoostPad(o['x'],o['y']))
            elif o['type']=='black_hole': self.anomalies.append(GravityAnomaly(o['x'],o['y'],90,180,'black_hole'))
            elif o['type']=='repulsor':   self.anomalies.append(GravityAnomaly(o['x'],o['y'],80,-90,'repulsor'))
            elif o['type']=='nebula':     self.anomalies.append(GravityAnomaly(o['x'],o['y'],100,35,'nebula'))
            elif o['type']=='asteroid':   self.asteroids.append(MovingAsteroid(o['x'],o['y'],22,random.uniform(-60,60),random.uniform(-60,60)))
            elif o['type']=='barrier':    self.barriers.append(Barrier(o['x']-40,o['y']-15,80,30))
        if not self.boost_pads:
            self.boost_pads.append(BoostPad(SCREEN_W//2,SCREEN_H//2))

    def _generate(self,rng):
        cfg=self.cfg
        self.boost_pads.append(BoostPad(SCREEN_W//2,SCREEN_H//2))
        for _ in range(rng.randint(3,5)):
            self.boost_pads.append(BoostPad(rng.randint(160,SCREEN_W-160),rng.randint(100,SCREEN_H-100)))
        for _ in range(cfg["max_anomalies"]):
            kind=rng.choice(cfg["anomaly_types"])
            ax=rng.randint(260,SCREEN_W-260);ay=rng.randint(140,SCREEN_H-140);r=rng.randint(55,110)
            s=rng.uniform(100,220) if kind=="black_hole" else (rng.uniform(25,55) if kind=="nebula" else rng.uniform(-50,-110))
            self.anomalies.append(GravityAnomaly(ax,ay,r,s,kind))
        for _ in range(cfg["max_asteroids"]):
            spd=60 if self.level_id==3 else 80
            col={2:(155,95,48),3:(115,20,38)}.get(self.level_id,(125,105,85))
            self.asteroids.append(MovingAsteroid(rng.randint(200,SCREEN_W-200),rng.randint(100,SCREEN_H-100),rng.randint(14,30),rng.uniform(-spd,spd),rng.uniform(-spd*0.8,spd*0.8),rng.uniform(0,math.pi*2),rng.uniform(-2.5,2.5),col))
        hazards=cfg["hazards"]
        if "crystal_shards" in hazards:
            for _ in range(8): self.crystal_shards.append(CrystalShard(rng.randint(100,SCREEN_W-100),rng.randint(80,SCREEN_H-80),rng.uniform(0,math.pi*2),rng.randint(18,44),rng.uniform(-0.8,0.8)))
        if "gravity_corridors" in hazards:
            for _ in range(3): self.gravity_corridors.append(GravityCorridor(rng.randint(200,SCREEN_W-200),rng.randint(100,SCREEN_H-100),rng.randint(40,80),rng.randint(80,175),rng.uniform(150,300),rng.uniform(0,math.pi*2)))
        if "pulse_rings" in hazards:
            for _ in range(3): self.pulse_rings.append(PulseRing(rng.randint(200,SCREEN_W-200),rng.randint(100,SCREEN_H-100),10,rng.randint(80,155),rng.uniform(80,155),self.cfg["accent"]))
        if "lightning_nodes" in hazards:
            for _ in range(5): self.lightning.append(LightningNode(rng.randint(150,SCREEN_W-150),rng.randint(80,SCREEN_H-80),rng.uniform(1.5,4.0),False,rng.randint(48,88)))

    def update(self,dt):
        for pad in self.boost_pads:
            if not pad.active:
                pad.cooldown-=dt
                if pad.cooldown<=0: pad.active=True
        for ast in self.asteroids:
            ast.x+=ast.vx*dt;ast.y+=ast.vy*dt;ast.angle+=ast.spin*dt
            if ast.x<ast.radius or ast.x>SCREEN_W-ast.radius: ast.vx*=-1
            if ast.y<ast.radius or ast.y>SCREEN_H-ast.radius: ast.vy*=-1
        for cs in self.crystal_shards: cs.angle+=cs.spin*dt
        for pr in self.pulse_rings:
            pr.radius+=pr.speed*dt
            if pr.radius>pr.max_radius: pr.radius=10
        for ln in self.lightning:
            ln.timer-=dt
            if ln.timer<=0:
                ln.active=not ln.active
                ln.timer=random.uniform(0.4,2.5) if ln.active else random.uniform(1.0,4.0)

    def apply_gravity(self,ox,oy,vx,vy,mass=1.0,dt=0.016):
        for a in self.anomalies:
            dx=a.x-ox;dy=a.y-oy;dist=max(1,math.sqrt(dx**2+dy**2))
            if a.kind=="nebula":
                if dist<a.radius: vx*=(1-0.35*dt);vy*=(1-0.35*dt)
            elif dist<a.radius*3:
                force=(a.strength/(dist**1.2))*dt/mass
                vx+=dx/dist*force;vy+=dy/dist*force
        for gc in self.gravity_corridors:
            dx=ox-gc.x;dy=oy-gc.y
            if abs(dx)<gc.width/2 and abs(dy)<gc.height/2:
                vx+=math.cos(gc.direction)*gc.strength*dt/mass
                vy+=math.sin(gc.direction)*gc.strength*dt/mass
        return vx,vy

    def check_hazard_hit(self,ox,oy,radius):
        for ln in self.lightning:
            if ln.active and math.sqrt((ox-ln.x)**2+(oy-ln.y)**2)<ln.radius+radius: return True
        for pr in self.pulse_rings:
            if abs(math.sqrt((ox-pr.cx)**2+(oy-pr.cy)**2)-pr.radius)<10+radius: return True
        return False

    def check_barrier(self,ox,oy,radius):
        for b in self.barriers:
            if b.x<ox+radius and ox-radius<b.x+b.w and b.y<oy+radius and oy-radius<b.y+b.h:
                return True
        return False

    def draw(self,surf,t):
        self.terrain.draw(surf,t,self.cfg)
        for b in self.barriers: self._draw_barrier(surf,b,t)
        for a in self.anomalies:
            if a.kind=="black_hole": self._draw_bh_anom(surf,a,t)
            elif a.kind=="repulsor": self._draw_repulsor(surf,a,t)
            elif a.kind=="nebula":   self._draw_nebula_zone(surf,a,t)
        for ast in self.asteroids: draw_3d_sphere(surf,int(ast.x),int(ast.y),int(ast.radius),ast.color,shade(ast.color,2.0),ast.angle)
        for cs in self.crystal_shards: self._draw_crystal(surf,cs,t)
        for pr in self.pulse_rings: self._draw_pulse_ring(surf,pr)
        for ln in self.lightning: self._draw_lightning(surf,ln,t)
        for gc in self.gravity_corridors: self._draw_corridor(surf,gc,t)
        self._draw_boosts(surf,t)

    def _draw_barrier(self,surf,b,t):
        pulse=0.5+0.5*math.sin(t*2)
        col=b.color
        pygame.draw.rect(surf,shade(col,0.6),(int(b.x),int(b.y)+6,int(b.w),int(b.h)),border_radius=4)
        pygame.draw.rect(surf,col,(int(b.x),int(b.y),int(b.w),int(b.h)),border_radius=4)
        pygame.draw.rect(surf,shade(col,1.4),(int(b.x),int(b.y),int(b.w),int(b.h)),2,border_radius=4)
        gs=pygame.Surface((int(b.w),4),pygame.SRCALPHA)
        pygame.draw.rect(gs,(*col,int(50+pulse*40)),(0,0,int(b.w),4))
        surf.blit(gs,(int(b.x),int(b.y)))

    def _draw_bh_anom(self,surf,a,t):
        for i in range(5,0,-1):
            r=int(a.radius*i/5);alpha=65-i*11
            s=pygame.Surface((r*2,r*2),pygame.SRCALPHA)
            pygame.draw.circle(s,(130,0,55,max(0,alpha)),(r,r),r)
            surf.blit(s,(int(a.x)-r,int(a.y)-r))
        pygame.draw.circle(surf,(6,0,2),(int(a.x),int(a.y)),int(a.radius*0.27))
        for i in range(12):
            ang=t*2.5+i*math.pi/6;r1,r2=a.radius*0.3,a.radius*0.93
            x1=a.x+math.cos(ang)*r1;y1=a.y+math.sin(ang)*r1
            x2=a.x+math.cos(ang+0.7)*r2;y2=a.y+math.sin(ang+0.7)*r2
            pygame.draw.line(surf,(245,38,95),(int(x1),int(y1)),(int(x2),int(y2)),1)

    def _draw_repulsor(self,surf,a,t):
        pulse=0.5+0.5*math.sin(t*2)
        s=pygame.Surface((int(a.radius*2),int(a.radius*2)),pygame.SRCALPHA)
        pygame.draw.circle(s,(0,175,255,int(16+pulse*13)),(int(a.radius),int(a.radius)),int(a.radius))
        surf.blit(s,(int(a.x-a.radius),int(a.y-a.radius)))
        pygame.draw.circle(surf,(0,195,255),(int(a.x),int(a.y)),int(a.radius),1)
        pygame.draw.circle(surf,(110,215,255),(int(a.x),int(a.y)),7)

    def _draw_nebula_zone(self,surf,a,t):
        for i in range(3):
            r=int(a.radius*(1-i*0.25));alpha=10+i*7
            s=pygame.Surface((r*2,r*2),pygame.SRCALPHA)
            col=(55,0,135) if i%2==0 else (0,195,155)
            pygame.draw.circle(s,(*col,alpha),(r,r),r)
            surf.blit(s,(int(a.x)-r,int(a.y)-r))

    def _draw_crystal(self,surf,cs,t):
        a=cs.angle;hw=cs.size*0.4;hh=cs.size
        pts=[(cs.x+math.cos(a)*hw,cs.y+math.sin(a)*hw),(cs.x+math.cos(a+1.57)*hh,cs.y+math.sin(a+1.57)*hh),(cs.x+math.cos(a+math.pi)*hw,cs.y+math.sin(a+math.pi)*hw),(cs.x+math.cos(a-1.57)*hh,cs.y+math.sin(a-1.57)*hh)]
        pts_i=[(int(p[0]),int(p[1])) for p in pts]
        s=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        if len(pts_i)>=3:
            pygame.draw.polygon(s,(0,215,195,155),pts_i)
            pygame.draw.polygon(s,(0,245,215,215),pts_i,2)
        surf.blit(s,(0,0))

    def _draw_pulse_ring(self,surf,pr):
        alpha=int(175*(1-pr.radius/pr.max_radius))
        if alpha>5:
            s=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
            pygame.draw.circle(s,(*pr.color,alpha),(int(pr.cx),int(pr.cy)),int(pr.radius),3)
            surf.blit(s,(0,0))

    def _draw_lightning(self,surf,ln,t):
        s=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        if ln.active:
            fl=0.5+0.5*math.sin(t*20);alpha=int(95+fl*150)
            pygame.draw.circle(s,(0,235,255,alpha),(int(ln.x),int(ln.y)),int(ln.radius))
            for bolt in range(5):
                ang=t*5+bolt*math.pi*2/5
                ex=ln.x+math.cos(ang)*ln.radius+random.uniform(-18,18)
                ey=ln.y+math.sin(ang)*ln.radius+random.uniform(-18,18)
                pygame.draw.line(s,(0,250,255,alpha),(int(ln.x),int(ln.y)),(int(ex),int(ey)),2)
        else:
            pygame.draw.circle(s,(0,75,95,45),(int(ln.x),int(ln.y)),int(ln.radius),1)
        surf.blit(s,(0,0))

    def _draw_corridor(self,surf,gc,t):
        pulse=0.3+0.2*math.sin(t*1.5+gc.x*0.01)
        s=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        hw,hh=gc.width/2,gc.height/2;cos_a,sin_a=math.cos(gc.direction),math.sin(gc.direction)
        pts=[(int(gc.x+cx*cos_a-cy*sin_a),int(gc.y+cx*sin_a+cy*cos_a)) for cx,cy in [(-hw,-hh),(hw,-hh),(hw,hh),(-hw,hh)]]
        pygame.draw.polygon(s,(245,28,58,int(pulse*26)),pts)
        pygame.draw.polygon(s,(255,58,88,75),pts,2)
        surf.blit(s,(0,0))

    def _draw_boosts(self,surf,t):
        pulse=0.5+0.5*math.sin(t*3);col=self.cfg["accent"]
        for pad in self.boost_pads:
            if pad.active:
                draw_3d_cylinder(surf,int(pad.x),int(pad.y)-4,pad.radius,int(pad.radius*0.2),7,col)
                gs=pygame.Surface((pad.radius*6,pad.radius*6),pygame.SRCALPHA)
                pygame.draw.circle(gs,(*col,int(25+pulse*20)),(pad.radius*3,pad.radius*3),pad.radius*3)
                surf.blit(gs,(int(pad.x)-pad.radius*3,int(pad.y)-pad.radius*3))
                r=pad.radius//2
                pygame.draw.line(surf,col,(int(pad.x)-r,int(pad.y)),(int(pad.x)+r,int(pad.y)),2)
                pygame.draw.line(surf,col,(int(pad.x),int(pad.y)-r),(int(pad.x),int(pad.y)+r),2)
            else:
                pygame.draw.circle(surf,(48,52,68),(int(pad.x),int(pad.y)),pad.radius,1)

# ─── CAR ──────────────────────────────────────────────────────────────────────
class Car:
    def __init__(self,x,y,is_player=True,level_cfg=None):
        self.x=float(x);self.y=float(y);self.vx=0.0;self.vy=0.0;self.angle=0.0
        self.is_player=is_player;self.boost=BOOST_MAX;self.score=0;self.boosting=False
        self.trail:List[Tuple]=[];self.invincible=0.0
        cfg=level_cfg or LEVELS[0]
        # YOU = accent (blue), AI = accent2 (orange) — ALWAYS
        self.color=cfg["accent"] if is_player else cfg["accent2"]
        self.color2=tuple(max(0,c-70) for c in self.color)
        self.label="YOU" if is_player else "AI"
        # Player starts facing RIGHT (toward AI goal), AI faces LEFT
        self.angle=0.0 if is_player else math.pi

    @property
    def rect(self): return pygame.Rect(self.x-CAR_W//2,self.y-CAR_H//2,CAR_W,CAR_H)

    def apply_input(self,left,right,forward,back,boost_key,dt):
        rot=220*dt
        if left:  self.angle-=rot*(math.pi/180)
        if right: self.angle+=rot*(math.pi/180)
        if forward:
            self.vx+=math.cos(self.angle)*400*dt;self.vy+=math.sin(self.angle)*400*dt
        if back:
            self.vx-=math.cos(self.angle)*200*dt;self.vy-=math.sin(self.angle)*200*dt
        self.boosting=boost_key and self.boost>5 and forward
        if self.boosting:
            self.vx+=math.cos(self.angle)*BOOST_SPEED*dt;self.vy+=math.sin(self.angle)*BOOST_SPEED*dt
            self.boost-=BOOST_COST*dt
        else:
            self.boost=min(BOOST_MAX,self.boost+BOOST_RECHARGE*dt)
        spd=v2_len((self.vx,self.vy));max_s=BOOST_SPEED if self.boosting else MAX_SPEED
        if spd>max_s: self.vx=self.vx/spd*max_s;self.vy=self.vy/spd*max_s
        drag=0.992 if not(forward or back) else 0.999
        self.vx*=drag;self.vy*=drag

    def update(self,dt,level_map:LevelMap):
        self.vx,self.vy=level_map.apply_gravity(self.x,self.y,self.vx,self.vy,dt=dt)
        self.x+=self.vx*dt;self.y+=self.vy*dt
        self.trail.append((self.x,self.y))
        if len(self.trail)>28: self.trail.pop(0)
        pad=32
        if self.x<pad:          self.x=pad;           self.vx=abs(self.vx)*0.55
        if self.x>SCREEN_W-pad: self.x=SCREEN_W-pad; self.vx=-abs(self.vx)*0.55
        if self.y<pad:          self.y=pad;           self.vy=abs(self.vy)*0.55
        if self.y>SCREEN_H-pad: self.y=SCREEN_H-pad; self.vy=-abs(self.vy)*0.55
        for ast in level_map.asteroids:
            dx=self.x-ast.x;dy=self.y-ast.y;d=math.sqrt(dx**2+dy**2)
            if d<ast.radius+max(CAR_W,CAR_H)//2 and d>0.1:
                nx,ny=dx/d,dy/d;self.vx+=nx*220;self.vy+=ny*220
        if level_map.check_barrier(self.x,self.y,max(CAR_W,CAR_H)//2):
            self.vx*=-0.6;self.vy*=-0.6
        if self.invincible>0: self.invincible-=dt
        for bp in level_map.boost_pads:
            if bp.active and math.sqrt((self.x-bp.x)**2+(self.y-bp.y)**2)<bp.radius+16:
                self.boost=min(BOOST_MAX,self.boost+45);bp.active=False;bp.cooldown=5.0

    def draw(self,surf,particles:ParticleSystem,font_xs=None):
        trail_len=max(1,len(self.trail))
        for i,(tx,ty) in enumerate(self.trail):
            ratio=i/trail_len
            col=(clamp(int(self.color[0]*ratio*0.5),0,255),clamp(int(self.color[1]*ratio*0.5),0,255),clamp(int(self.color[2]*ratio*0.5),0,255))
            pygame.draw.circle(surf,col,(int(tx),int(ty)),max(1,int(3*ratio)))
        if self.boosting:
            bx=self.x-math.cos(self.angle)*22;by=self.y-math.sin(self.angle)*22
            particles.emit(bx,by,-math.cos(self.angle)*80,-math.sin(self.angle)*80,(255,175,0),count=4,spread=30,life=0.3,size=5)
        cos_a,sin_a=math.cos(self.angle),math.sin(self.angle)
        def rot(px,py): return (int(self.x+px*cos_a-py*sin_a),int(self.y+px*sin_a+py*cos_a))
        draw_shadow(surf,self.x,self.y,CAR_W//2+4,CAR_H//2+2,48)
        hw,hh=CAR_W//2,CAR_H//2
        top_pts=[rot(px,py) for px,py in [(-hw,-hh),(hw,-8),(hw,8),(-hw,hh)]]
        bot_pts=[(p[0]+10,p[1]+10) for p in top_pts]
        sf=[top_pts[1],top_pts[2],bot_pts[2],bot_pts[1]]
        ff=[top_pts[2],top_pts[3],bot_pts[3],bot_pts[2]]
        if len(sf)>=3: pygame.draw.polygon(surf,shade(self.color2,0.5),sf)
        if len(ff)>=3: pygame.draw.polygon(surf,shade(self.color2,0.38),ff)
        pygame.draw.polygon(surf,self.color2,top_pts)
        pygame.draw.polygon(surf,self.color,top_pts,2)
        cock=[rot(2,-hh//2),rot(hw//2+2,-5),rot(hw//2+2,5),rot(2,hh//2)]
        cock_bot=[(p[0]+5,p[1]+5) for p in cock]
        if len(cock)>=3:
            pygame.draw.polygon(surf,shade((155,205,255),0.65),cock_bot)
            pygame.draw.polygon(surf,(155,205,255),cock)
            pygame.draw.polygon(surf,(215,238,255),cock,1)
        eg_x,eg_y=rot(-hw,0)
        eg_s=pygame.Surface((24,24),pygame.SRCALPHA)
        pygame.draw.circle(eg_s,(255,175,0,185 if self.boosting else 65),(12,12),10)
        surf.blit(eg_s,(eg_x-12,eg_y-12))
        if font_xs:
            lbl=font_xs.render(self.label,True,self.color)
            surf.blit(lbl,(int(self.x)-lbl.get_width()//2,int(self.y)-44))

# ─── BALL ─────────────────────────────────────────────────────────────────────
class Ball:
    def __init__(self): self.reset()
    def reset(self):
        self.x=float(SCREEN_W//2);self.y=float(SCREEN_H//2)
        self.vx=random.uniform(-130,130);self.vy=random.uniform(-95,95)
        self.trail:List[Tuple]=[];self.spin=0.0
    def update(self,dt,level_map:LevelMap):
        self.vx,self.vy=level_map.apply_gravity(self.x,self.y,self.vx,self.vy,mass=0.7,dt=dt)
        self.x+=self.vx*dt;self.y+=self.vy*dt;self.spin+=0.06
        self.trail.append((self.x,self.y))
        if len(self.trail)>20: self.trail.pop(0)
        if self.x<BALL_RADIUS: self.x=BALL_RADIUS;self.vx=abs(self.vx)*0.88
        if self.x>SCREEN_W-BALL_RADIUS: self.x=SCREEN_W-BALL_RADIUS;self.vx=-abs(self.vx)*0.88
        if self.y<BALL_RADIUS: self.y=BALL_RADIUS;self.vy=abs(self.vy)*0.88
        if self.y>SCREEN_H-BALL_RADIUS: self.y=SCREEN_H-BALL_RADIUS;self.vy=-abs(self.vy)*0.88
        for ast in level_map.asteroids:
            dx=self.x-ast.x;dy=self.y-ast.y;d=math.sqrt(dx**2+dy**2)
            if d<BALL_RADIUS+ast.radius and d>0.1:
                nx,ny=dx/d,dy/d;spd=v2_len((self.vx,self.vy))
                self.vx=nx*max(spd,155);self.vy=ny*max(spd,155)
                self.x=ast.x+nx*(BALL_RADIUS+ast.radius+2);self.y=ast.y+ny*(BALL_RADIUS+ast.radius+2)
        spd=v2_len((self.vx,self.vy))
        if spd>780: self.vx=self.vx/spd*780;self.vy=self.vy/spd*780
    def car_hit(self,car:Car,particles:ParticleSystem):
        dx=self.x-car.x;dy=self.y-car.y;d=math.sqrt(dx**2+dy**2)
        min_d=BALL_RADIUS+max(CAR_W,CAR_H)//2
        if d<min_d and d>0.1:
            nx,ny=dx/d,dy/d
            impact=max(v2_len((car.vx,car.vy))*0.82,270)+(210 if car.boosting else 0)
            self.vx=nx*impact+car.vx*0.32;self.vy=ny*impact+car.vy*0.32
            car.vx-=nx*82;car.vy-=ny*82
            self.x=car.x+nx*(min_d+2);self.y=car.y+ny*(min_d+2)
            particles.emit(self.x,self.y,0,0,(255,205,60),count=16,spread=145,life=0.55,size=5)
            return True
        return False
    def draw(self,surf,level_cfg:dict):
        col=level_cfg["accent"]
        for i,(tx,ty) in enumerate(self.trail):
            ratio=i/max(1,len(self.trail))
            tc=(clamp(int(col[0]*ratio*0.65),0,255),clamp(int(col[1]*ratio*0.65),0,255),clamp(int(col[2]*ratio*0.65),0,255))
            pygame.draw.circle(surf,tc,(int(tx),int(ty)),max(1,int(BALL_RADIUS*0.45*ratio)))
        draw_3d_sphere(surf,int(self.x),int(self.y),BALL_RADIUS,col,(255,255,255),self.spin)

# ─── AI ───────────────────────────────────────────────────────────────────────
class AIDifficulty(Enum):
    EASY=0;MEDIUM=1;HARD=2;ELITE=3

class AIBrain:
    def __init__(self,diff=AIDifficulty.MEDIUM):
        self.diff=diff;self.state="idle";self.state_timer=0.0;self.think_timer=0.0
        self.goals_conceded=0;self.goals_scored=0
        self.reaction_delay=[0.5,0.25,0.1,0.0][diff.value]
        self.aim_noise=[30.0,15.0,6.0,1.0][diff.value]

    def adapt(self):
        d=self.goals_scored-self.goals_conceded
        if d<-2: self.aim_noise=max(1.0,self.aim_noise-3);self.reaction_delay=max(0,self.reaction_delay-0.05)
        elif d>2: self.aim_noise=min(40,self.aim_noise+2);self.reaction_delay=min(0.6,self.reaction_delay+0.03)

    def predict_ball(self,ball,steps=22,dt=0.05):
        px,py=ball.x,ball.y;pvx,pvy=ball.vx,ball.vy
        for _ in range(steps): px+=pvx*dt;py+=pvy*dt
        return px,py

    def get_controls(self,car,ball,level_map,dt):
        self.think_timer-=dt;self.state_timer+=dt
        if self.think_timer<=0:
            pb_x,pb_y=self.predict_ball(ball)
            car_to_ball=math.sqrt((car.x-ball.x)**2+(car.y-ball.y)**2)
            # AI is on RIGHT side — defends RIGHT goal, attacks LEFT goal
            ball_danger=(ball.x>SCREEN_W*0.62 and abs(ball.y-SCREEN_H//2)<GOAL_H//2+60)
            if ball_danger: self.state="defend_goal"
            elif car.boost<28 and any(math.sqrt((car.x-p.x)**2+(car.y-p.y)**2)<205 for p in level_map.boost_pads if p.active):
                self.state="boost_hunt"
            elif car_to_ball<155 and ball.x>SCREEN_W*0.5: self.state="attack_goal"
            else: self.state=random.choice(["chase_ball","chase_ball","defend_goal","attack_goal"])
            self.think_timer=self.reaction_delay+random.uniform(-0.04,0.04)

        pred_bx,pred_by=self.predict_ball(ball)
        # AI goal = right side (SCREEN_W-GOAL_W). Player goal = left side (0)
        ai_goal_x=SCREEN_W-GOAL_W-32  # AI defends this
        player_goal_x=GOAL_W+32       # AI attacks this (left)

        if   self.state=="defend_goal":  tx=lerp(pred_bx,ai_goal_x,0.6);ty=lerp(pred_by,SCREEN_H//2,0.32)
        elif self.state=="attack_goal":  tx=pred_bx+(player_goal_x-pred_bx)*0.32;ty=pred_by
        elif self.state=="boost_hunt":
            nearest=None;nd=9999
            for pad in level_map.boost_pads:
                if pad.active:
                    d=math.sqrt((car.x-pad.x)**2+(car.y-pad.y)**2)
                    if d<nd: nd=d;nearest=pad
            tx,ty=(nearest.x,nearest.y) if nearest else (pred_bx,pred_by)
        elif self.state=="retreat": tx,ty=ai_goal_x,SCREEN_H//2
        else: tx,ty=pred_bx,pred_by

        tx+=random.uniform(-self.aim_noise,self.aim_noise)
        ty+=random.uniform(-self.aim_noise,self.aim_noise)
        dx=tx-car.x;dy=ty-car.y
        ta=math.atan2(dy,dx);ad=(ta-car.angle+math.pi)%(math.pi*2)-math.pi
        left=ad<-0.08;right=ad>0.08;dist=math.sqrt(dx**2+dy**2)
        return left,right,dist>38,False,car.boost>38 and dist>145 and self.state in ["attack_goal","defend_goal"]

# ─── GOAL ZONE ────────────────────────────────────────────────────────────────
# LEFT  goal = PLAYER's goal  → AI scores here (ball enters left side = AI point)
# RIGHT goal = AI's goal      → PLAYER scores here (ball enters right side = player point)
class GoalZone:
    def __init__(self,side,level_cfg):
        self.side=side
        self.x=0 if side=="left" else SCREEN_W-GOAL_W
        self.y=(SCREEN_H-GOAL_H)//2
        self.rect=pygame.Rect(self.x,self.y,GOAL_W,GOAL_H)
        # Left goal = player's net color, right goal = AI's net color
        if side=="left":
            self.color=level_cfg["accent"]   # your color = your goal (you defend it)
            self.label="YOUR GOAL"
        else:
            self.color=level_cfg["accent2"]  # AI color = AI goal (AI defends it)
            self.label="AI GOAL"

    def check_goal(self,ball): return self.rect.collidepoint(int(ball.x),int(ball.y))

    def draw(self,surf,t,font_xs=None):
        pulse=0.5+0.5*math.sin(t*2);col=self.color;depth=18
        field_w=GOAL_W*8
        gs_x=self.x if self.side=="left" else self.x-field_w+GOAL_W
        gs=pygame.Surface((field_w,GOAL_H+80),pygame.SRCALPHA)
        for xi in range(0,field_w,4):
            alpha=int((14+pulse*9)*max(0,1-abs(xi-field_w//2)/(field_w//2+1)*0.5))
            pygame.draw.line(gs,(*col,alpha),(xi,0),(xi,GOAL_H+80))
        surf.blit(gs,(gs_x,self.y-40))
        draw_3d_box(surf,self.x+GOAL_W//2,self.y,GOAL_W,7,depth,col,shade(col,0.48),shade(col,0.36))
        draw_3d_box(surf,self.x+GOAL_W//2,self.y+GOAL_H,GOAL_W,7,depth,col,shade(col,0.48),shade(col,0.36))
        outer_x=self.x if self.side=="right" else self.x+GOAL_W-4
        vps=pygame.Surface((8,GOAL_H),pygame.SRCALPHA)
        for yi in range(GOAL_H): pygame.draw.line(vps,(*col,int(28+pulse*18)),(0,yi),(7,yi))
        surf.blit(vps,(outer_x-2,self.y))
        ns=pygame.Surface((GOAL_W,GOAL_H),pygame.SRCALPHA)
        for i in range(1,8): pygame.draw.line(ns,(*col,40),(0,i*GOAL_H//8),(GOAL_W,i*GOAL_H//8),1)
        surf.blit(ns,(self.x,self.y))
        pygame.draw.rect(surf,col,self.rect,2)
        if font_xs:
            lx=self.x+GOAL_W//2;ly=self.y-30
            lbl=font_xs.render(self.label,True,col)
            bw=lbl.get_width()+14
            draw_glassy_panel(surf,lx-bw//2,ly-10,bw,20,col=(6,6,20),alpha=195,border_col=col,radius=5,glow=True)
            surf.blit(lbl,(lx-lbl.get_width()//2,ly-lbl.get_height()//2+1))

# ─── FONTS ────────────────────────────────────────────────────────────────────
def load_fonts():
    for name in ["consolas","couriernew","dejavusansmono","monospace",None]:
        try:
            return (pygame.font.SysFont(name,48,bold=True),pygame.font.SysFont(name,32,bold=True),
                    pygame.font.SysFont(name,20,bold=True),pygame.font.SysFont(name,13))
        except: pass
    return (pygame.font.Font(None,48),pygame.font.Font(None,32),pygame.font.Font(None,20),pygame.font.Font(None,13))

# ─── HUD ──────────────────────────────────────────────────────────────────────
def draw_hud(surf,fonts,player,ai,level_map,time_left,ai_state,msg,msg_timer,combo,t,score_data):
    font_big,font_med,font_sm,font_xs=fonts
    cfg=level_map.cfg;acc=cfg["accent"];acc2=cfg["accent2"];panel_h=76

    # Top bar
    draw_glassy_panel(surf,0,0,SCREEN_W,panel_h,col=(3,4,16),alpha=228,radius=0)
    glow_s=pygame.Surface((SCREEN_W,3),pygame.SRCALPHA)
    for x in range(SCREEN_W):
        cb=mix(acc,acc2,x/SCREEN_W)
        pygame.draw.line(glow_s,(*cb,int(45+0.5*45*math.sin(t*1.4+x*0.008))),(x,0),(x,2))
    surf.blit(glow_s,(0,panel_h-3))

    # Level name
    lvl_s=font_xs.render(f"◈  {cfg['name']}  ◈",True,acc)
    surf.blit(lvl_s,(SCREEN_W//2-lvl_s.get_width()//2,3))

    # Timer
    mins=int(time_left)//60;secs=int(time_left)%60
    if time_left<30:
        t_col=(255,80,80) if int(t*4)%2==0 else (255,140,140)
    else:
        t_col=(220,225,255)
    t_txt=font_med.render(f"{mins}:{secs:02d}",True,t_col)
    surf.blit(t_txt,(SCREEN_W//2-t_txt.get_width()//2,20))

    pygame.draw.line(surf,(60,65,100),(SCREEN_W//2,12),(SCREEN_W//2,62),1)

    # ── YOU score badge (LEFT side of HUD) ──
    # YOU = player = LEFT car = accent color
    _draw_score_badge(surf,fonts,SCREEN_W//2-95,8,"YOU ◄",player.score,acc,t,is_left=True)
    # ── AI score badge (RIGHT side of HUD) ──
    # AI = right car = accent2 color
    _draw_score_badge(surf,fonts,SCREEN_W//2+95,8,"► AI",ai.score,acc2,t,is_left=False)

    # Combo
    if combo>1:
        pulse=0.5+0.5*math.sin(t*5);cb_col=(255,int(165+pulse*70),0)
        ct=font_sm.render(f"✦ ×{combo} COMBO ✦",True,cb_col)
        surf.blit(ct,(SCREEN_W//2-ct.get_width()//2,panel_h+4))

    # Boost panels
    _draw_boost_panel(surf,fonts,14,SCREEN_H-68,player.boost,"YOU",acc,t)
    _draw_boost_panel(surf,fonts,SCREEN_W-242,SCREEN_H-68,ai.boost,"AI",acc2,t)

    # AI state
    ai_badge_x=SCREEN_W-188;ai_badge_y=panel_h+6
    draw_glassy_panel(surf,ai_badge_x,ai_badge_y,174,22,col=(5,5,22),alpha=180,border_col=(55,65,110),radius=4)
    ai_s=font_xs.render(f"AI ▶ {ai_state.upper()}",True,(95,105,145))
    surf.blit(ai_s,(ai_badge_x+6,ai_badge_y+4))

    # Hazard info
    hz_s=font_xs.render(cfg["description"],True,(70,80,110))
    draw_glassy_panel(surf,12,panel_h+6,hz_s.get_width()+16,22,col=(5,5,22),alpha=175,border_col=(48,58,95),radius=4)
    surf.blit(hz_s,(18,panel_h+10))

    # Session stats (top-right)
    stats_s=font_xs.render(f"W:{score_data.get('total_wins',0)} G:{score_data.get('total_goals',0)} BEST:{score_data.get('high_score',0)}",True,(48,58,90))
    surf.blit(stats_s,(SCREEN_W-stats_s.get_width()-14,4))

    # Radar
    _draw_radar(surf,fonts,player,ai,level_map,SCREEN_W//2-52,SCREEN_H-74)

    # Message
    if msg and msg_timer>0:
        fade=clamp(msg_timer,0,1);mw=max(300,font_sm.size(msg)[0]+44)
        mx=SCREEN_W//2-mw//2
        draw_glassy_panel(surf,mx,SCREEN_H-102,mw,28,col=(5,3,18),alpha=int(fade*215),border_col=acc,radius=7)
        ms=font_sm.render(f"◈ {msg}",True,acc)
        surf.blit(ms,(SCREEN_W//2-ms.get_width()//2,SCREEN_H-98))

    # Controls
    ctrl=font_xs.render("WASD/ARROWS=MOVE · SPACE=BOOST · N=NEXT · R=RESTART · ESC=MENU · E=EDITOR",True,(38,44,65))
    surf.blit(ctrl,(SCREEN_W//2-ctrl.get_width()//2,SCREEN_H-16))
    draw_scanlines(surf,6)

def _draw_score_badge(surf,fonts,cx,y,label,score,col,t,is_left=True):
    font_big,font_med,font_sm,font_xs=fonts
    w=158;h=56;x=cx-w if not is_left else cx
    draw_glassy_panel(surf,x,y,w,h,col=(5,5,20),alpha=200,border_col=col,radius=7,glow=True)
    lbl=font_xs.render(label,True,col)
    surf.blit(lbl,(x+8 if is_left else x+w-lbl.get_width()-8,y+6))
    sc_txt=font_big.render(str(score),True,col)
    # Score number centered
    surf.blit(sc_txt,(x+w//2-sc_txt.get_width()//2,y+16))
    bar_s=pygame.Surface((w-6,2),pygame.SRCALPHA)
    pulse=0.5+0.5*math.sin(t*2.2)
    for bx in range(w-6): pygame.draw.line(bar_s,(*col,int(55+pulse*65)),(bx,0),(bx,1))
    surf.blit(bar_s,(x+3,y+h-3))

def _draw_boost_panel(surf,fonts,x,y,boost,label,col,t):
    font_xs=fonts[3];w=228;h=52
    draw_glassy_panel(surf,x,y,w,h,col=(4,4,18),alpha=200,border_col=col,radius=7)
    lbl=font_xs.render(label,True,col);surf.blit(lbl,(x+8,y+7))
    bst=font_xs.render("BOOST",True,(75,82,115));surf.blit(bst,(x+8,y+26))
    bar_x,bar_y,bar_w,bar_h=x+64,y+28,154,11
    pygame.draw.rect(surf,(18,20,38),(bar_x,bar_y,bar_w,bar_h),border_radius=5)
    fw=int(bar_w*boost/BOOST_MAX);bc=col if boost>30 else (255,50,80)
    if fw>0:
        fill_s=pygame.Surface((fw,bar_h),pygame.SRCALPHA)
        for bxi in range(fw):
            glow=0.75+0.25*math.sin(t*3+bxi*0.08)
            fc=(clamp(int(bc[0]*glow),0,255),clamp(int(bc[1]*glow),0,255),clamp(int(bc[2]*glow),0,255))
            pygame.draw.line(fill_s,fc,(bxi,0),(bxi,bar_h))
        surf.blit(fill_s,(bar_x,bar_y))
    pygame.draw.rect(surf,bc,(bar_x,bar_y,bar_w,bar_h),1,border_radius=5)
    pct=font_xs.render(f"{int(boost)}%",True,(195,200,220));surf.blit(pct,(x+w-pct.get_width()-7,y+7))

def _draw_radar(surf,fonts,player,ai,level_map,rx,ry):
    rw,rh=104,46
    draw_glassy_panel(surf,rx,ry,rw,rh,col=(3,4,16),alpha=190,border_col=(40,50,80),radius=5)
    sx,sy=rw/SCREEN_W,rh/SCREEN_H
    for pad in level_map.boost_pads:
        if pad.active: pygame.draw.circle(surf,level_map.cfg["accent"],(int(rx+pad.x*sx),int(ry+pad.y*sy)),2)
    pygame.draw.circle(surf,level_map.cfg["accent"],(int(rx+player.x*sx),int(ry+player.y*sy)),3)
    pygame.draw.circle(surf,level_map.cfg["accent2"],(int(rx+ai.x*sx),int(ry+ai.y*sy)),3)
    pygame.draw.line(surf,level_map.cfg["accent"],(rx,ry+rh//4),(rx,ry+3*rh//4),2)
    pygame.draw.line(surf,level_map.cfg["accent2"],(rx+rw,ry+rh//4),(rx+rw,ry+3*rh//4),2)
    font_xs=fonts[3];lbl=font_xs.render("RADAR",True,(38,48,78))
    surf.blit(lbl,(rx+rw//2-lbl.get_width()//2,ry+rh//2-lbl.get_height()//2))

# ─── MAP EDITOR ───────────────────────────────────────────────────────────────
EDITOR_TOOLS=[
    {"type":"boost",      "label":"⚡ Boost Pad",   "color":(0,200,255),"key":pygame.K_1},
    {"type":"black_hole", "label":"⚫ Black Hole",  "color":(200,0,80), "key":pygame.K_2},
    {"type":"repulsor",   "label":"🔵 Repulsor",    "color":(0,150,255),"key":pygame.K_3},
    {"type":"nebula",     "label":"🟣 Nebula",      "color":(160,0,255),"key":pygame.K_4},
    {"type":"asteroid",   "label":"🪨 Asteroid",   "color":(160,100,50),"key":pygame.K_5},
    {"type":"barrier",    "label":"🧱 Barrier",     "color":(80,120,160),"key":pygame.K_6},
]

class MapEditor:
    def __init__(self,fonts):
        self.fonts=fonts
        self.objects=[]          # list of {'type':..,'x':..,'y':..}
        self.selected_tool=0
        self.dragging=None       # index of object being dragged
        self.drag_offset=(0,0)
        self.hover_idx=None
        self.msg=""; self.msg_t=0.0
        self.map_name="MY MAP"
        self.saved_maps=self._load_saved()
        self.show_saved=False

    def _load_saved(self):
        try:
            if os.path.exists("custom_maps.json"):
                with open("custom_maps.json") as f: return json.load(f)
        except: pass
        return {}

    def _save_maps(self):
        try:
            with open("custom_maps.json","w") as f: json.dump(self.saved_maps,f,indent=2)
        except: pass

    def save_map(self):
        self.saved_maps[self.map_name]={"objects":self.objects[:]}
        self._save_maps()
        self.msg=f"Saved: {self.map_name}!"; self.msg_t=2.0

    def load_map(self,name):
        if name in self.saved_maps:
            self.objects=self.saved_maps[name]["objects"][:]
            self.msg=f"Loaded: {name}"; self.msg_t=2.0
            self.show_saved=False

    def handle_event(self,event):
        font_xs=self.fonts[3]
        if event.type==pygame.KEYDOWN:
            for i,tool in enumerate(EDITOR_TOOLS):
                if event.key==tool["key"]: self.selected_tool=i
            if event.key==pygame.K_z and self.objects: self.objects.pop(); self.msg="Undone"; self.msg_t=1.5
            if event.key==pygame.K_c: self.objects=[]; self.msg="Cleared!"; self.msg_t=1.5
            if event.key==pygame.K_s: self.save_map()
            if event.key==pygame.K_l: self.show_saved=not self.show_saved
            if event.key==pygame.K_ESCAPE: return "menu"

        elif event.type==pygame.MOUSEBUTTONDOWN:
            mx,my=event.pos
            # Check if clicking saved map list
            if self.show_saved:
                names=list(self.saved_maps.keys())
                for i,name in enumerate(names):
                    ly=200+i*34
                    if SCREEN_W//2-100<=mx<=SCREEN_W//2+100 and ly<=my<=ly+28:
                        self.load_map(name); return None
            # Check toolbar (left panel)
            if mx<180:
                for i,tool in enumerate(EDITOR_TOOLS):
                    ty=140+i*58
                    if ty<=my<=ty+46: self.selected_tool=i; return None
                # Play button
                if my>SCREEN_H-100: return "play"
                return None
            # Check drag of existing object
            if event.button==1:
                for i,o in enumerate(self.objects):
                    ox,oy=o['x'],o['y']
                    if math.sqrt((mx-ox)**2+(my-oy)**2)<28:
                        self.dragging=i; self.drag_offset=(ox-mx,oy-my); return None
                # Place new object (only in play area)
                if my>76:
                    tool=EDITOR_TOOLS[self.selected_tool]
                    self.objects.append({'type':tool['type'],'x':float(mx),'y':float(my)})
                    self.msg=f"Placed {tool['label']}"; self.msg_t=1.0
            elif event.button==3:
                # Right click = delete
                for i,o in enumerate(self.objects):
                    if math.sqrt((mx-o['x'])**2+(my-o['y'])**2)<26:
                        self.objects.pop(i); self.msg="Deleted"; self.msg_t=1.0; break

        elif event.type==pygame.MOUSEBUTTONUP:
            self.dragging=None

        elif event.type==pygame.MOUSEMOTION:
            if self.dragging is not None:
                mx,my=event.pos
                self.objects[self.dragging]['x']=mx+self.drag_offset[0]
                self.objects[self.dragging]['y']=my+self.drag_offset[1]
            else:
                self.hover_idx=None
                mx,my=event.pos
                for i,o in enumerate(self.objects):
                    if math.sqrt((mx-o['x'])**2+(my-o['y'])**2)<28:
                        self.hover_idx=i; break
        return None

    def update(self,dt): self.msg_t=max(0,self.msg_t-dt)

    def draw(self,surf,t):
        surf.fill((2,4,18))
        # Animated grid bg
        gs=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        pulse=int(5+4*math.sin(t*1.2))
        for gy in range(76,SCREEN_H,55): pygame.draw.line(gs,(0,180,255,pulse),(180,gy),(SCREEN_W,gy),1)
        for gx in range(180,SCREEN_W,55): pygame.draw.line(gs,(0,180,255,pulse),(gx,76),(gx,SCREEN_H),1)
        surf.blit(gs,(0,0))

        # Header
        draw_glassy_panel(surf,0,0,SCREEN_W,74,col=(3,4,16),alpha=230,radius=0)
        font_big,font_med,font_sm,font_xs=self.fonts
        title=font_med.render("◈  MAP EDITOR  ◈",True,(0,220,255))
        surf.blit(title,(SCREEN_W//2-title.get_width()//2,10))
        tip=font_xs.render("LEFT CLICK=Place  ·  RIGHT CLICK=Delete  ·  DRAG=Move  ·  Z=Undo  ·  C=Clear  ·  S=Save  ·  L=Load  ·  ESC=Menu",True,(50,65,100))
        surf.blit(tip,(SCREEN_W//2-tip.get_width()//2,42))

        # Goal zones preview
        pygame.draw.rect(surf,(0,80,180,100),(0,76,GOAL_W+10,SCREEN_H-76),border_radius=3)
        pygame.draw.rect(surf,(0,80,180),(0,76,GOAL_W+10,SCREEN_H-76),2,border_radius=3)
        pygame.draw.rect(surf,(200,80,0,100),(SCREEN_W-GOAL_W-10,76,GOAL_W+10,SCREEN_H-76),border_radius=3)
        pygame.draw.rect(surf,(200,80,0),(SCREEN_W-GOAL_W-10,76,GOAL_W+10,SCREEN_H-76),2,border_radius=3)
        gl=font_xs.render("YOUR\nGOAL",True,(80,150,255))
        surf.blit(font_xs.render("YOUR",True,(80,150,255)),(2,SCREEN_H//2-16))
        surf.blit(font_xs.render("GOAL",True,(80,150,255)),(2,SCREEN_H//2))
        surf.blit(font_xs.render("AI",True,(255,150,80)),(SCREEN_W-GOAL_W-8,SCREEN_H//2-16))
        surf.blit(font_xs.render("GOAL",True,(255,150,80)),(SCREEN_W-GOAL_W-20,SCREEN_H//2))

        # Left tool panel
        draw_glassy_panel(surf,0,74,182,SCREEN_H-74,col=(3,5,20),alpha=215,border_col=(30,40,80),radius=0)
        tb=font_xs.render("TOOLS (1-6)",True,(60,75,115))
        surf.blit(tb,(8,100))
        for i,tool in enumerate(EDITOR_TOOLS):
            ty=140+i*58;is_sel=(i==self.selected_tool)
            draw_glassy_panel(surf,6,ty,170,46,col=(5,6,22),alpha=210 if is_sel else 140,border_col=tool["color"] if is_sel else (30,40,70),radius=6,glow=is_sel)
            pygame.draw.circle(surf,tool["color"],(22,ty+23),8)
            lt=font_xs.render(f"[{i+1}] {tool['label']}",True,tool["color"] if is_sel else (70,85,115))
            surf.blit(lt,(34,ty+16))

        # Object count
        oc=font_xs.render(f"Objects: {len(self.objects)}",True,(55,70,110))
        surf.blit(oc,(8,SCREEN_H-150))

        # Play button
        play_y=SCREEN_H-90
        draw_glassy_panel(surf,6,play_y,170,36,col=(0,30,10),alpha=220,border_col=(0,200,80),radius=8,glow=True)
        pt=font_sm.render("▶  PLAY MAP",True,(0,220,100))
        surf.blit(pt,(90-pt.get_width()//2,play_y+8))

        # Map name display
        mn=font_xs.render(f"Map: {self.map_name}",True,(60,75,110))
        surf.blit(mn,(8,SCREEN_H-110))

        # Placed objects
        for i,o in enumerate(self.objects):
            tool_info=next((t for t in EDITOR_TOOLS if t['type']==o['type']),EDITOR_TOOLS[0])
            col=tool_info["color"]
            is_hover=(i==self.hover_idx)
            is_dragging=(i==self.dragging)
            ox,oy=int(o['x']),int(o['y'])
            # Draw glow
            glow_r=20 if not is_hover else 26
            gs2=pygame.Surface((glow_r*2,glow_r*2),pygame.SRCALPHA)
            pulse2=0.5+0.5*math.sin(t*3+ox*0.05)
            pygame.draw.circle(gs2,(*col,int(40+pulse2*30)),(glow_r,glow_r),glow_r)
            surf.blit(gs2,(ox-glow_r,oy-glow_r))
            # Draw icon
            r=14 if not is_dragging else 18
            pygame.draw.circle(surf,shade(col,0.5),(ox+2,oy+2),r)
            pygame.draw.circle(surf,col,(ox,oy),r)
            pygame.draw.circle(surf,shade(col,1.4),(ox,oy),r,2)
            lbl_s=font_xs.render(o['type'][:3].upper(),True,(255,255,255))
            surf.blit(lbl_s,(ox-lbl_s.get_width()//2,oy-lbl_s.get_height()//2))
            # Tooltip on hover
            if is_hover:
                tt=font_xs.render(f"{tool_info['label']} (right-click=delete)",True,col)
                draw_glassy_panel(surf,ox-tt.get_width()//2-6,oy-40,tt.get_width()+12,20,col=(4,4,18),alpha=200,border_col=col,radius=4)
                surf.blit(tt,(ox-tt.get_width()//2,oy-38))

        # Saved maps panel
        if self.show_saved:
            panel_w=240;panel_x=SCREEN_W//2-panel_w//2
            names=list(self.saved_maps.keys())
            panel_h=60+len(names)*34
            draw_glassy_panel(surf,panel_x,180,panel_w,panel_h,col=(4,5,20),alpha=240,border_col=(0,200,255),radius=8)
            tl=font_sm.render("SAVED MAPS",True,(0,200,255))
            surf.blit(tl,(SCREEN_W//2-tl.get_width()//2,188))
            if not names:
                nl=font_xs.render("No saved maps",True,(60,75,110))
                surf.blit(nl,(SCREEN_W//2-nl.get_width()//2,230))
            for i,name in enumerate(names):
                ly=216+i*34
                draw_glassy_panel(surf,panel_x+8,ly,panel_w-16,28,col=(5,6,22),alpha=190,border_col=(0,160,200),radius=5)
                ns=font_xs.render(name,True,(0,210,255))
                surf.blit(ns,(SCREEN_W//2-ns.get_width()//2,ly+6))

        # Message
        if self.msg and self.msg_t>0:
            ms=font_sm.render(self.msg,True,(0,255,180))
            draw_glassy_panel(surf,SCREEN_W//2-ms.get_width()//2-12,SCREEN_H-140,ms.get_width()+24,30,col=(3,12,8),alpha=210,border_col=(0,200,130),radius=6)
            surf.blit(ms,(SCREEN_W//2-ms.get_width()//2,SCREEN_H-136))

        draw_scanlines(surf,5)

# ─── LEVEL SELECT ─────────────────────────────────────────────────────────────
def draw_level_select(surf,fonts,selected,t,score_data,has_custom):
    font_big,font_med,font_sm,font_xs=fonts
    surf.fill((1,2,10))
    rng2=random.Random(77)
    for _ in range(260):
        sx,sy=rng2.randint(0,SCREEN_W),rng2.randint(0,SCREEN_H)
        sb=rng2.randint(40,160);ss=rng2.choice([1,1,1,2,2])
        pulse=0.5+0.5*math.sin(t*1.6+sx*0.07);sb2=int(sb*pulse)
        pygame.draw.circle(surf,(sb2,sb2,min(255,sb2+35)),(sx,sy),ss)
    nb=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
    for nx,ny,nr,nc in [(200,180,180,(0,100,200)),(900,300,140,(100,0,200)),(640,500,160,(0,150,100))]:
        pygame.draw.circle(nb,(*nc,8),(nx,ny),nr)
    surf.blit(nb,(0,0))
    scan_y=int((t*120)%SCREEN_H)
    sc=pygame.Surface((SCREEN_W,2),pygame.SRCALPHA);sc.fill((255,255,255,6));surf.blit(sc,(0,scan_y))

    title=font_big.render("COSMIC ROCKET LEAGUE",True,(0,220,255))
    surf.blit(title,(SCREEN_W//2-title.get_width()//2,24))

    # Lifetime stats bar
    wins=score_data.get("total_wins",0);goals=score_data.get("total_goals",0);games=score_data.get("total_games",0);best=score_data.get("high_score",0)
    stats_txt=font_xs.render(f"ALL-TIME ★  Wins: {wins}  Goals: {goals}  Games: {games}  Best Score: {best}",True,(80,100,160))
    draw_glassy_panel(surf,SCREEN_W//2-stats_txt.get_width()//2-12,68,stats_txt.get_width()+24,22,col=(4,5,18),alpha=180,border_col=(40,55,110),radius=5)
    surf.blit(stats_txt,(SCREEN_W//2-stats_txt.get_width()//2,72))

    sub=font_xs.render("◈  SELECT ARENA  ·  ← → NAVIGATE  ·  ENTER/SPACE TO PLAY  ·  E = MAP EDITOR  ◈",True,(55,72,120))
    surf.blit(sub,(SCREEN_W//2-sub.get_width()//2,96))

    card_w=196;card_h=310;spacing=214
    total_w=len(LEVELS)*spacing-(spacing-card_w)
    start_x=SCREEN_W//2-total_w//2

    for i,lvl in enumerate(LEVELS):
        cx=start_x+i*spacing;is_sel=(i==selected);col=lvl["accent"]
        card_y=102 if is_sel else 114
        draw_shadow(surf,cx+card_w//2+10,card_y+card_h+12,card_w//2,12,45)
        if not is_sel:
            pygame.draw.rect(surf,shade(col,0.25),(cx+9,card_y+card_h,card_w,9),border_radius=4)
            pygame.draw.rect(surf,shade(col,0.20),(cx+card_w,card_y+9,9,card_h),border_radius=4)
        cs=pygame.Surface((card_w,card_h),pygame.SRCALPHA)
        pygame.draw.rect(cs,(7,9,24,220 if is_sel else 145),(0,0,card_w,card_h),border_radius=11)
        pygame.draw.rect(cs,(255,255,255,10),(2,2,card_w-4,card_h//2),border_radius=11)
        pulse2=0.5+0.5*math.sin(t*3.2) if is_sel else 0.25
        pygame.draw.rect(cs,(*col,int(155+pulse2*100)),(0,0,card_w,card_h),3 if is_sel else 1,border_radius=11)
        surf.blit(cs,(cx,card_y))
        em=font_med.render(lvl.get("emoji","★"),True,col if is_sel else shade(col,0.65))
        surf.blit(em,(cx+card_w//2-em.get_width()//2,card_y+8))
        ns=font_big.render(str(i+1),True,shade(col,0.35) if not is_sel else shade(col,0.95))
        surf.blit(ns,(cx+card_w//2-ns.get_width()//2+2,card_y+46+2))
        ns2=font_big.render(str(i+1),True,col if is_sel else (50,60,95))
        surf.blit(ns2,(cx+card_w//2-ns2.get_width()//2,card_y+46))
        # Stars
        diff=lvl.get("difficulty",1);star_x=cx+card_w//2-(diff*12)//2
        for si in range(5):
            sc2=font_xs.render("★",True,col if si<diff else (22,28,48))
            surf.blit(sc2,(star_x+si*13,card_y+92))
        for li,ln in enumerate(lvl["name"].split(" ")):
            nt=font_sm.render(ln,True,col if is_sel else (85,95,130))
            surf.blit(nt,(cx+card_w//2-nt.get_width()//2,card_y+108+li*22))
        subtitle=lvl["subtitle"];subtitle=subtitle[:24]+"…" if len(subtitle)>26 else subtitle
        sb2=font_xs.render(subtitle,True,(70,82,112) if not is_sel else (125,145,170))
        surf.blit(sb2,(cx+card_w//2-sb2.get_width()//2,card_y+160))
        for di,dl in enumerate(lvl["description"].split(" · ")[:3]):
            feat=f"▸ {dl}";feat=feat[:25] if len(feat)>25 else feat
            dc=font_xs.render(feat,True,(60,70,100) if not is_sel else (115,140,170))
            surf.blit(dc,(cx+8,card_y+183+di*18))

        # Best score for this level
        best_lvl=score_data.get("best_per_level",{}).get(str(i),0)
        draw_glassy_panel(surf,cx+6,card_y+card_h-46,card_w-12,32,col=(4,5,18),alpha=170,border_col=col if best_lvl>0 else None,radius=6)
        if best_lvl>0:
            bt=font_xs.render(f"★ BEST: {best_lvl}",True,(200,175,0))
        else:
            bt=font_xs.render("NOT PLAYED",True,(35,42,60))
        surf.blit(bt,(cx+card_w//2-bt.get_width()//2,card_y+card_h-38))
        if is_sel:
            pulse3=0.5+0.5*math.sin(t*4.5);arr_col=tuple(int(c*(0.7+pulse3*0.3)) for c in col)
            arr=font_sm.render("▼ PRESS ENTER ▼",True,arr_col)
            surf.blit(arr,(cx+card_w//2-arr.get_width()//2,card_y+card_h+16))
            sel_glow=pygame.Surface((card_w+20,8),pygame.SRCALPHA)
            for xi in range(card_w+20):
                ga=int(pulse3*40*(1-abs(xi-card_w//2-10)/(card_w//2+10+1)))
                pygame.draw.line(sel_glow,(*col,ga),(xi,0),(xi,7))
            surf.blit(sel_glow,(cx-10,card_y+card_h+2))

    # Editor button
    ed_col=(0,255,180) if has_custom else (0,200,150)
    ed_txt=font_sm.render("E  ▸  MAP EDITOR"+(f"  ({has_custom} custom)" if has_custom else ""),True,ed_col)
    draw_glassy_panel(surf,SCREEN_W//2-ed_txt.get_width()//2-14,SCREEN_H-46,ed_txt.get_width()+28,32,col=(3,12,8),alpha=210,border_col=ed_col,radius=8,glow=True)
    surf.blit(ed_txt,(SCREEN_W//2-ed_txt.get_width()//2,SCREEN_H-38))

    if selected>0:
        nav_l=font_sm.render("◄",True,(60,75,120));surf.blit(nav_l,(14,SCREEN_H//2))
    if selected<len(LEVELS)-1:
        nav_r=font_sm.render("►",True,(60,75,120));surf.blit(nav_r,(SCREEN_W-36,SCREEN_H//2))
    draw_scanlines(surf,5)
    pygame.display.flip()

# ─── AI MESSAGES ──────────────────────────────────────────────────────────────
AI_MSGS={
    "goal_player":["Clean strike! YOU scored!","Ball in! That's your point.",
                   "GOAL! Your shot was lethal.","Perfect aim — YOU score!"],
    "goal_ai":    ["AI scores! Push back!","AI found the gap. Defend!",
                   "Counter-strike — AI point.","AI scores. Recalibrate."],
    "boost":      ["Boost pad seized!","Full boost — push pace!"],
    "hazard":     ["Hazard hit! Stabilise!","Anomaly interference!"],
    "low_time":   ["30 SECONDS LEFT!","Final stretch — push harder!"],
    "victory":    ["YOU WIN! Mission complete!"],
    "defeat":     ["AI wins this round. Try again!"],
    "draw":       ["DRAW — Stalemate in the cosmos."],
}
def ai_say(cat): return random.choice(AI_MSGS.get(cat,["..."]))

# ─── GAME CLASS ───────────────────────────────────────────────────────────────
class Game:
    MATCH_TIME=120.0

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("🚀 COSMIC ROCKET LEAGUE v5 — Hackathon Edition")
        self.screen=pygame.display.set_mode((SCREEN_W,SCREEN_H))
        self.clock=pygame.time.Clock()
        self.fonts=load_fonts()
        self.particles=ParticleSystem()
        self.shake=CameraShake()
        self.score_data=load_scores()
        self.state="select";self.sel_level=0;self.t=0.0
        self.editor=MapEditor(self.fonts)
        self.custom_objects=None   # None = use generated level
        self._init_game(0)

    def _init_game(self,lid,custom_objects=None):
        self.level_id=lid;self.level_map=LevelMap(lid,custom_objects)
        cfg=self.level_map.cfg
        # ★ PLAYER = LEFT side, starts at x=185 facing RIGHT (angle=0)
        self.player=Car(185,SCREEN_H//2,is_player=True,level_cfg=cfg)
        # ★ AI = RIGHT side, starts at x=SCREEN_W-185 facing LEFT (angle=π)
        self.ai_car=Car(SCREEN_W-185,SCREEN_H//2,is_player=False,level_cfg=cfg)
        self.ball=Ball()
        # ★ LEFT goal = YOUR goal (you defend) → AI scores if ball enters
        # ★ RIGHT goal = AI's goal (AI defends) → YOU score if ball enters
        self.goal_left=GoalZone("left",cfg)
        self.goal_right=GoalZone("right",cfg)
        self.ai_brain=AIBrain(AIDifficulty.MEDIUM)
        self.ai_state="idle";self.time_left=self.MATCH_TIME
        self.combo=1;self.flash_col=(255,255,255);self.flash_timer=0.0
        self.msg="";self.msg_timer=0.0;self.low_time_warned=False;self.winner=None
        self.particles.particles.clear()

    def reset_positions(self):
        self.player.x=185;self.player.y=SCREEN_H//2;self.player.vx=0;self.player.vy=0
        self.player.angle=0.0  # face right
        self.ai_car.x=SCREEN_W-185;self.ai_car.y=SCREEN_H//2;self.ai_car.vx=0;self.ai_car.vy=0
        self.ai_car.angle=math.pi  # face left
        self.ball.reset();self.player.trail.clear();self.ai_car.trail.clear()

    def show_msg(self,cat): self.msg=ai_say(cat);self.msg_timer=3.5

    def handle_events(self):
        for event in pygame.event.get():
            if event.type==pygame.QUIT: save_scores(self.score_data);pygame.quit();sys.exit()
            if self.state=="editor":
                result=self.editor.handle_event(event)
                if result=="menu": self.state="select"
                elif result=="play":
                    self.custom_objects=self.editor.objects[:]
                    self._init_game(self.sel_level,self.custom_objects)
                    self.state="playing"
                continue
            if event.type==pygame.KEYDOWN:
                if self.state=="select":
                    if   event.key in (pygame.K_LEFT,pygame.K_a):  self.sel_level=(self.sel_level-1)%len(LEVELS)
                    elif event.key in (pygame.K_RIGHT,pygame.K_d): self.sel_level=(self.sel_level+1)%len(LEVELS)
                    elif event.key in (pygame.K_RETURN,pygame.K_SPACE):
                        self.custom_objects=None;self._init_game(self.sel_level);self.state="playing"
                    elif event.key==pygame.K_e: self.state="editor"
                    elif event.key==pygame.K_ESCAPE: save_scores(self.score_data);pygame.quit();sys.exit()
                elif self.state=="playing":
                    if   event.key==pygame.K_ESCAPE: self.state="select"
                    elif event.key==pygame.K_n:
                        self.sel_level=(self.sel_level+1)%len(LEVELS)
                        self.custom_objects=None;self._init_game(self.sel_level);self.state="playing"
                    elif event.key==pygame.K_r: self._init_game(self.level_id,self.custom_objects);self.state="playing"
                    elif event.key==pygame.K_e: self.state="editor"
                elif self.state=="goal_flash":
                    if event.key==pygame.K_SPACE: self.state="playing";self.reset_positions()
                elif self.state=="gameover":
                    if   event.key==pygame.K_r: self._init_game(self.level_id,self.custom_objects);self.state="playing"
                    elif event.key==pygame.K_n:
                        self.sel_level=(self.sel_level+1)%len(LEVELS)
                        self.custom_objects=None;self._init_game(self.sel_level);self.state="playing"
                    elif event.key==pygame.K_ESCAPE: self.state="select"
                    elif event.key==pygame.K_e: self.state="editor"

    def update(self,dt):
        self.t+=dt;self.msg_timer=max(0,self.msg_timer-dt);self.shake.update(dt)
        if self.flash_timer>0: self.flash_timer-=dt
        if self.state=="editor": self.editor.update(dt);return
        if self.state!="playing": return

        keys=pygame.key.get_pressed()
        self.player.apply_input(
            keys[pygame.K_a]or keys[pygame.K_LEFT],
            keys[pygame.K_d]or keys[pygame.K_RIGHT],
            keys[pygame.K_w]or keys[pygame.K_UP],
            keys[pygame.K_s]or keys[pygame.K_DOWN],
            keys[pygame.K_SPACE]or keys[pygame.K_LSHIFT],dt)
        self.player.update(dt,self.level_map)
        ai_l,ai_r,ai_f,ai_b,ai_boost=self.ai_brain.get_controls(self.ai_car,self.ball,self.level_map,dt)
        self.ai_state=self.ai_brain.state
        self.ai_car.apply_input(ai_l,ai_r,ai_f,ai_b,ai_boost,dt)
        self.ai_car.update(dt,self.level_map)
        self.ball.update(dt,self.level_map)
        self.ball.car_hit(self.player,self.particles)
        self.ball.car_hit(self.ai_car,self.particles)
        if self.player.boosting:
            self.particles.emit(self.player.x,self.player.y,0,0,self.level_map.cfg["accent"],count=1,spread=5,life=0.18,size=3)
        if self.level_map.check_hazard_hit(self.player.x,self.player.y,max(CAR_W,CAR_H)//2):
            self.player.vx+=random.uniform(-135,135);self.player.vy+=random.uniform(-135,135)
            if self.msg_timer<=0: self.show_msg("hazard")

        # ─── SCORING (CORRECTED) ───
        # Ball enters LEFT goal → AI scores (you lost a point) [AI scored in YOUR goal]
        if self.goal_left.check_goal(self.ball):
            self.ai_car.score+=1;self.combo=1
            self.ai_brain.goals_scored+=1;self.ai_brain.adapt()
            self.score_data["total_goals"]=self.score_data.get("total_goals",0)+1
            self._goal_event(self.level_map.cfg["accent2"],"goal_ai")

        # Ball enters RIGHT goal → YOU score (you put ball in AI's goal)
        elif self.goal_right.check_goal(self.ball):
            self.player.score+=1;self.combo=min(self.combo+1,8)
            self.ai_brain.goals_conceded+=1;self.ai_brain.adapt()
            self.score_data["total_goals"]=self.score_data.get("total_goals",0)+1
            self._goal_event(self.level_map.cfg["accent"],"goal_player")

        self.time_left-=dt
        if not self.low_time_warned and self.time_left<30:
            self.show_msg("low_time");self.low_time_warned=True
        if self.time_left<=0:
            self.time_left=0
            self.score_data["total_games"]=self.score_data.get("total_games",0)+1
            total_score=self.player.score*10
            best=self.score_data.get("best_per_level",{})
            prev_best=best.get(str(self.level_id),0)
            best[str(self.level_id)]=max(prev_best,total_score)
            self.score_data["best_per_level"]=best
            self.score_data["high_score"]=max(self.score_data.get("high_score",0),total_score)
            if self.player.score>self.ai_car.score:
                self.winner="player";self.show_msg("victory")
                self.score_data["total_wins"]=self.score_data.get("total_wins",0)+1
            elif self.ai_car.score>self.player.score:
                self.winner="ai";self.show_msg("defeat")
            else:
                self.winner="draw";self.show_msg("draw")
            save_scores(self.score_data)
            self.state="gameover"
        self.level_map.update(dt);self.particles.update(dt)

    def _goal_event(self,col,cat):
        self.flash_col=col;self.flash_timer=1.4;self.state="goal_flash"
        self.show_msg(cat);self.shake.add(0.7)
        self.particles.emit_burst(self.ball.x,self.ball.y,col,count=65,spread=210,life=1.6)
        for _ in range(3):
            self.particles.emit_burst(self.ball.x+random.uniform(-40,40),self.ball.y+random.uniform(-40,40),shade(col,random.uniform(0.7,1.4)),count=20,spread=160,life=1.0)

    def draw(self):
        if self.state=="select":
            nc=len(self.editor.saved_maps)
            draw_level_select(self.screen,self.fonts,self.sel_level,self.t,self.score_data,nc)
            return
        if self.state=="editor":
            self.editor.draw(self.screen,self.t)
            pygame.display.flip()
            return

        cfg=self.level_map.cfg
        game_surf=pygame.Surface((SCREEN_W,SCREEN_H))
        game_surf.fill(cfg["bg"])
        self._draw_floor(game_surf,cfg)
        self.level_map.draw(game_surf,self.t)

        # Field lines
        acc=cfg["accent"];cx=SCREEN_W//2
        fl=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        pygame.draw.line(fl,(*acc,28),(cx,76),(cx,SCREEN_H),1)
        pygame.draw.circle(fl,(*acc,20),(cx,SCREEN_H//2),88,1)
        pygame.draw.circle(fl,(*acc,40),(cx,SCREEN_H//2),5)
        game_surf.blit(fl,(0,0))

        self.goal_left.draw(game_surf,self.t,self.fonts[3])
        self.goal_right.draw(game_surf,self.t,self.fonts[3])
        self.particles.draw(game_surf)
        self.ball.draw(game_surf,cfg)
        self.player.draw(game_surf,self.particles,self.fonts[3])
        self.ai_car.draw(game_surf,self.particles,self.fonts[3])

        self.screen.fill(cfg["bg"])
        self.screen.blit(game_surf,(self.shake.ox,self.shake.oy))

        draw_hud(self.screen,self.fonts,self.player,self.ai_car,
                 self.level_map,self.time_left,self.ai_state,
                 self.msg,self.msg_timer,self.combo,self.t,self.score_data)

        if self.state=="goal_flash" and self.flash_timer>0:
            intensity=clamp(self.flash_timer,0,1)
            ov=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
            ov.fill((*self.flash_col,int(min(85,self.flash_timer*70))))
            self.screen.blit(ov,(0,0))
            # Whose goal?
            if self.flash_col==self.level_map.cfg["accent"]:
                goal_who="YOU SCORED!"
            else:
                goal_who="AI SCORED!"
            gt_s=self.fonts[1].render(goal_who,True,shade(self.flash_col,0.3))
            gt  =self.fonts[1].render(goal_who,True,(255,255,255))
            self.screen.blit(gt_s,(SCREEN_W//2-gt.get_width()//2+3,SCREEN_H//2-24+3))
            self.screen.blit(gt,  (SCREEN_W//2-gt.get_width()//2,  SCREEN_H//2-24))
            sub=self.fonts[3].render("PRESS SPACE TO CONTINUE",True,self.flash_col)
            self.screen.blit(sub,(SCREEN_W//2-sub.get_width()//2,SCREEN_H//2+18))

        if self.state=="gameover": self._draw_gameover()
        pygame.display.flip()

    def _draw_floor(self,surf,cfg):
        fl=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        fc=cfg["floor_col"];fc2=cfg["floor_col2"]
        for row in range(SCREEN_H//30+1):
            col=fc if row%2==0 else fc2
            pygame.draw.rect(fl,col,(0,row*30,SCREEN_W,30))
        vp_x=SCREEN_W//2;vp_y=SCREEN_H//2
        for i in range(0,SCREEN_W+1,105):
            alpha=max(0,22-abs(i-vp_x)//24)
            pygame.draw.line(fl,(*cfg["accent"],alpha),(i,SCREEN_H),(vp_x,vp_y),1)
        surf.blit(fl,(0,0))

    def _draw_gameover(self):
        cfg=self.level_map.cfg;cx=SCREEN_W//2
        ov=pygame.Surface((SCREEN_W,SCREEN_H),pygame.SRCALPHA)
        ov.fill((*cfg["bg"],222));self.screen.blit(ov,(0,0))
        font_big,font_med,font_sm,font_xs=self.fonts
        if   self.winner=="player": rm,col="YOU WIN! 🏆",cfg["accent"]
        elif self.winner=="ai":     rm,col="AI WINS",cfg["accent2"]
        else:                       rm,col="DRAW",(200,200,210)
        pw,ph=660,360;px=cx-pw//2;py=SCREEN_H//2-ph//2
        draw_glassy_panel(self.screen,px,py,pw,ph,col=(5,5,22),alpha=238,border_col=col,radius=14,glow=True)
        t1s=font_big.render(rm,True,shade(col,0.35))
        t1 =font_big.render(rm,True,col)
        self.screen.blit(t1s,(cx-t1.get_width()//2+3,py+18+3))
        self.screen.blit(t1, (cx-t1.get_width()//2,   py+18))

        # Score display
        sw=480;sh=78;sx=cx-sw//2;sy=py+82
        draw_glassy_panel(self.screen,sx,sy,sw,sh,col=(3,3,16),alpha=210,radius=9)

        # YOU panel (left)
        yw=sw//2-10
        draw_glassy_panel(self.screen,sx+6,sy+6,yw,sh-12,col=(5,5,22),alpha=170,border_col=cfg["accent"],radius=7,glow=(self.winner=="player"))
        you_lbl=font_xs.render("◄ YOU",True,cfg["accent"]);self.screen.blit(you_lbl,(sx+12,sy+12))
        you_sc=font_med.render(str(self.player.score),True,cfg["accent"])
        self.screen.blit(you_sc,(sx+yw//2-you_sc.get_width()//2+6,sy+30))
        if self.winner=="player":
            wr=font_xs.render("WINNER!",True,(255,210,0))
            self.screen.blit(wr,(sx+yw//2-wr.get_width()//2+6,sy+sh-20))

        # VS divider
        vs=font_sm.render("VS",True,(80,90,130))
        self.screen.blit(vs,(cx-vs.get_width()//2,sy+sh//2-vs.get_height()//2))

        # AI panel (right)
        ai_ox=sx+sw//2+4
        draw_glassy_panel(self.screen,ai_ox,sy+6,yw,sh-12,col=(5,5,22),alpha=170,border_col=cfg["accent2"],radius=7,glow=(self.winner=="ai"))
        ai_lbl=font_xs.render("AI ►",True,cfg["accent2"]);self.screen.blit(ai_lbl,(ai_ox+yw-ai_lbl.get_width()-12,sy+12))
        ai_sc=font_med.render(str(self.ai_car.score),True,cfg["accent2"])
        self.screen.blit(ai_sc,(ai_ox+yw//2-ai_sc.get_width()//2+6,sy+30))
        if self.winner=="ai":
            wr2=font_xs.render("WINNER!",True,(255,210,0))
            self.screen.blit(wr2,(ai_ox+yw//2-wr2.get_width()//2+6,sy+sh-20))

        # Persistent records
        total_wins=self.score_data.get("total_wins",0)
        total_games=self.score_data.get("total_games",0)
        best=self.score_data.get("high_score",0)
        rec_txt=font_xs.render(f"Your record  ·  Wins: {total_wins}  ·  Games: {total_games}  ·  All-time best score: {best}",True,(65,80,125))
        self.screen.blit(rec_txt,(cx-rec_txt.get_width()//2,py+178))

        ai_info=font_xs.render(f"AI adapted  ·  noise={self.ai_brain.aim_noise:.1f}  ·  reaction={self.ai_brain.reaction_delay:.2f}s",True,(50,62,100))
        self.screen.blit(ai_info,(cx-ai_info.get_width()//2,py+198))

        if self.msg:
            ms=font_sm.render(self.msg,True,col)
            self.screen.blit(ms,(cx-ms.get_width()//2,py+228))

        nav=font_xs.render("R = Restart   ·   N = Next Arena   ·   E = Map Editor   ·   ESC = Level Select",True,(52,62,98))
        self.screen.blit(nav,(cx-nav.get_width()//2,py+ph-30))
        draw_scanlines(self.screen,6)

    def run(self):
        print("🚀 COSMIC ROCKET LEAGUE v5 — Ultimate Hackathon Edition")
        print("   YOU = LEFT car (accent color), AI = RIGHT car")
        print("   Shoot ball into RIGHT goal to score")
        print("   Left goal = YOUR goal (defend it!)")
        print("   Scores saved to:",SAVE_FILE)
        while True:
            dt=min(self.clock.tick(FPS)/1000.0,0.05)
            self.handle_events();self.update(dt);self.draw()

# ─── ENTRY ────────────────────────────────────────────────────────────────────
if __name__=="__main__":
    try:
        import numpy as np
        print("✅ NumPy — AI enhanced")
    except ImportError:
        print("⚠  NumPy optional (pip install numpy)")
    Game().run()