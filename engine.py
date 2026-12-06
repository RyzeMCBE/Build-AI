"""Deterministic demo voxel scene and minimal Sponge v2 encoder."""
import gzip
import struct

PALETTE = ["minecraft:air", "minecraft:stone_bricks", "minecraft:cobblestone",
           "minecraft:spruce_planks", "minecraft:grass_block[snowy=false]",
           "minecraft:gold_block"]

def demo():
    w, h, d = 25, 13, 25
    voxels = [0] * (w*h*d)

    def put(x,y,z,b):
        voxels[(y*d+z)*w+x] = b

    def fill(x1,y1,z1,x2,y2,z2,b):
        for y in range(y1,y2+1):
            for z in range(z1,z2+1):
                for x in range(x1,x2+1):
                    put(x,y,z,b)

    fill(0,0,0,24,0,24,4)
    fill(10,0,0,14,0,24,2)
    fill(0,0,10,24,0,14,2)
    for x in range(2,23):
        for z in (2,22):
            if not 10 <= x <= 14:
                fill(x,1,z,x,4,z,1)
                if x % 2 == 0: put(x,5,z,2)
    for z in range(2,23):
        for x in (2,22):
            if not 10 <= z <= 14:
                fill(x,1,z,x,4,z,1)
                if z % 2 == 0: put(x,5,z,2)
    for x in (2,20):
        for z in (2,20):
            fill(x,1,z,x+2,7,z+2,1)
            fill(x,8,z,x+2,8,z+2,3)
            put(x+1,9,z+1,5)
    fill(8,0,8,16,0,16,1)
    for x in (8,16):
        for z in (8,16):
            fill(x,1,z,x,7,z,1)
    for level in range(5):
        fill(7+level,8+level,7+level,17-level,8+level,17-level,3)
    return {"size":[w,h,d], "palette":PALETTE, "blocks":voxels,
            "non_air":sum(v != 0 for v in voxels)}

def sponge_v2(scene):
    """Big-endian NBT, GZIP; indexing x + z*width + y*width*length."""
    def string(s):
        b=s.encode("utf-8")
        return struct.pack(">H",len(b))+b
    def tag(t,n,p):
        return bytes([t])+string(n)+p
    def integer(n,v):
        return tag(3,n,struct.pack(">i",v))
    def short(n,v):
        return tag(2,n,struct.pack(">h",v))
    def compound(n,contents):
        return tag(10,n,contents+b"\0")
    def varint(n):
        out=bytearray()
        while n >= 128:
            out.append((n & 127)|128)
            n >>= 7
        out.append(n)
        return out
    w,h,d=scene["size"]
    palette=scene["palette"]
    blocks=scene["blocks"]
    if len(blocks)!=w*h*d or any(not 0<=v<len(palette) for v in blocks):
        raise ValueError("invalid voxel data")
    raw=bytes(blocks) if len(palette) <= 128 else b"".join(varint(v) for v in blocks)
    contents=(integer("Version",2)+integer("DataVersion",3465)
        +short("Width",w)+short("Height",h)+short("Length",d)
        +tag(11,"Offset",struct.pack(">iiii",3,0,0,0))
        +compound("Metadata",integer("WEOffsetX",0)+integer("WEOffsetY",0)+integer("WEOffsetZ",0))
        +integer("PaletteMax",len(palette))
        +compound("Palette",b"".join(integer(name,i) for i,name in enumerate(palette)))
        +tag(7,"BlockData",struct.pack(">i",len(raw))+raw)
        +tag(9,"BlockEntities",struct.pack(">Bi",10,0)))
    return gzip.compress(compound("Schematic",contents),mtime=0)
