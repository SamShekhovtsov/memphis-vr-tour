import fs from 'node:fs';import assert from 'node:assert/strict';import {execFileSync} from 'node:child_process';
const index=JSON.parse(fs.readFileSync('content/source-assets/garment-finish-baseline/index.json'));
const files=Object.keys(index).filter(f=>f.endsWith('.glb')||f.endsWith('/manifest.json')||f.includes('hero-street.')||f.endsWith('RenderingTiers.ts'));
const originals=new Map([...files,'apps/web-tour/src/main.ts','apps/web-tour/src/scene/MemphisWhiteWallsScene.ts'].map(f=>[f,fs.readFileSync(f)]));
const label=process.argv.find(a=>a.startsWith('--label='))?.slice(8)??'garment-finish';assert.match(label,/^[a-z0-9-]+$/);
fs.mkdirSync('docs/design/performance/garment-finish',{recursive:true});
const temp=`tools/.garment-benchmark-${process.pid}.mjs`;
let harness=fs.readFileSync('tools/benchmark-rendering.mjs','utf8');
const anchor="import {execFileSync} from 'node:child_process';";assert.equal(harness.split(anchor).length,2);
harness=harness.replace(anchor,"import {execFileSync as nativeExecFileSync} from 'node:child_process';");
const hook=`
const garmentIndex=JSON.parse(fs.readFileSync('content/source-assets/garment-finish-baseline/index.json'));
const garmentFiles=${JSON.stringify(files)};
const garmentFinal=new Map(garmentFiles.map(f=>[f,fs.readFileSync(f)])),garmentPhases=[];
function execFileSync(file,args,options){
 if(file===process.execPath&&args[0]==='tools/capture-hero-shot.mjs'){
  const before=/-before-\\d+$/.test(args[1]);
  for(const f of garmentFiles){const lighting=f.includes('hero-street.')||f.endsWith('RenderingTiers.ts');fs.writeFileSync(f,before||(process.env.GARMENT_STAGE==='garments'&&lighting)?fs.readFileSync(garmentIndex[f]):garmentFinal.get(f));}
  garmentPhases.push({label:args[1],phase:before?'before':'after',files:Object.fromEntries(garmentFiles.map(f=>[f,createHash('sha256').update(fs.readFileSync(f)).digest('hex')]))});
  fs.writeFileSync(process.env.GARMENT_PHASE_LOG,JSON.stringify(garmentPhases,null,2)+'\\n');
  args=args.filter(a=>!['--legacy-render-perf','--legacy-intelligence'].includes(a));
 }
 return nativeExecFileSync(file,args,options);
}
`;
try{fs.writeFileSync(temp,hook+harness);execFileSync(process.execPath,[temp,...process.argv.slice(2)],{stdio:'inherit',env:{...process.env,GARMENT_STAGE:process.argv.includes('--garments-only')?'garments':'final',GARMENT_PHASE_LOG:'docs/design/performance/garment-finish/'+label+'-phases.json'}});}
finally{for(const[f,b]of originals)fs.writeFileSync(f,b);if(fs.existsSync(temp))fs.unlinkSync(temp);console.log('Final garment assets and instrumented sources restored');}
