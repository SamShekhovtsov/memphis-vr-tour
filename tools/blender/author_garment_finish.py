"""Offline rest-shape folds + fitted LBS: deliberately no runtime cloth cache.

Keep every non-garment stream, rig, node and material from the accepted assets.
Turned hems and an overlap are merged into the existing garment primitive, so
there is no extra draw call, mesh node, atlas bone or texture. All LODs are
authored directly from their own accepted topology; body LODs are not reduced
again. Editable Blender meshes retain the existing Armature modifier only.
"""
import bpy,json,math,sys,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from character_art_pass import Glb,normals,ROOT,tree
from garment_geometry import proxy,contains
BASE=json.loads((ROOT/'content/source-assets/garment-finish-baseline/index.json').read_text())
OUT=ROOT/'content/source-assets/garment-finish';OUT.mkdir(exist_ok=True)
FOLDER=ROOT/'apps/web-tour/public/assets/authored/people'
def bv(g,name):
    a=g.attrs(name);return BVHTree.FromPolygons([Vector(p) for p in a['POSITION']],g.array(g.primitive(name)['indices']).reshape(-1,3).tolist(),all_triangles=True)
def normalized(a):return a/np.maximum(np.linalg.norm(a,axis=1)[:,None],1e-9)
def posed(g,name,matrices,bone_names):
    a=g.attrs(name);mapping=np.asarray([bone_names.index(g.j['nodes'][i]['name']) for i in g.j['skins'][0]['joints']]);p=np.c_[a['POSITION'],np.ones(len(a['POSITION']))];out=np.zeros_like(p)
    for suffix in ['0','1']:
        if 'JOINTS_'+suffix not in a:continue
        for k in range(4):out+=np.einsum('nij,nj->ni',matrices[mapping[a['JOINTS_'+suffix][:,k]]],p)*a['WEIGHTS_'+suffix][:,k,None]
    return out[:,:3]
approved=json.loads((OUT/'approved-poses.json').read_text());art=json.loads((ROOT/'content/source-assets/characters/character-art-audit.json').read_text())
def restore_exposed_skin(g,reference,sex):
    group=next(v for v in approved if v['sex']==sex);matrices=np.fromfile(OUT/group['file'],dtype='<f4').reshape(len(group['poses']),-1,4,4).transpose(0,1,3,2);removed=np.asarray(next(v for v in art if v['sex']==sex)['concealedBodyTriangleIds']);ref_tri=reference.array(reference.primitive('base')['indices']).reshape(-1,3);tri=ref_tri[removed];unsafe=set()
    pose_misses=[]
    for description,pose in zip(group['poses'],matrices):
        body=posed(reference,'base',pose,group['boneNames']);centers=body[tri].mean(1);proxies=[]
        for name in ['wrapped-linen']+(['linen-bodice'] if sex=='female' else []):
            points=posed(g,name,pose,group['boneNames'])
            # The wrap has new hems/overlap after its original surface faces.
            # Use this asset's original tube face count, supplied by the caller.
            face_count=g._garment_counts[name];faces=g.array(g.primitive(name)['indices']).reshape(-1,3)[:face_count];proxies.append(proxy(points,faces))
        count=0
        for face,point in zip(removed,centers):
            if not any(contains(p,point) for p in proxies):unsafe.add(int(face));count+=1
        if count:pose_misses.append({'pose':description['name'],'count':count})
    if len(unsafe)>=500:print(json.dumps({'sex':sex,'restoreCount':len(unsafe),'poses':pose_misses}),flush=True)
    assert len(unsafe)<500,'Unexpectedly large anatomy restoration; fix garment fitting'
    faces=sorted(unsafe);primitive=g.primitive('base');a=g.attrs('base');ref=reference.attrs('base');indices=g.array(primitive['indices']).reshape(-1,3).copy()
    if len(a['POSITION'])==len(ref['POSITION']) and np.array_equal(a['POSITION'],ref['POSITION']):
        indices=np.concatenate((indices,ref_tri[faces]))
    else:
        # Restore only previously removed triangles, never new anatomical shapes.
        # Preserve every existing LOD vertex/triangle as a byte-identical prefix.
        used=sorted(set(ref_tri[faces].ravel()));mapping={v:len(a['POSITION'])+i for i,v in enumerate(used)};names=[g.j['nodes'][i]['name'] for i in g.j['skins'][0]['joints']];ref_names=[reference.j['nodes'][i]['name'] for i in reference.j['skins'][0]['joints']];joint_map=np.asarray([names.index(n) for n in ref_names]);high=Glb(ROOT/BASE[(FOLDER/f'hero_{sex}.glb').relative_to(ROOT).as_posix()]).attrs('base')
        for key,old in a.items():
            if key=='COLOR_0':
                extra=high[key][used].copy()
                if old.dtype.kind=='f' and extra.dtype.kind!='f':extra=extra.astype(float)/255
                elif old.dtype.kind!='f' and extra.dtype.kind=='f':extra=extra*255
                extra=extra[:,:old.shape[1]].astype(old.dtype)
                if extra.shape[1]==4:extra[:,3]=1 if old.dtype.kind=='f' else 255
            elif key.startswith('JOINTS_'):extra=joint_map[ref[key][used]].astype(old.dtype) if key in ref else np.zeros((len(used),old.shape[1]),dtype=old.dtype)
            else:extra=ref[key][used].copy() if key in ref else np.zeros((len(used),old.shape[1]),dtype=old.dtype)
            combined=np.concatenate((old,extra));typ={2:'VEC2',3:'VEC3',4:'VEC4'}[combined.shape[1]];component=5126 if old.dtype.kind=='f' else 5121 if old.dtype.itemsize==1 else 5123;primitive['attributes'][key]=g.append(combined,typ,component,key=='COLOR_0' and old.dtype.kind!='f')
        indices=np.concatenate((indices,np.asarray([[mapping[int(v)] for v in ref_tri[face]] for face in faces],dtype=indices.dtype).reshape(-1,3)))
    primitive['indices']=g.append(indices.astype('<u2').reshape(-1,1),'SCALAR',5123,target=34963);return faces
