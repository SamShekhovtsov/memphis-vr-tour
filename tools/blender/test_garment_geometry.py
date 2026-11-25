"""Open garment tubes must contain skin despite rays escaping their hems."""
import sys,math
import numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from garment_geometry import proxy,contains
from mathutils import Vector,Matrix
p=[Vector((math.cos(c*math.tau/16),y,math.sin(c*math.tau/16))) for y in [0,2] for c in range(16)]
t=[]
for c in range(16):
    n=(c+1)%16;t.extend([(c,n,c+16),(n,n+16,c+16)])
for transform in [Matrix.Identity(4),Matrix.Rotation(.9,4,'X')]:
    points=np.asarray([transform@v for v in p]);shape=proxy(points,np.asarray(t))
    for point,want in [((0,1,0),True),((.5,.01,.1),True),((0,-.1,0),False),((1.2,1,0),False),((0,2.1,0),False)]:
        assert contains(shape,transform@Vector(point))==want,(point,want)
print('Open and tilted garment proxy containment checks passed; no caps exported')

from garment_geometry import area
ring=np.asarray(p[:16]);shift=Matrix.Rotation(1.2,4,'X')
assert abs(area(ring)-area(np.asarray([shift@Vector(v) for v in ring])))<1e-5
print('Section area is invariant to bending-plane rotation')
