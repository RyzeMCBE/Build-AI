"""Architectural primitives. Every detail is written to the exported voxel volume."""
from math import cos, pi, sin, sqrt


def roof(v, start, end, material, kind):
    x, y, z = start
    X, Y, Z = end
    # Adjacent rings overlap at their inner lip, including on very shallow slopes.
    def inset(level, span):
        return round((span // 2) * level / max(1, Y-y))
    for yy in range(y, Y+1):
        level = yy-y
        dx = 0 if kind == "gable_x" else inset(level, X-x)
        dz = 0 if kind == "gable_z" else inset(level, Z-z)
        # End walls follow the rake down to the eaves; lofts remain hollow.
        if kind=="gable_x":
            for a in (x,X): v.box(a,yy,z+dz,a,yy,Z-dz,material)
        elif kind=="gable_z":
            for c in (z,Z): v.box(x+dx,yy,c,X-dx,yy,c,material)
        if yy == Y:
            v.box(x+dx, yy, z+dz, X-dx, yy, Z-dz, material)
            break
        nx = 0 if kind == "gable_x" else inset(level+1, X-x)
        nz = 0 if kind == "gable_z" else inset(level+1, Z-z)
        if kind != "gable_z":
            v.box(x+dx, yy, z+dz, X-dx, yy, z+nz, material)
            v.box(x+dx, yy, Z-nz, X-dx, yy, Z-dz, material)
        if kind != "gable_x":
            v.box(x+dx, yy, z+dz, x+nx, yy, Z-dz, material)
            v.box(X-nx, yy, z+dz, X-dx, yy, Z-dz, material)


def tree(v, start, end, leaves):
    x,y,z = start
    X,Y,Z = end
    cx,cz = (x+X)//2,(z+Z)//2
    trunk = y+(Y-y)//2
    v.box(cx,y,cz,cx,trunk,cz,13)
    for k in range(5):
        angle = (k*2*pi/5) + (cx+cz)%7
        dx = round((X-x)*.24*cos(angle))
        dz = round((Z-z)*.24*sin(angle))
        rise = max(1,max(abs(dx),abs(dz)))
        for t in range(1,rise+1):
            a,c = cx+round(dx*t/rise),cz+round(dz*t/rise)
            b = min(Y,trunk+t)
            v.box(a,b-1,c,a,b,c,13)
        for a in range(x,X+1):
            for c in range(z,Z+1):
                radius=((a-cx-dx)/max(1,(X-x)*.31))**2+((c-cz-dz)/max(1,(Z-z)*.31))**2
                if radius > 1: continue
                top=min(Y,trunk+rise+round((Y-trunk-rise)*sqrt(1-radius)))
                low=max(y,trunk+rise-1)
                if low<=top:
                    v.box(a,low,c,a,top,c,leaves)


STATIONS = {"crates":5, "npcs":11, "shop":19, "repair":20, "enchant":21, "potions":22}


def station(v, start, end, material, kind):
    x,y,z = start
    X,Y,Z = end
    if X-x<6 or Z-z<6 or Y-y<5:
        raise ValueError(f"{kind}: reserva al menos 7 × 6 × 7 bloques")
    cx,cz=(x+X)//2,(z+Z)//2
    eave=y+max(3,(Y-y)*2//3)
    v.box(x,y,z,X,Y,Z,0)
    v.box(x,y,z,X,y,Z,8)
    for a in (x+1,X-1):
        for c in (z+1,Z-1):
            v.box(a,y+1,c,a,eave,c,13)
            v.box(a,y+1,c,a,y+1,c,18)
    v.hollow(x,eave,z,X,eave,Z,6)
    if kind=="npcs":
        for a in (x,X):
            v.box(a,eave+1,z,a,eave+1,Z,18)
        for c in range(z,Z+1,2):
            v.box(x,eave+1,c,X,eave+1,c,6)
    elif kind=="crates":
        roof(v,(x,eave+1,z),(X,Y,Z),material,"pyramid")
        v.box(cx,Y,cz,cx,Y,cz,5)
    else:
        roof(v,(x,eave+1,z),(X,Y,Z),material,"gable_x")
    if kind=="enchant":
        for c in (z+1,Z-1):
            v.box(x+1,y+1,c,x+2,y+2,c,19)
    if kind=="repair":
        v.box(X-1,y+1,Z-1,X-1,Y,Z-1,2)
    if kind=="shop":
        for a in range(x+1,X):
            v.box(a,eave,z,a,eave,z,12 if a%2 else 11)
    if kind=="potions":
        v.box(x+1,eave,z+1,x+1,eave,Z-1,23)
    if kind in ("shop","repair","enchant","potions"):
        for a in (x+1,X-1):
            v.box(a,y+1,z+2,a,y+2,Z-2,3)
            v.box(a,y+3,cz,a,y+3,cz,23)
        v.box(x+2,y+1,Z-1,X-2,y+2,Z-1,7)
    if kind in ("repair","potions"):
        v.box(cx,y+1,Z-2,cx,y+1,Z-2,8)
        v.box(cx,y+2,Z-2,cx,y+2,Z-2,45 if kind=="repair" else 46)
    for a in (x+2,X-2):
        v.box(a,y+1,cz,a,y+1,cz,STATIONS[kind])
    v.box(x,eave,cz,X,eave,cz,6)
    v.box(cx,eave,cz,cx,eave,cz,15)
    return [[a,y+2,cz] for a in (x+2,X-2)]


def ornament(v, start, end, material, kind):
    x,y,z=start
    X,Y,Z=end
    if kind=="tree":
        if min(X-x,Z-z)<2 or Y-y<4: raise ValueError("Árbol demasiado pequeño")
        tree(v,start,end,material)
        return
    if kind=="bridge":
        v.box(x,y,z,X,y,Z,material)
        if Y == y: return
        if X-x >= Z-z:
            for c in (z,Z): v.box(x,y+1,c,X,y+1,c,31)
        elif Y>y:
            for a in (x,X): v.box(a,y+1,z,a,y+1,Z,37)
        return
    for a in range(x,X+1):
        u=(2*a-x-X)/(X-x+1)
        for c in range(z,Z+1):
            w=(2*c-z-Z)/(Z-z+1)
            r=u*u if kind in ("arch","vault") else u*u+w*w
            if kind=="diagonal":
                if abs(c-(z+(Z-z)*(a-x)/max(1,X-x))) <= max(.5,(Z-z)/max(1,X-x)/2):
                    v.box(a,y,c,a,Y,c,material)
                continue
            if r>1: continue
            t=sqrt(max(0,1-r))
            top=y+round((Y-y)*t)
            if kind in ("dome","vault","arch"):
                inner=max(0,1-r/.78)
                low=y+round((Y-y)*.82*sqrt(inner))
            else:
                low=y
            v.box(a,low,c,a,top,c,material)


def feature(v,start,end,material,kind):
    x,y,z=start
    X,Y,Z=end
    cx,cz=(x+X)//2,(z+Z)//2
    if min(X-x,Z-z)<4 or Y-y<3:
        raise ValueError(f"{kind}: se necesita al menos 5 × 4 × 5")
    if kind in ("fountain","pond"):
        for a in range(x,X+1):
            for c in range(z,Z+1):
                r=((a-(X+x)/2)/((X-x+1)/2))**2+((c-(Z+z)/2)/((Z-z+1)/2))**2
                if r<=1:
                    v.box(a,y,c,a,y,c,material)
                    v.box(a,y+1,c,a,y+1,c,24 if r<.52 else material)
        if kind=="fountain":
            v.box(cx,y+1,cz,cx,Y-1,cz,material)
            v.box(cx-1,Y-1,cz-1,cx+1,Y-1,cz+1,material)
            v.box(cx,Y,cz,cx,Y,cz,24)
    elif kind=="statue":
        if Y-y<7: raise ValueError("Estatua: mínimo ocho bloques de altura")
        knee=y+(Y-y)//3
        shoulder=y+2*(Y-y)//3
        half=max(1,(X-x)//5)
        v.box(x,y,z,X,y,Z,18)
        for leg in (cx-half,cx+half):
            v.box(leg,y+1,cz,leg,knee,cz,material)
        v.box(cx-half,knee,cz-1,cx+half,shoulder,cz+1,material)
        v.box(x,shoulder,cz,X,shoulder,cz,material)
        v.box(x,knee+1,cz,x,shoulder,cz,material)
        v.box(X,shoulder,cz,X,Y-1,cz,material)
        v.box(cx-1,shoulder+1,cz-1,cx+1,Y,cz+1,material)
    elif kind=="staircase":
        for a in range(x,X+1):
            top=y+round((Y-y)*(a-x)/(X-x))
            v.box(a,y,z,a,top,Z,material)
            v.box(a,top,z,a,top,Z,27)
    elif kind=="buttress":
        for a in range(x,X+1):
            top=Y-round((Y-y)*(a-x)/(X-x))
            v.box(a,y,z,a,top,Z,material)
    elif kind=="hall":
        if min(X-x,Z-z)<8 or Y-y<7: raise ValueError("Sala: mínimo 9 × 8 × 9")
        eave=y+max(4,(Y-y)*2//3)
        v.box(x,y,z,X,y,Z,7)
        v.hollow(x+1,y+1,z+1,X-1,eave,Z-1,material)
        for c in (z+1,Z-1):
            v.box(cx-1,y+1,c,cx+1,y+3,c,0)
            v.box(cx,y+4,c,cx,y+4,c,18)
        for a in (x+1,X-1):
            for c in range(z+3,Z-2,4):
                v.box(a,y+2,c,a,y+3,c+1,23)
                outside=x if a==x+1 else X
                v.box(outside,y+1,c-1,outside,eave,c-1,18)
            inner=a+1 if a==x+1 else a-1
            v.box(inner,y+1,z+2,inner,y+2,z+2,19)
            v.box(inner,y+1,cz,inner,y+1,cz,29)
            v.box(inner,y+1,Z-2,inner,y+1,Z-2,20)
        for c in range(z+2,Z-1,5):
            v.box(x+1,eave,c,X-1,eave,c,13)
            v.box(cx,eave-1,c,cx,eave-1,c,15)
        roof(v,(x,eave+1,z),(X,Y,Z),6,"gable_z")


def pave_routes(v,doorways,material):
    """Connect level-ground entrances using open cells. Retain designed paving and obstacles."""
    from heapq import heappop, heappush
    n=v.n
    layer=n*n
    blocks=v.blocks
    center=(n//2)*n+n//2
    def open_cell(i):
        return blocks[i] not in (0,24) and not blocks[layer+i] and not blocks[2*layer+i]
    if not open_cell(center): return
    targets=[(0,n//2),(n-1,n//2),(n//2,0),(n//2,n-1),*doorways]
    targets={z*n+x for x,z in targets if 0<=x<n and 0<=z<n and open_cell(z*n+x)}
    distance=[10**9]*layer
    parent=[-1]*layer
    distance[center]=0
    queue=[(0,center)]
    selected=set()
    while queue and targets:
        cost,i=heappop(queue)
        if cost!=distance[i]: continue
        if i in targets:
            targets.remove(i)
            at=i
            while at!=-1 and at not in selected:
                selected.add(at)
                at=parent[at]
        x,z=i%n,i//n
        for a,c in ((x+1,z),(x-1,z),(x,z+1),(x,z-1)):
            if not (0<=a<n and 0<=c<n): continue
            j=c*n+a
            if not open_cell(j): continue
            total=cost+(3 if blocks[j]==4 else 1)
            if total<distance[j]:
                distance[j]=total
                parent[j]=i
                heappush(queue,(total,j))
    for i in selected:
        x,z=i%n,i//n
        for a,c in ((x,z),(x-1,z),(x+1,z),(x,z-1),(x,z+1)):
            if 0<=a<n and 0<=c<n:
                j=c*n+a
                if blocks[j]==4 and open_cell(j): blocks[j]=material
