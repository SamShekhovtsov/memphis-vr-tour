"""Actual atlas pose stress audit for fitted garments at all three LODs.

Tests positive garment coverage of the deliberately removed body faces, edge
stretch, nondegenerate triangles and section area in the moving pelvis frame.
No body triangles are removed to make a garment pass this audit.
"""
import json,sys,math
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from character_art_pass import Glb,ROOT
from garment_geometry import proxy,contains,area
DIR=ROOT/'content/source-assets/garment-finish'
poses=json.loads((DIR/'approved-poses.json').read_text());records=json.loads((DIR/'authoring.json').read_text())['assets'];art=json.loads((ROOT/'content/source-assets/characters/character-art-audit.json').read_text());results=[]
def deformation(g,name,matrices,names):
    a=g.attrs(name);mapping=np.array([names.index(g.j['nodes'][i]['name']) for i in g.j['skins'][0]['joints']]);p=np.c_[a['POSITION'],np.ones(len(a['POSITION']))];out=np.zeros_like(p)
    for suffix in ['0','1']:
        if 'JOINTS_'+suffix not in a:continue
        joints=mapping[a['JOINTS_'+suffix]];weights=a['WEIGHTS_'+suffix]
        for k in range(4):out+=np.einsum('nij,nj->ni',matrices[joints[:,k]],p)*weights[:,k,None]
    return out[:,:3]
for group in poses:
    sex=group['sex'];names=group['boneNames'];raw=np.fromfile(DIR/group['file'],dtype='<f4').reshape(len(group['poses']),-1,4,4).transpose(0,1,3,2)
    ref=Glb(ROOT/f'content/source-assets/characters/character-art-reference-{sex}.glb');removed=np.array(next(r for r in art if r['sex']==sex)['concealedBodyTriangleIds']);body_tri=ref.array(ref.primitive('base')['indices']).reshape(-1,3)[removed]
    for record in [r for r in records if r['sex']==sex]:
        remaining=np.asarray([i for i in removed if int(i) not in record.get('restoredBodyTriangleIds',[])]);body_tri=ref.array(ref.primitive('base')['indices']).reshape(-1,3)[remaining]
        g=Glb(ROOT/record['file']);cloth_names=['wrapped-linen']+(['linen-bodice'] if sex=='female' else []);base=g.attrs('wrapped-linen')['POSITION'];minimum=1.;worst_stretch=0.;worst_area=1.;misses=[];penetration=0.;penetration_pose=None
        triangles={name:g.array(g.primitive(name)['indices']).reshape(-1,3) for name in cloth_names};edge_base={name:np.stack([np.linalg.norm(g.attrs(name)['POSITION'][triangles[name][:,u]]-g.attrs(name)['POSITION'][triangles[name][:,v]],axis=1) for u,v in [(0,1),(1,2),(2,0)]],1) for name in cloth_names}
        # Intersect actual triangles, rather than choosing sparse LOD vertex
        # bands that can contain only two/three nearly collinear points.
        sections=[];bind_areas=[]
        for t in [.08,.3,.55,.8,.98]:
            y=record['hemY']+(record['waistY']-record['hemY'])*t;samples=[]
            for face in triangles['wrapped-linen']:
                for u,v in [(0,1),(1,2),(2,0)]:
                    a,b=int(face[u]),int(face[v]);ya,yb=base[a,1],base[b,1]
                    if (ya<=y<yb) or (yb<=y<ya):samples.append((a,b,float((y-ya)/(yb-ya))))
            sections.append(samples);bind_areas.append(area(np.array([base[a]*(1-w)+base[b]*w for a,b,w in samples])))
        for pose,matrices in zip(group['poses'],raw):
            body=deformation(ref,'base',matrices,names);centers=body[body_tri].mean(1);normal=np.cross(body[body_tri[:,1]]-body[body_tri[:,0]],body[body_tri[:,2]]-body[body_tri[:,0]]);normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-10)
            vertices=[];faces=[];deformed={}
            for name in cloth_names:
                p=deformation(g,name,matrices,names);deformed[name]=p;faces.extend((triangles[name]+len(vertices)).tolist());vertices.extend(Vector(v) for v in p)
                edges=np.stack([np.linalg.norm(p[triangles[name][:,u]]-p[triangles[name][:,v]],axis=1) for u,v in [(0,1),(1,2),(2,0)]],1);valid=edge_base[name]>1e-5;worst_stretch=max(worst_stretch,float(np.max(edges[valid]/edge_base[name][valid])))
                b=g.attrs(name)['POSITION'];tri=triangles[name];ratio=np.linalg.norm(np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]]),axis=1)/np.maximum(np.linalg.norm(np.cross(b[tri[:,1]]-b[tri[:,0]],b[tri[:,2]]-b[tri[:,0]]),axis=1),1e-10);primary=ratio[:record['beforeTriangles']] if name=='wrapped-linen' else ratio;worst_area=min(worst_area,float(primary.min()))
            visible_body=deformation(g,'base',matrices,names);body_tree=BVHTree.FromPolygons([Vector(v) for v in visible_body],g.array(g.primitive('base')['indices']).reshape(-1,3).tolist(),all_triangles=True)
            for name,p in deformed.items():
                for vertex in p[::4]:
                    hit,n,_,distance=body_tree.find_nearest(Vector(vertex))
                    if hit is not None:
                        depth=-float((Vector(vertex)-hit).dot(n))
                        if depth>penetration:penetration=depth;penetration_pose={'pose':pose['name'],'mesh':name,'point':vertex.tolist()}
            closed=[proxy(deformed[name],triangles[name][:record['beforeTriangles']] if name=='wrapped-linen' else triangles[name]) for name in cloth_names];bad=[]
            for face_id,point,n in zip(remaining,centers,normal):
                if not any(contains(p,point) for p in closed):bad.append(int(face_id))
            if bad:misses.append({'pose':pose['name'],'count':len(bad),'faces':bad[:16]})
            inverse=np.linalg.inv(matrices[names.index('root')]);p=np.c_[deformed['wrapped-linen'],np.ones(len(base))]@inverse.T;p=p[:,:3]
            for samples,bind_area in zip(sections,bind_areas):
                if bind_area>1e-7:minimum=min(minimum,area(np.array([p[a]*(1-w)+p[b]*w for a,b,w in samples]))/bind_area)
        result={'sex':sex,'level':record['level'],'actualAtlasPoses':len(group['poses']),'coverageMisses':misses,'minimumSectionAreaRatio':minimum,'maximumEdgeStretchRatio':worst_stretch,'minimumTriangleAreaRatio':worst_area,'sampledNearestNormalDepthDiagnostic':penetration,'nearestNormalWitness':penetration_pose};results.append(result);print(json.dumps(result),flush=True)
(DIR/'pose-audit.json').write_text(json.dumps(results,indent=2)+'\n',newline='\n')
assert all(not r['coverageMisses'] for r in results),'Concealed skin exposed in actual approved poses'
assert all(r['minimumSectionAreaRatio']>.72 for r in results),'Garment section volume collapsed'
assert all(r['maximumEdgeStretchRatio']<2.0 and r['minimumTriangleAreaRatio']>.035 for r in results),'Unreasonable garment distortion'
print('All six garment/LOD assets passed actual atlas-pose coverage, volume and distortion checks',flush=True)


