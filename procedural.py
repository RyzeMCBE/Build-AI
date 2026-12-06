"""Bounded, deterministic HCF spawn generation without external services."""
import hashlib
import json
import random
from dataclasses import dataclass, asdict

PALETTE = [
    "minecraft:air", "minecraft:stone_bricks", "minecraft:cobblestone",
    "minecraft:spruce_planks", "minecraft:grass_block[snowy=false]",
    "minecraft:gold_block", "minecraft:dark_oak_planks", "minecraft:oak_planks",
    "minecraft:polished_andesite", "minecraft:deepslate_bricks",
    "minecraft:crimson_planks", "minecraft:quartz_block",
    "minecraft:red_terracotta", "minecraft:oak_log[axis=y]",
    "minecraft:oak_leaves[persistent=true,distance=1,waterlogged=false]",
    "minecraft:glowstone", "minecraft:mossy_stone_bricks",
    "minecraft:stone", "minecraft:chiseled_stone_bricks",
]
THEMES = {
    "nordic": (1, 3, 6, 8), "medieval": (1, 7, 6, 2),
    "oriental": (11, 12, 6, 8), "dark": (9, 10, 9, 8),
}

@dataclass(frozen=True)
class Spec:
    size: int = 150
    height: int = 40
    theme: str = "nordic"
    seed: int = 42
    castle: bool = True
    walls: bool = True
    roads: bool = True
    crates: bool = True
    trees: bool = True

    def __post_init__(self):
        if type(self.size) is not int or not 64 <= self.size <= 200:
            raise ValueError("size: 64..200")
        if type(self.height) is not int or not 20 <= self.height <= 64:
            raise ValueError("height: 20..64")
        if self.theme not in THEMES:
            raise ValueError("unknown theme")
        if type(self.seed) is not int or not 0 <= self.seed <= 2147483647:
            raise ValueError("seed: 0..2147483647")
        if any(type(getattr(self,k)) is not bool for k in ("castle","walls","roads","crates","trees")):
            raise ValueError("feature flags must be boolean")

class Volume:
    def __init__(self, n, h):
        self.n, self.h = n, h
        self.blocks = bytearray(n*n*h)

    def box(self, x1,y1,z1,x2,y2,z2,b):
        n,h = self.n,self.h
        if not (0 <= x1 <= x2 < n and 0 <= z1 <= z2 < n and 0 <= y1 <= y2 < h):
            raise ValueError("shape outside volume")
        row=bytes([b])*(x2-x1+1)
        for y in range(y1,y2+1):
            for z in range(z1,z2+1):
                i=(y*n+z)*n+x1
                self.blocks[i:i+len(row)] = row

    def hollow(self,x1,y1,z1,x2,y2,z2,b):
        self.box(x1,y1,z1,x2,y2,z1,b)
        self.box(x1,y1,z2,x2,y2,z2,b)
        self.box(x1,y1,z1,x1,y2,z2,b)
        self.box(x2,y1,z1,x2,y2,z2,b)

