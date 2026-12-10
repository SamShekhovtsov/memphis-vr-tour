import fs from 'node:fs';import assert from 'node:assert/strict';import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex'),read=f=>fs.readFileSync(f),json=f=>JSON.parse(read(f));
const r=json('content/scene-data/garment-finish.revision.json'),index=json('content/source-assets/garment-finish-baseline/index.json'),locked=json('content/source-assets/garment-finish-baseline/locked.json');
assert.deepEqual(Object.keys(r.files).sort(),Object.keys(index).sort());assert.equal(Object.keys(index).length,16);
for(const[f,v]of Object.entries(r.files)){assert.equal(v.baseline,index[f]);assert.equal(sha(read(f)),v.afterRaw,f);assert.equal(sha(read(v.baseline)),v.beforeRaw,v.baseline);}
for(const[f,h]of Object.entries(r.artifacts))assert.equal(sha(read(f)),h,f);
for(const[f,h]of Object.entries(locked))assert.equal(sha(read(f)),h,'Locked source/data/asset changed: '+f);
const scene='apps/web-tour/src/scene/MemphisWhiteWallsScene.ts';assert.ok(read(scene).equals(read(index[scene])),'Camera/navigation/scene changes prohibited');
function glb(f){const b=read(f),n=b.readUInt32LE(12),j=JSON.parse(b.subarray(20,20+n)),bin=b.subarray(28+n);const array=i=>{const a=j.accessors[i],v=j.bufferViews[a.bufferView],w={SCALAR:1,VEC2:2,VEC3:3,VEC4:4,MAT4:16}[a.type],size={5126:4,5125:4,5123:2,5121:1}[a.componentType];assert.ok(!v.byteStride);return Array.from({length:a.count},(_,row)=>Array.from({length:w},(_,k)=>{const p=(v.byteOffset??0)+(a.byteOffset??0)+(row*w+k)*size;return a.componentType===5126?bin.readFloatLE(p):size===4?bin.readUInt32LE(p):size===2?bin.readUInt16LE(p):bin[p];}));};return{j,array,primitive:name=>j.meshes.find(m=>m.name===name).primitives[0]};}
const authored=json('content/source-assets/garment-finish/authoring.json').assets,art=json('content/source-assets/characters/character-art-audit.json');assert.equal(authored.length,6);
for(const item of authored){
 assert.equal(sha(read(item.file)),item.sha256);const a=glb(item.file),b=glb(index[item.file]),ref=glb('content/source-assets/characters/character-art-reference-'+item.sex+'.glb');
 for(const k of ['nodes','scenes','scene','materials','textures','images'])assert.deepEqual(a.j[k],b.j[k],k);
 assert.deepEqual(a.j.skins.map(s=>({...s,inverseBindMatrices:0})),b.j.skins.map(s=>({...s,inverseBindMatrices:0})));
 assert.deepEqual(a.array(a.j.skins[0].inverseBindMatrices),b.array(b.j.skins[0].inverseBindMatrices));assert.equal(a.j.meshes.length,b.j.meshes.length);
 for(const mesh of b.j.meshes){const name=mesh.name,ap=a.primitive(name),bp=b.primitive(name);
  assert.equal(ap.material,bp.material);
  if(!['wrapped-linen','linen-bodice'].includes(name)){
   for(const[k,i]of Object.entries(bp.attributes)){const before=b.array(i),after=a.array(ap.attributes[k]);assert.deepEqual(after.slice(0,before.length),before,name+' original '+k);if(name!=='base')assert.equal(after.length,before.length);}
   const before=b.array(bp.indices),after=a.array(ap.indices);assert.deepEqual(after.slice(0,before.length),before);if(name!=='base')assert.equal(after.length,before.length);
   else{assert.equal(after.length-before.length,item.restoredBodyTriangleIds.length*3);const removed=new Set(art.find(v=>v.sex===item.sex).concealedBodyTriangleIds);for(const id of item.restoredBodyTriangleIds)assert.ok(removed.has(id),'Only restore previously concealed source triangles');
    const source=ref.array(ref.primitive('base').indices).flat(),positions=a.array(ap.attributes.POSITION),sourcePos=ref.array(ref.primitive('base').attributes.POSITION);let cursor=before.length;
    for(const id of item.restoredBodyTriangleIds)for(const vertex of source.slice(id*3,id*3+3)){assert.deepEqual(positions[after[cursor++][0]],sourcePos[vertex]);}
   }
  }else{
   assert.ok(Object.keys(ap.attributes).filter(k=>/^JOINTS_|^WEIGHTS_/.test(k)).every(k=>k.endsWith('_0')),'Four garment influences only');
   for(const w of a.array(ap.attributes.WEIGHTS_0))assert.ok(w.every(v=>v>=0)&&Math.abs(w.reduce((s,v)=>s+v,0)-1)<1e-5);
   for(const n of a.array(ap.attributes.NORMAL))assert.ok(Math.abs(Math.hypot(...n)-1)<.02);
   if(name==='wrapped-linen'){const p=a.array(ap.attributes.POSITION);assert.ok(Math.abs(Math.min(...p.map(v=>v[1]))-item.hemY)<1e-5);assert.equal(a.array(ap.indices).length,item.afterTriangles*3);assert.ok(item.afterTriangles>item.beforeTriangles);}
  }
 }
}
const audit=json('content/source-assets/garment-finish/pose-audit.json');assert.equal(audit.length,6);
for(const v of audit){assert.ok(v.actualAtlasPoses>=83);assert.equal(v.coverageMisses.length,0);assert.ok(v.minimumSectionAreaRatio>.72);assert.ok(v.maximumEdgeStretchRatio<2);assert.ok(v.minimumTriangleAreaRatio>.035);}
let tier=read('apps/web-tour/src/scene/RenderingTiers.ts').toString();
tier=tier.replace(', Color3, HemisphericLight, DirectionalLight','');
const block=`    // One shared calibration across the tour; reuse the existing light count,
    // irradiance maps and contact-shadow pass rather than adding fill lights.
    if (sky instanceof HemisphericLight) {
      sky.diffuse = Color3.FromHexString(finish.peopleSkyColor);
      sky.groundColor = Color3.FromHexString(finish.peopleGroundColor);
    }
    const peopleSun = scene.getLightByName("lowGoldSun");
    if (peopleSun instanceof DirectionalLight) peopleSun.diffuse = Color3.FromHexString(finish.peopleSunColor);
`;assert.equal(tier.split(block).length,2);tier=tier.replace(block,'');assert.equal(tier,read(index['apps/web-tour/src/scene/RenderingTiers.ts']).toString().replaceAll('\r\n','\n'));
const finish=json('content/scene-data/hero-street.finish-lighting.json'),before=json(index['content/scene-data/hero-street.finish-lighting.json']);assert.deepEqual(finish.bake,before.bake);assert.deepEqual(finish.rollout,before.rollout);assert.equal(finish.fogDensity,before.fogDensity);assert.ok(finish.skyFillIntensity<=1.05&&finish.exposure<=1.2);
console.log(`Garment finish passed: six skinned LOD assets, >=83 actual poses each, original rig/material/draw topology, ${Object.keys(locked).length} source/data assets locked; existing lights only`);