reports=[]
for sex in ['male','female']:
    reference=Glb(ROOT/f'content/source-assets/characters/character-art-reference-{sex}.glb');body=bv(reference,'base');ref_attrs=reference.attrs('base');ref_tree=tree(ref_attrs['POSITION']);ref_names=[reference.j['nodes'][i]['name'] for i in reference.j['skins'][0]['joints']]
    for level in [0,1,2]:
        file=(FOLDER/f'hero_{sex}.glb') if not level else FOLDER/f'crowd/hero_{sex}_lod{level}.glb'
        g=Glb(ROOT/BASE[file.relative_to(ROOT).as_posix()]);old=Glb(ROOT/BASE[file.relative_to(ROOT).as_posix()])
        g._garment_counts={name:len(g.array(g.primitive(name)['indices']))//3 for name in ['wrapped-linen']+(['linen-bodice'] if sex=='female' else [])}
        names=[g.j['nodes'][i]['name'] for i in g.j['skins'][0]['joints']]
        bind=np.linalg.inv(g.array(g.j['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1))
        torso=sorted([(float(bind[i,1,3]),i) for i,name in enumerate(names) if name=='root' or name.startswith('spine')])
        def torso_weights(position,dtype):
            y=float(position[1]);js=np.zeros(4,dtype=dtype);ws=np.zeros(4,dtype='<f4')
            if y<=torso[0][0]:js[0]=torso[0][1];ws[0]=1;return js,ws
            if y>=torso[-1][0]:js[0]=torso[-1][1];ws[0]=1;return js,ws
            for lower,upper in zip(torso,torso[1:]):
                if lower[0]<=y<=upper[0]:
                    f=(y-lower[0])/(upper[0]-lower[0]);js[:2]=[lower[1],upper[1]];ws[:2]=[1-f,f];break
            return js,ws
        # Keep chest/shoulder shape and weights. Add low-amplitude gathering
        # toward the waist, always outward from the accepted covered surface.
        if sex=='female':
            a=g.attrs('linen-bodice');p=a['POSITION'];theta=np.arctan2(p[:,2],p[:,0]);t=np.clip((p[:,1]-1.025)/.275,0,1)
            radial=normalized(np.stack((p[:,0],np.zeros(len(p)),p[:,2]),1));fold=.0035*(.5+.5*np.sin(theta*7+t*5))*(1-t)**1.4
            fold[p[:,1]>1.30]=0;p[:]+=radial*fold[:,None]
            # Leave real sleeveless arm openings instead of forcing the high
            # side rim through the moving armpit. Straps/front/back stay raised.
            side=np.cos(theta)**8;cut=.075*side*np.clip((p[:,1]-1.12)/.18,0,1);cut[p[:,1]>1.30]=0;p[:,1]-=cut
            for i,v in enumerate(p):a['JOINTS_0'][i],a['WEIGHTS_0'][i]=torso_weights(v,a['JOINTS_0'].dtype)
            for key in list(g.primitive('linen-bodice')['attributes']):
                if key.startswith(('JOINTS_','WEIGHTS_')) and not key.endswith('_0'):del g.primitive('linen-bodice')['attributes'][key]
            normals(g,'linen-bodice')
        bodice=bv(g,'linen-bodice') if sex=='female' else None
        name='wrapped-linen';primitive=g.primitive(name);a=g.attrs(name);original={k:v.copy() for k,v in a.items()};p=a['POSITION'];lo,hi=float(p[:,1].min()),float(p[:,1].max());span=hi-lo
        t=(p[:,1]-lo)/span;theta=np.arctan2(p[:,2]+.005,p[:,0]);directions=np.stack((np.cos(theta),np.zeros(len(p)),np.sin(theta)),1)
        # Replace the dense fine corrugation with fewer broad, irregular folds.
        broad=.008*(.5+.5*np.cos(theta*7+.65*np.sin(theta*3)+t*1.2))*(1-.7*t)
        p[:]+=directions*(broad+.018*(1-t))[:,None]
        for i in np.flatnonzero(t>.68):
            target=body.ray_cast(Vector((0,float(p[i,1]),-.005)),Vector(directions[i]),.6)[0]
            if target is None:continue
            radius=float(np.linalg.norm(np.array(target)[[0,2]]-np.array([0,-.005])))+.015
            if bodice:
                hit=bodice.ray_cast(Vector((0,float(p[i,1]),0)),Vector(directions[i]),.6)[0]
                if hit is not None:radius=max(radius,float(np.linalg.norm(np.array(hit)[[0,2]]))+.006)
            current=float(np.linalg.norm(np.array([p[i,0],p[i,2]+.005])));u=float(np.clip((t[i]-.68)/.32,0,1));u=u*u*(3-2*u)
            p[i,:]+=directions[i]*(radius-current)*u
        # Waist follows the accepted body binding; below it, gently share thigh
        # motion rather than inheriting kneecap/calf skin and collapsing fabric.
        joint_names=[g.j['nodes'][node]['name'] for node in g.j['skins'][0]['joints']]
        left,right=joint_names.index('upperleg01.L'),joint_names.index('upperleg01.R')
        waist_binding={names.index('root'):.9,names.index('spine04'):.1} if sex=='male' else {names.index('spine02'):.7,names.index('spine01'):.3}
        def weights(position):
            height=float(np.clip((position[1]-lo)/span,0,1));values=waist_binding.copy()
            if sex=='male':
                # Torso flexion belongs at the waistband, not at the hem.
                bend=.65*height**4;values={names.index('root'):1-bend,names.index('spine04'):bend}
            follow=(1-height)**1.1*(.65 if sex=='male' else .85);side=.5+.5*math.tanh(float(position[0])/.085)
            values={j:w*(1-follow) for j,w in values.items()};values[left]=values.get(left,0)+follow*side;values[right]=values.get(right,0)+follow*(1-side)
            chosen=sorted(values.items(),key=lambda pair:-pair[1])[:4];total=sum(w for _,w in chosen);js=np.zeros(4,dtype=a['JOINTS_0'].dtype);ws=np.zeros(4,dtype='<f4')
            for k,(j,w) in enumerate(chosen):js[k]=j;ws[k]=w/total
            return js,ws
        for i,v in enumerate(p):a['JOINTS_0'][i],a['WEIGHTS_0'][i]=weights(v)
        arrays={k:v.copy() for k,v in a.items() if not (k.startswith(('JOINTS_','WEIGHTS_')) and not k.endswith('_0'))};tri=g.array(primitive['indices']).reshape(-1,3).tolist();extra=[]
        def add(position,near,color=.99,hem=False):
            row={k:v[near].copy() for k,v in arrays.items()};row['POSITION']=np.asarray(position,dtype='<f4');row['JOINTS_0'],row['WEIGHTS_0']=weights(position);row['COLOR_0'][:3]=np.clip(row['COLOR_0'][:3].astype(float)*color,0,1 if row['COLOR_0'].dtype.kind=='f' else 255).astype(row['COLOR_0'].dtype);
            if hem:row['JOINTS_0']=arrays['JOINTS_0'][near].copy();row['WEIGHTS_0']=arrays['WEIGHTS_0'][near].copy()
            extra.append(row);return len(p)+len(extra)-1
        # Turn the actual boundary inward. Original outer hem/waist heights and
        # boundary vertices remain, preserving length and eliminating z-fighting.
        edges={};orientation={}
        for face in tri:
            for u,v in zip(face,face[1:]+face[:1]):key=tuple(sorted((u,v)));edges[key]=edges.get(key,0)+1;orientation[key]=(u,v)
        for is_top in [False,True]:
            boundary=[(u,v) for (u,v),count in edges.items() if count==1 and abs(float(p[u,1])-(hi if is_top else lo))<.004 and abs(float(p[v,1])-(hi if is_top else lo))<.004]
            mapping={}
            for i in sorted({j for e in boundary for j in e}):
                v=p[i].copy();v-=directions[i]*.0025;v[1]+=(-.006 if is_top else .005);mapping[i]=add(v,i,.97,True)
            for key in boundary:
                u,v=orientation[key];tri.extend([(v,u,mapping[u]),(v,mapping[u],mapping[v])])
        # One real, raised diagonal overlap strip, sharing this draw/material.
        wrap=BVHTree.FromPolygons([Vector(v) for v in p],old.array(old.primitive(name)['indices']).reshape(-1,3).tolist(),all_triangles=True)
        start=len(p)+len(extra);rows=10 if level==0 else 6 if level==1 else 4;cols=3
        for r in range(rows):
            f=.025+.97*r/(rows-1);y=lo+span*f;center=math.pi*.5+.23*(1-f)
            for c in range(cols):
                angle=center+(c/(cols-1)-.5)*.24;d=Vector((math.cos(angle),0,math.sin(angle)));hit=wrap.ray_cast(Vector((0,y,-.005)),d,.7)[0]
                if hit is None:raise RuntimeError('Overlap missed fitted wrap')
                position=np.array(hit+d*(.0055+.002*math.sin(c*math.pi/(cols-1))),dtype='<f4');near=int(np.argmin(np.linalg.norm(p-position,axis=1)));add(position,near,.985)
        for r in range(rows-1):
            for c in range(cols-1):i=start+r*cols+c;tri.extend([(i,i+cols,i+1),(i+1,i+cols,i+cols+1)])
        for k in arrays:arrays[k]=np.concatenate((arrays[k],np.asarray([v[k] for v in extra],dtype=arrays[k].dtype)))
        primitive['attributes']={}
        for k,array in arrays.items():
            typ={2:'VEC2',3:'VEC3',4:'VEC4'}[array.shape[1]];component=5126 if array.dtype.kind=='f' else 5121 if array.dtype.itemsize==1 else 5123
            primitive['attributes'][k]=g.append(array,typ,component,k=='COLOR_0' and array.dtype.kind!='f')
        primitive['indices']=g.append(np.asarray(tri,dtype='<u2').reshape(-1,1),'SCALAR',5123,target=34963);normals(g,name)
        restored=restore_exposed_skin(g,reference,sex);g.compact()
        temporary=file.with_suffix('.new.glb');g.save(temporary);temporary.replace(file)
        bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(file),merge_vertices=True);bpy.context.preferences.filepaths.save_version=0
        blend=OUT/f'{sex}-lod{level}.blend';bpy.ops.wm.save_as_mainfile(filepath=str(blend))
        reports.append({'sex':sex,'level':level,'file':file.relative_to(ROOT).as_posix(),'sourceSha256':hashlib.sha256((ROOT/BASE[file.relative_to(ROOT).as_posix()]).read_bytes()).hexdigest(),'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'blend':blend.relative_to(ROOT).as_posix(),'beforeVertices':len(p),'afterVertices':len(arrays['POSITION']),'beforeTriangles':len(old.array(old.primitive(name)['indices']))//3,'afterTriangles':len(tri),'hemY':lo,'waistY':hi,'maxInfluences':4,'restoredBodyTriangleIds':restored})
manifest=json.loads((ROOT/BASE[(FOLDER/'manifest.json').relative_to(ROOT).as_posix()]).read_text())
for item in manifest['assets']:
    file=FOLDER/item['fileName'];g=Glb(file);item['bytes']=file.stat().st_size;item['triangles']=sum(len(g.array(p['indices']))//3 for m in g.j['meshes'] for p in m['primitives'])
manifest['garmentFinish']={'strategy':'Offline folds/turned hems/overlap with fitted four-weight existing-bone skinning; no runtime cloth or corrective modifier','source':'content/source-assets/garment-finish','newBones':0,'newDraws':0}
(FOLDER/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',newline='\n')
lods=json.loads((ROOT/BASE[(FOLDER/'crowd/manifest.json').relative_to(ROOT).as_posix()]).read_text())
for item in lods['assets']:
    report=next(r for r in reports if r['sex']==item['sex'] and r['level']==item['level']);g=Glb(ROOT/item['file']);item['sourceSha256']=hashlib.sha256((FOLDER/f"hero_{item['sex']}.glb").read_bytes()).hexdigest();item['sha256']=report['sha256'];item['blend']=report['blend'];item['afterTriangles']=sum(len(g.array(p['indices']))//3 for m in g.j['meshes'] for p in m['primitives'])
(FOLDER/'crowd/manifest.json').write_text(json.dumps(lods,indent=2)+'\n',newline='\n')
(OUT/'authoring.json').write_text(json.dumps({'runtimeExport':'glTF skinned rest mesh, existing163-bone rig, at most4 garment weights; atlas reuses those bones. No arbitrary simulated vertex motion is claimed.','assets':reports},indent=2)+'\n',newline='\n')
print(json.dumps(reports,indent=2),flush=True)


