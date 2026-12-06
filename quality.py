"""Walk the built volume using a two-block player clearance."""
from collections import deque
from freeform import SHELLS, shell_rows
import re


def is_hcf(description):
    return bool(re.search(r"\bhcf\b",description,re.I) and not re.search(r"(?:sin|no|without)\s+hcf",description,re.I))


def missing_zones(scene, description):
    if not is_hcf(description): return []
    descriptions = {"crates":"crates?", "npcs":"npcs?", "shop":"tiendas?|shops?",
                    "repair":"reparaci[oó]n|repair", "enchant":"encantamientos?|enchanting",
                    "potions":"pociones|potions"}
    zones=scene["zones"]
    excluded=re.findall(r"(?:\bsin|quita|omite|elimina|without|\bno)\s+([^.;\n]+?)(?=\b(?:pero|con|añade|agrega|with)\b|[.;\n]|$)",description,re.I)
    return [kind for kind,words in descriptions.items() if not zones.get(kind)
            and not any(re.search(r"\b(?:"+words+r")\b",part,re.I) for part in excluded)]


def hcf_checks(scene,description):
    if not is_hcf(description): return
    zones=scene["zones"]
    missing=missing_zones(scene,description)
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
    spawn=(cx,y,cz)
    def neighbours(x,y,z):
        for a,c in ((x-1,z),(x+1,z),(x,z-1),(x,z+1)):
            if not (0<=a<w and 0<=c<d): continue
            for b in (y,y+1,y-1):
                if not stands(a,b,c): continue
                if b>y and blocks[((y+2)*d+z)*w+x]: continue
                if b<y and blocks[((y+1)*d+c)*w+a]: continue
                yield a,b,c
                break
    # A single hole in a curtain wall could otherwise lead around the outside to all edges.
    exits=[]
    for axis,sign,bound,name in ((0,-1,0,"oeste"),(0,1,w-1,"este"),(2,-1,0,"norte"),(2,1,d-1,"sur")):
        queue=deque([spawn])
        seen={spawn}
        while queue:
            position=queue.popleft()
            if position[axis]==bound:
                exits.append(position)
                break
            for step in neighbours(*position):
                delta=(step[axis]-spawn[axis])*sign
                across=abs(step[2-axis]-spawn[2-axis])
                if delta < -2 or across > max(3,delta) or step in seen: continue
                seen.add(step)
                queue.append(step)
    numbers={"una":1,"un":1,"dos":2,"tres":3,"cuatro":4,"sin":0}
    counts=re.findall(r"\b(una|un|dos|tres|cuatro|sin|[0-4])\s+salidas?\b",description.lower())
    requested=4
    if counts:
        word=counts[-1]
        requested=int(word) if word.isdigit() else numbers[word]
    if len(exits)<requested:
        raise ValueError(f"Desde el spawn se alcanzan {len(exits)} bordes por salidas cardinales")
    scene["exits"]=exits
    remaining={tuple(p) for coords in zones.values() for p in coords}
    seen=bytearray(len(blocks))
    queue=deque([spawn])
    while queue and remaining:
        position=queue.popleft()
        remaining.discard(position)
        for a,b,c in neighbours(*position):
            i=(b*d+c)*w+a
            if not seen[i]:
                seen[i]=1
                queue.append((a,b,c))
    if remaining: raise ValueError(f"Quedan {len(remaining)} plataformas inaccesibles")


def inspect(scene,plan):
    """Check roof envelopes after all edits; allow glass skylights and chimneys."""
    w,h,d=scene["size"]
    layer=w*d
    blocks=scene["blocks"]
    rooms=[]
    for op in plan.operations:
        if op.kind not in ("hall","shop","repair","potions","crates","npcs","enchant"): continue
        x,y,z=op.start
        X,Y,Z=op.end
        if any(min(X,B)-max(x,a)>1 and min(Z,D)-max(z,c)>1 and min(Y,H)-max(y,b)>1
               for (a,b,c),(B,H,D) in rooms):
            raise ValueError(f"Interiores superpuestos en {x},{y},{z}")
        rooms.append((op.start,op.end))
        cx=(x+X)//2
        def clear(c):
            return 0<=c<d and all(not blocks[(b*d+c)*w+cx] for b in (y+1,y+2))
        if not any(all(clear(c) for c in approach)
                   for approach in (range(z-1,z+3),range(Z-2,Z+2))):
            raise ValueError(f"Accesos al edificio bloqueados en {x},{y},{z}")
    roofs=0
    skins=0
    openings=None
    for op in reversed(plan.operations):
        if op.kind=="opening":
            if openings is None: openings=bytearray(len(blocks))
            x,y,z=op.start
            X,Y,Z=op.end
            row=bytes([1])*(X-x+1)
            for b in range(y,Y+1):
                for c in range(z,Z+1):
                    i=(b*d+c)*w+x
                    openings[i:i+len(row)]=row
            continue
        if op.kind in SHELLS:
            for lo,hi,b,c in shell_rows(op.kind,op.start,op.end):
                start=(b*d+c)*w
                for a in range(lo,hi+1):
                    i=start+a
                    if not blocks[i] and not (openings and openings[i]):
                        raise ValueError(f"Envolvente perforada en {a},{b},{c}; cierra la piel o declara el vano con opening")
            skins+=1
            continue
        if op.kind not in ("gable_x","gable_z","pyramid") or op.block==0: continue
        x,y,z=op.start
        X,Y,Z=op.end
        for a in range(x,X+1):
            for c in range(z,Z+1):
                base=c*w+a
                if not any(blocks[b*layer+base] for b in range(y,Y+1)):
                    raise ValueError(f"Cubierta perforada en {a},{c}; revisa las operaciones posteriores")
        roofs+=1
    # Quality indicators are advisory: levitating builds and open gardens can be intentional.
    above_ground=bytearray(layer)
    isolated=0
    for i in range(layer,len(blocks)):
        if not blocks[i]: continue
        base=i%layer
        above_ground[base]=1
        if blocks[i-layer] or (i+layer<len(blocks) and blocks[i+layer]): continue
        x,z=base%w,base//w
        if not ((x and blocks[i-1]) or (x+1<w and blocks[i+1]) or
                (z and blocks[i-w]) or (z+1<d and blocks[i+w])):
            isolated+=1
    return {"checked_skins":skins,"checked_rooms":len(rooms),"roof_envelopes":roofs,"isolated_blocks":isolated,"footprint_percent":round(100*sum(above_ground)/layer)}
