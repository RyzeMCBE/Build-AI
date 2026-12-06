"""Complete an architectural plan with bounded, replayable edits on available floor space."""
import re
from architect import Operation, Plan, build_plan
from quality import missing_zones


def complete(plan,scene,description):
    n,h,_=scene["size"]
    blocks=scene["blocks"]
    additions=[]
    def free(x,z,X,Z,low,high):
        return all(not any(blocks[(y*n+c)*n+x:(y*n+c)*n+X+1])
                   for y in range(low,high+1) for c in range(z,Z+1))
    def put(kind,start,end,block):
        additions.append(Operation(kind=kind,start=start,end=end,block=block))

    # Check measured footprints, first trying sites beside finished paths.
    size=max(7,min(13,n//12))
    needed=missing_zones(scene,description)
    candidates=[]
    for x in (range(4,n-size-4,size+2) if needed else ()):
        for z in range(4,n-size-4,size+2):
            cx,cz=x+size//2,z+size//2
            if min(abs(cx-n//2),abs(cz-n//2))<=size//2+2: continue
            ground=blocks[z*n+x:z*n+x+size]
            if not all(ground): continue
            near_path=any(blocks[c*n+cx] not in (0,4) for c in (z-1,z+size))
            distance=abs(abs(cx-n//2)-n//4)+abs(abs(cz-n//2)-n//4)
            candidates.append((not near_path,distance,x,z))
    candidates.sort()
    for kind in needed:
        for candidate in candidates[:]:
            _,_,x,z=candidate
            candidates.remove(candidate)
            if not free(x-1,z-1,x+size,z+size,1,8): continue
            if not all(blocks[c*n+a] in (1,2,3,4,7,8,9,17) for c in range(z,z+size) for a in range(x,x+size)): continue
            put(kind,[x,0,z],[x+size-1,8,z+size-1],3)
            break

    if not re.search(r"vac[ií][oa]|sin muebles|empty|unfurnished",description,re.I):
        roofs=[op for op in plan.operations if op.kind in ("pyramid","gable_z","gable_x") and op.block]
        for op in plan.operations:
            if op.kind!="walls" or not op.block: continue
            x,y,z=op.start
            X,Y,Z=op.end
            # Only enclosed roofed rooms, never the outer curtain wall or an open garden.
            if min(X-x,Z-z)<7 or Y-y<4 or not any(
                r.start[0]<=x and r.end[0]>=X and r.start[2]<=z and r.end[2]>=Z
                and Y<=r.start[1]<=Y+2 for r in roofs): continue
            floor=y+1 if y==0 else y
            if not free(x+1,z+1,X-1,Z-1,floor,floor+2): continue
            for a,c in ((x+2,z+2),(X-2,Z-2)):
                put("fill",[a,floor,c],[a+1,floor+1,c],19)
                put("fill",[a,floor+2,c],[a,floor+2,c],15)
            put("fill",[x+2,floor,Z-2],[x+3,floor,Z-2],29)
            if not any(free(a,c,a,c,floor,floor+1) for a in range(x+1,X) for c in (z,Z)) and not any(
                free(a,c,a,c,floor,floor+1) for c in range(z+1,Z) for a in (x,X)):
                cx=(x+X)//2
                put("fill",[cx-1,floor,z],[cx+1,floor+2,z],0)
    if not additions: return plan,scene,0
    result=Plan.model_validate(dict(plan.model_dump(),operations=[*plan.operations,*additions]))
    return result,build_plan(result),len(additions)
