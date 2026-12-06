"""Walk the built volume using a two-block player clearance."""
from collections import deque
import re


def hcf_checks(scene, description):
    if not re.search(r"\bhcf\b", description, re.I) or re.search(r"(?:sin|no|without)\s+hcf",description,re.I):
        return
    descriptions = {"crates":"crates?", "npcs":"npcs?", "shop":"tiendas?|shops?",
                    "repair":"reparaci[oó]n|repair", "enchant":"encantamientos?|enchanting",
                    "potions":"pociones|potions"}
    zones=scene["zones"]
    missing=[kind for kind,words in descriptions.items() if not zones.get(kind) and
             not re.search(r"(?:sin|quita|omite|elimina|without|no)\s+(?:(?:zona|[áa]rea)\s+de\s+)?(?:los |las |el |la )?(?:"+words+r")\b",description,re.I)]
    if missing:
        raise ValueError("Faltan pabellones: "+", ".join(missing))
    w,h,d=scene["size"]
    blocks=scene["blocks"]
    layer=w*d
    def stands(x,y,z):
        if not 1<=y<h-1: return False
        i=(y*d+z)*w+x
        return blocks[i-layer] not in (0,24) and not blocks[i] and not blocks[i+layer]
    cx,cz=w//2,d//2
    y=next((a for a in range(1,h-1) if stands(cx,a,cz)),None)
    if y is None: raise ValueError("Spawn central obstruido")
    scene["spawn"]=[cx,y,cz]
    queue=deque([(cx,y,cz)])
    seen=bytearray(len(blocks))
    seen[(y*d+cz)*w+cx]=1
    exits=set()
    remaining={tuple(p) for coords in zones.values() for p in coords}
    while queue:
        x,y,z=queue.popleft()
        remaining.discard((x,y,z))
        if x==0: exits.add("oeste")
        if x==w-1: exits.add("este")
        if z==0: exits.add("norte")
        if z==d-1: exits.add("sur")
        if not remaining and len(exits)==4: return
        for a,c in ((x-1,z),(x+1,z),(x,z-1),(x,z+1)):
            if not (0<=a<w and 0<=c<d): continue
            for b in (y,y+1,y-1):
                if not stands(a,b,c): continue
                if b>y and blocks[((y+2)*d+z)*w+x]: continue
                if b<y and blocks[((y+1)*d+c)*w+a]: continue
                i=(b*d+c)*w+a
                if not seen[i]:
                    seen[i]=1
                    queue.append((a,b,c))
                break
    raise ValueError(f"Desde el spawn se alcanzan {len(exits)} bordes; quedan {len(remaining)} plataformas inaccesibles")
