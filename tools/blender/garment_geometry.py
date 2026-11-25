"""Closed analysis proxies for open cloth tubes. Never export these caps."""
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def proxy(points,triangles):
    # Weld only for analysis, preserving the actual exported UV/normal splits.
    _,first,mapping=np.unique(np.round(points,5),axis=0,return_index=True,return_inverse=True);p=points[first];tri=mapping[triangles];parents=list(range(len(p)))
    def root(i):
        while parents[i]!=i:parents[i]=parents[parents[i]];i=parents[i]
        return i
    for face in tri:
        for a,b in zip(face,face[1:]):parents[root(int(a))]=root(int(b))
    counts={}
    for face in tri:group=root(int(face[0]));counts[group]=counts.get(group,0)+1
    main=max(counts,key=counts.get);tri=[tuple(map(int,f)) for f in tri if root(int(f[0]))==main]
    edges={}
    for face in tri:
        for a,b in zip(face,face[1:]+face[:1]):key=tuple(sorted((a,b)));edges[key]=edges.get(key,0)+1
    adjacency={}
    for (a,b),count in edges.items():
        if count==1:adjacency.setdefault(a,[]).append(b);adjacency.setdefault(b,[]).append(a)
    vertices=[Vector(v) for v in p];visited=set()
    for start in adjacency:
        if start in visited:continue
        loop=[];current=start;previous=None
        while current not in visited:
            visited.add(current);loop.append(current);choices=[v for v in adjacency[current] if v!=previous]
            if not choices:break
            previous,current=current,choices[0]
        if len(loop)<3:continue
        center=len(vertices);vertices.append(Vector(p[loop].mean(0)))
        for a,b in zip(loop,loop[1:]+loop[:1]):tri.append((a,b,center))
    tree=BVHTree.FromPolygons(vertices,tri,all_triangles=True);active=p[list({i for face in tri for i in face if i<len(p)})]
    return tree,active.min(0),active.max(0)
def contains(closed,point):
    tree,lo,hi=closed
    if np.any(point<lo-.0008) or np.any(point>hi+.0008):return False
    p=Vector(point);nearest=tree.find_nearest(p)
    if nearest[0] is not None and nearest[3]<.0008:return True
    direction=Vector((.813,.271,.515)).normalized();hits=0
    for _ in range(24):
        hit=tree.ray_cast(p,direction,5)
        if hit[0] is None:break
        hits+=1;p=hit[0]+direction*.00001
    return hits%2==1

def area(points):
    points=np.asarray(points);points=points-points.mean(axis=0)
    if points.shape[1]==3:
        _,_,axes=np.linalg.svd(points,full_matrices=False);points=points@axes[:2].T
    points=sorted(set(map(tuple,points)));cross=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);lower=[];upper=[]
    for p in points:
        while len(lower)>=2 and cross(lower[-2],lower[-1],p)<=0:lower.pop()
        lower.append(p)
    for p in reversed(points):
        while len(upper)>=2 and cross(upper[-2],upper[-1],p)<=0:upper.pop()
        upper.append(p)
    hull=np.array(lower[:-1]+upper[:-1]);return .5*abs(np.sum(hull[:,0]*np.roll(hull[:,1],-1)-hull[:,1]*np.roll(hull[:,0],-1))) if len(hull)>2 else 0
