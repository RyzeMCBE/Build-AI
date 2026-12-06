"""Bounded, deterministic HCF spawn generation without external services."""
from geometry import roof as build_roof, tree, station, feature, ornament
import hashlib
import json
import random
from dataclasses import dataclass
from math import cos, sin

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
    "minecraft:bookshelf", "minecraft:smithing_table", "minecraft:enchanting_table",
    "minecraft:cauldron", "minecraft:glass", "minecraft:water[level=0]",
    *[f"minecraft:spruce_stairs[facing={d},half=bottom,shape=straight,waterlogged=false]" for d in ("north","south","east","west")],
    *[f"minecraft:stone_brick_slab[type={half},waterlogged=false]" for half in ("bottom","top")],
    "minecraft:spruce_fence[east=true,north=false,south=false,west=true,waterlogged=false]",
    "minecraft:stone_brick_wall[east=low,north=none,south=none,up=true,west=low,waterlogged=false]",
    *[f"minecraft:spruce_stairs[facing={d},half=top,shape=straight,waterlogged=false]" for d in ("north","south","east","west")],
    "minecraft:spruce_fence[east=false,north=true,south=true,west=false,waterlogged=false]",
    "minecraft:stone_brick_wall[east=none,north=low,south=low,up=true,west=none,waterlogged=false]",
    "minecraft:cracked_stone_bricks", "minecraft:polished_blackstone_bricks", "minecraft:bricks",
    "minecraft:moss_block", "minecraft:cut_sandstone", "minecraft:dark_prismarine",
    "minecraft:anvil[facing=north]",
    "minecraft:brewing_stand[has_bottle_0=false,has_bottle_1=false,has_bottle_2=false]",
    "minecraft:ladder[facing=east,waterlogged=false]",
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
    layout: str = "hcf"

    def __post_init__(self):
        if type(self.size) is not int or not 64 <= self.size <= 200:
            raise ValueError("size: 64..200")
        if type(self.height) is not int or not 20 <= self.height <= 64:
            raise ValueError("height: 20..64")
        if self.layout not in ("hcf","general"): raise ValueError("unknown layout")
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
    if spec.layout=="general":
        # One landscaped compound with an entrance facing the garden.
        r=n//6
        if spec.roads: box(c-2,0,c,c+2,0,n-1,path)
        if spec.castle: feature(v,(c-r,0,c-r),(c+r,min(h-1,r+3),c+r),stone,"hall")
        if spec.walls:
            v.hollow(c-r-4,1,c-r-4,c+r+4,3,c+r+4,stone)
            box(c-2,1,c+r+4,c+2,3,c+r+4,0)
        if spec.trees:
            for a in (n//6,n-1-n//6):
                for z in range(10,n-8,max(10,n//6)):
                    tree(v,(a-3,1,z-3),(a+3,rng.randint(7,11),z+3),14)
        return {"zones":{},"size":[n,h,n],"palette":PALETTE,"blocks":v.blocks,
                "non_air":len(v.blocks)-v.blocks.count(0)}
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
                box(a,3,b,a+1,5,b,23)
                box(b,3,a,b,5,a+1,23)
        for a in range(c-r+2,c+r-1,5):
            if abs(a-c)<=gap+1: continue
            for side in (-1,1):
                b=c+side*(r+1)
                box(a,1,b,a,hall_h-1,b,18)
                box(b,1,a,b,hall_h-1,a,18)
                outer=b+side
                box(a,1,outer,a,2,outer,stone)
                box(outer,1,a,outer,2,a,stone)
                inner=c+side*(r-2)
                box(a,1,inner,a,2,inner,19)
                box(inner,1,a,inner,1,a,29)
        for a in (c-r,c+r):
            for b in (c-r,c+r):
                box(a,1,b,a,hall_h,b,wood)
        for a in (c-r,c+r):
            box(c-r,hall_h,a,c+r,hall_h,a,wood)
            box(a,hall_h,c-r,a,hall_h,c+r,wood)
        build_roof(v,(c-r-1,hall_h+1,c-r-1),(c+r+1,min(h-1,hall_h+7),c+r+1),roof,"pyramid")
        for sx in (-1,1):
            for sz in (-1,1):
                x,z=c+sx*(r-3),c+sz*(r-3)
                box(x-1,1,z,x+1,2,z,19)
                box(x,3,z,x,3,z,15)
    if spec.walls:
        for a in (margin,end):
            for lo,hi in ((margin,c-gap-1),(c+gap+1,end)):
                box(lo,1,a,hi,wall_h,a,stone)
                box(a,1,lo,a,wall_h,hi,stone)
                for k in range(lo,hi+1,2):
                    box(k,wall_h+1,a,k,wall_h+1,a,roof)
                    box(a,wall_h+1,k,a,wall_h+1,k,roof)
        for edge in (margin,end):
            for k in (-gap-1,gap+1):
                box(c+k,1,edge,c+k,wall_h+2,edge,18)
                box(edge,1,c+k,edge,wall_h+2,c+k,18)
            box(c-gap-1,wall_h,edge,c+gap+1,wall_h,edge,stone)
            box(edge,wall_h,c-gap-1,edge,wall_h,c+gap+1,stone)
            box(c,wall_h+1,edge,c,wall_h+1,edge,15)
            box(edge,wall_h+1,c,edge,wall_h+1,c,15)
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
                door_z=z+t if z<c else z
                box(x+t//2,1,door_z,x+t//2,3,door_z,0)
                box(x+1,1,z+1,x+1,top,z+1,47)
                box(x,top+2,z,x,top+2,z,15)
    # Four accessible market/crate pavilions in the quadrants.
    q=n//4
    p=max(3,n//27)
    zones = {}
    if spec.crates:
        # Six sites beside the cardinal roads, leaving the axial sightlines open.
        for (x,z),kind in zip([(q,q),(n-1-q,q),(q,n-1-q),(n-1-q,n-1-q),
                               (q,c-gap-p-2),(n-1-q,c+gap+p+2)],
                              ("crates","npcs","shop","repair","enchant","potions")):
            zones[kind]=station(v,(x-p,0,z-p),(x+p,8,z+p),roof,kind)
            if spec.roads:
                box(x-1,0,min(z,c),x+1,0,max(z,c),path)
    if spec.trees:
        # Vary elevation only on unused grass. Paths and working floors retain their grading.
        phase=(spec.seed%997)/97
        garden_margin=max(8,n//12)
        for z in range(5,n-5):
            for x in range(5,n-5):
                if v.blocks[z*n+x]!=4 or min(abs(x-c),abs(z-c))<=gap+3: continue
                if max(abs(x-c),abs(z-c))<=r+4: continue
                if min(x,z,n-1-x,n-1-z)>garden_margin*2: continue
                if spec.walls and min(x,n-1-x)<10 and min(z,n-1-z)<10: continue
                elevation=round(1.4+1.3*sin(x*.15+phase)+1.2*cos(z*.12-phase)+.6*sin((x+z)*.21))
                if elevation<=0: continue
                for y in range(1,elevation+1):
                    v.blocks[(y*n+z)*n+x]=17 if y<elevation else 4
        for sx in (-1,1):
            for sz in (-1,1):
                # Raised garden terraces inside the perimeter, away from halls and axial paths.
                x,z=c+sx*(c-11),c+sz*(n//4)
                rad=max(2,n//32)
                ornament(v,(x-rad,1,z-rad),(x+rad,2+rad//2,z+rad),4,"hill")
                if n>=96:
                    feature(v,(x-3,1,z-3),(x+3,4,z+3),8,"fountain" if sx==sz else "pond")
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
                    if any(abs(x-(points[0][0]+p-2))<=p+4 and
                           (min(points[0][2],c)-3<=z<=max(points[0][2],c)+3)
                           for points in zones.values()):
                        continue
                    y=1
                    while y<7 and v.blocks[(y*n+z)*n+x]: y+=1
                    radius=rng.randint(2,3)
                    tree(v,(x-radius,y,z-radius),(x+radius,y+rng.randint(5,9),z+radius),14)
    scene={"zones":zones,"size":[n,h,n],"palette":PALETTE,"blocks":v.blocks,
           "non_air":len(v.blocks)-v.blocks.count(0)}
    return scene

def revision(scene):
    header=json.dumps([scene["size"],scene["palette"]],separators=(",",":")).encode()
    return hashlib.sha256(header+bytes(scene["blocks"])).hexdigest()
