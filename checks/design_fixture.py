#!/usr/bin/env python3
"""Offline CLI fixture for testing the private generation transport in CI."""
import json
import sys
from pathlib import Path

prompt=sys.stdin.read()
assert "--sandbox" in sys.argv and sys.argv[sys.argv.index("--sandbox")+1]=="read-only"
assert "--ignore-user-config" in sys.argv and "shell_tool" in sys.argv and "unified_exec" in sys.argv
path=Path(sys.argv[sys.argv.index("--output-last-message")+1])
ops=[]
def op(kind,start,end,block):
    ops.append(dict(kind=kind,start=start,end=end,block=block))

# An original, asymmetric training courtyard with a roofed hall off the axial paths.
op("fill",[71,0,0],[79,0,149],8)
op("fill",[0,0,71],[149,0,79],8)
op("hall",[13,0,12],[43,22,39],1)
op("hill",[99,1,99],[134,9,130],4)
op("tree",[114,8,108],[125,21,120],14)
op("fountain",[92,0,38],[102,5,48],11)
op("arch",[68,1,5],[82,11,7],1)
for i,kind in enumerate(("crates","npcs","shop","repair","enchant","potions")):
    x=(27,55,97)[i%3]
    z=(55,86)[i//3]
    op(kind,[x,0,z],[x+12,10,z+12],(3,6,10)[i%3])
path.write_text(json.dumps({"title":"Patio del Norte","size":150,"height":60,"operations":ops}))