def generate(spec: Spec):
    n,h=spec.size,spec.height
    v=Volume(n,h)
    box=v.box
    stone,wood,roof,path=THEMES[spec.theme]
    rng=random.Random(spec.seed)
    c=n//2
    gap=max(3,n//32)
    wall_h=min(h//4, max(5,n//16))
    margin=2
    end=n-3
    box(0,0,0,n-1,0,n-1,4)
    if spec.roads:
        box(c-gap,0,0,c+gap,0,n-1,path)
        box(0,0,c-gap,n-1,0,c+gap,path)
        for a in range(3,n-3,7):
            if abs(a-c)>gap+2:
                for b in (c-gap-1,c+gap+1):
                    box(a,0,b,a,0,b,15)
                    box(b,0,a,b,0,a,15)
    # Open plaza and roofed hall, traversable on four sides.
    r=max(8,n//7)
    box(c-r-2,0,c-r-2,c+r+2,0,c+r+2,stone)
    if spec.castle:
        hall_h=min(h-9,max(8,n//9))
        v.hollow(c-r,1,c-r,c+r,hall_h,c+r,stone)
        for a in (c-r,c+r):
            box(c-gap,1,a,c+gap,4,a,0)
            box(a,1,c-gap,a,4,c+gap,0)
        # Recessed window openings, columns and timber bands.
        for a in range(c-r+3,c+r-2,5):
            if abs(a-c)<=gap+1:
                continue
            for b in (c-r,c+r):
                box(a,3,b,a+1,5,b,0)
                box(b,3,a,b,5,a+1,0)
        for a in (c-r,c+r):
            for b in (c-r,c+r):
                box(a,1,b,a,hall_h,b,wood)
        for a in (c-r,c+r):
            box(c-r,hall_h,a,c+r,hall_h,a,wood)
            box(a,hall_h,c-r,a,hall_h,c+r,wood)
        # Stepped hollow roof; each ring is one block high.
        for k in range(min(7,h-hall_h-1)):
            rr=r+1-k
            y=hall_h+1+k
            v.hollow(c-rr,y,c-rr,c+rr,y,c+rr,roof)
            if k==min(7,h-hall_h-1)-1:
                box(c-rr,y,c-rr,c+rr,y,c+rr,roof)
    if spec.walls:
        for a in (margin,end):
            for lo,hi in ((margin,c-gap-1),(c+gap+1,end)):
                box(lo,1,a,hi,wall_h,a,stone)
                box(a,1,lo,a,wall_h,hi,stone)
                for k in range(lo,hi+1,2):
                    box(k,wall_h+1,a,k,wall_h+1,a,roof)
                    box(a,wall_h+1,k,a,wall_h+1,k,roof)
        t=min(5,max(3,n//25))
        top=min(h-4,wall_h+5)
        for x in (margin,end-t):
            for z in (margin,end-t):
                v.hollow(x,1,z,x+t,top,z+t,stone)
                box(x,top,z,x+t,top,z+t,wood)
                for dx in range(t+1):
                    if dx%2==0:
                        for dz in (0,t):
                            box(x+dx,top+1,z+dz,x+dx,top+1,z+dz,stone)
                            box(x+dz,top+1,z+dx,x+dz,top+1,z+dx,stone)
                box(x+t//2,top+2,z+t//2,x+t//2,top+2,z+t//2,15)
    # Four accessible market/crate pavilions in the quadrants.
    q=n//4
    p=max(3,n//27)
    if spec.crates:
        for x in (q,n-1-q):
            for z in (q,n-1-q):
                box(x-p,0,z-p,x+p,0,z+p,path)
                for dx in (-p,p):
                    for dz in (-p,p):
                        box(x+dx,1,z+dz,x+dx,5,z+dz,wood)
                for k in range(3):
                    rr=p+1-k
                    box(x-rr,6+k,z-rr,x+rr,6+k,z+rr,roof)
                box(x,1,z,x,1,z,5)
    if spec.trees:
        for sx in (-1,1):
            for sz in (-1,1):
                for _ in range(max(2,n//35)):
                    dx=rng.randint(r+5,c-7)
                    dz=rng.randint(r+5,c-7)
                    x,z=c+sx*dx,c+sz*dz
                    # Avoid corner towers, walls and pavilion footprints.
                    if spec.walls and (min(x,n-1-x)<10 and min(z,n-1-z)<10):
                        continue
                    if spec.crates and any(abs(x-a)<=p+4 and abs(z-b)<=p+4 for a in (q,n-1-q) for b in (q,n-1-q)):
                        continue
                    box(x,1,z,x,4,z,13)
                    box(x-2,4,z-2,x+2,5,z+2,14)
                    box(x-1,6,z-1,x+1,6,z+1,14)
                    box(x,4,z,x,4,z,13)
    scene={"size":[n,h,n],"palette":PALETTE,"blocks":v.blocks,
           "non_air":len(v.blocks)-v.blocks.count(0)}
    return scene

def revision(scene):
    header=json.dumps([scene["size"],scene["palette"]],separators=(",",":")).encode()
    return hashlib.sha256(header+bytes(scene["blocks"])).hexdigest()
