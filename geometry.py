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
    roof(v,start=(x,eave+1,z),end=(X,Y,Z),material=material,kind="gable_x")
    if kind in ("shop","repair","enchant","potions"):
        for a in (x+1,X-1):
            v.box(a,y+1,z+2,a,y+2,Z-2,3)
            v.box(a,y+3,cz,a,y+3,cz,23)
        v.box(x+2,y+1,Z-1,X-2,y+2,Z-1,7)
    for a in (x+2,X-2):
        v.box(a,y+1,cz,a,y+1,cz,STATIONS[kind])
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
            for c in (z,Z): v.box(x,y+1,c,X,Y,c,material)
        elif Y>y:
            for a in (x,X): v.box(a,y+1,z,a,Y,Z,material)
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
