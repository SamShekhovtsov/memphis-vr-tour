(async()=>{const {scene,people,life}=window.memphisDistrictQA;
 const encode=a=>{const b=new Uint8Array(a.buffer,a.byteOffset,a.byteLength);let s='';for(let i=0;i<b.length;i+=8192)s+=String.fromCharCode(...b.subarray(i,i+8192));return btoa(s);};
 const groups=[0,1].map(sex=>{
  const texture=scene.textures.find(t=>t.name==='crowd-pose-atlas-'+sex),data=texture.getInternalTexture()._bufferView;
  if(!(data instanceof Float32Array))throw Error('Expected retained RGBA32F pose atlas');
  const mesh=scene.meshes.find(m=>m.name.startsWith('crowd-source-'+sex+'-')&&m.material?.metadata?.family==='skin'),names=Array(mesh.skeleton.bones.length).fill(''),size=(names.length+1)*16;
  for(const bone of mesh.skeleton.bones)names[bone.getIndex()]=bone.name.replace(/^heroPerson-[^-]+-/,'');if(names.some(n=>!n))throw Error('Incomplete shader-indexed pose palette');
  const poses=[];for(let f=0;f<64;f+=8)poses.push({name:'walk-'+f,row:f});
  for(let f=0;f<64;f+=8)poses.push({name:'idle-'+f,row:6*64+f});
  for(let a=0;a<4;a++)for(let f=0;f<48;f+=4)poses.push({name:['inspect','work','rest','socialize'][a]+'-'+f,row:7*64+(a*4+3)*48+f});
  for(let a=0;a<4;a++)for(let f=0;f<48;f+=12)poses.push({name:'half-'+['inspect','work','rest','socialize'][a]+'-'+f,row:7*64+(a*4+1)*48+f});
  const packed=new Float32Array(poses.length*size);poses.forEach((p,i)=>packed.set(data.subarray(p.row*size,(p.row+1)*size),i*size));
  return {sex:sex===0?'female':'male',boneNames:names,matrixFloatsPerPose:size,poses,base64:encode(packed)};
 });
 for(const [actor,frames]of [[0,[40,65,120]],[1,[0,40,65,100,120]]]){
   const person=people[actor],mesh=person.root.getChildMeshes().find(m=>m.material?.metadata?.family==='skin'),skeleton=mesh.skeleton,group=groups[actor===0?0:1],poseNames=new Map(skeleton.bones.map(b=>[b.name.replace(/^heroPerson-[^-]+-/,''),b.getIndex()]));
   for(let f=0;f<=120;f++){
     person.root.metadata.workActive=true;life.contacts[actor].restore();person.update(4+f/60);life.contacts[actor].update(4+f/60);
     if(!frames.includes(f))continue;skeleton.prepare(true);const raw=skeleton.getTransformMatrices(mesh),row=new Float32Array(group.matrixFloatsPerPose);
     group.boneNames.forEach((name,i)=>{const j=poseNames.get(name);if(j===undefined||j<0)throw Error('Live pose lost bone '+name);row.set(raw.subarray(j*16,j*16+16),i*16);});row.set(raw.subarray(raw.length-16),row.length-16);
     group.poses.push({name:'live-'+person.role+'-'+f,row:null});group.live??=[];group.live.push(row);
   }
 }
 for(const g of groups){const bytes=Uint8Array.from(atob(g.base64),c=>c.charCodeAt(0)),original=new Float32Array(bytes.buffer),all=new Float32Array(g.poses.length*g.matrixFloatsPerPose);all.set(original);(g.live??[]).forEach((row,i)=>all.set(row,original.length+i*g.matrixFloatsPerPose));delete g.live;g.base64=encode(all);}
 return groups;})()
