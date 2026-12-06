"""Voxel surfaces defined by an ellipsoid or an elliptical cylinder along one axis."""
from math import ceil, floor, sqrt

SHELLS = {"shell", "tube_x", "tube_y", "tube_z"}


def shell_rows(kind, start, end):
    """Yield solid inclusive X spans. Keep the skin around all six faces of the interior."""
    x,y,z = start
    X,Y,Z = end
    cx,cy,cz = (x+X)/2,(y+Y)/2,(z+Z)/2
    rx,ry,rz = (X-x+1)/2,(Y-y+1)/2,(Z-z+1)/2

    def section(b,c):
        if not (y <= b <= Y and z <= c <= Z):
            return X+1,x-1
        r = 1.0
        if kind != "tube_y":
            r -= ((b-cy)/ry)**2
        if kind != "tube_z":
            r -= ((c-cz)/rz)**2
        if r < 0:
            return X+1,x-1
        if kind == "tube_x":
            return x,X
        extent = rx*sqrt(r)
        return max(x,ceil(cx-extent)), min(X,floor(cx+extent))

    for b in range(y,Y+1):
        for c in range(z,Z+1):
            a,A = section(b,c)
            if a>A: continue
            inside_left,inside_right = a+1,A-1
            for nb,nc in ((b-1,c),(b+1,c),(b,c-1),(b,c+1)):
                lo,hi = section(nb,nc)
                inside_left=max(inside_left,lo)
                inside_right=min(inside_right,hi)
            if inside_left>inside_right:
                yield a,A,b,c
            else:
                yield a,inside_left-1,b,c
                yield inside_right+1,A,b,c
