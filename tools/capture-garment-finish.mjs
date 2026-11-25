import fs from 'node:fs';import {execFileSync} from 'node:child_process';
const index=JSON.parse(fs.readFileSync('content/source-assets/garment-finish-baseline/index.json'));
const files=Object.keys(index).filter(f=>f.endsWith('.glb')||f.endsWith('/manifest.json')||f.includes('hero-street.')||f.endsWith('RenderingTiers.ts'));
const current=new Map(files.map(f=>[f,fs.readFileSync(f)]));const phase=process.argv.find(a=>a.startsWith('--phase='))?.slice(8)??'after';
if(!['before','garments','after'].includes(phase))throw Error('Unknown phase');
try{for(const f of files)if(phase==='before'||phase==='garments'&&(f.includes('hero-street.')||f.endsWith('RenderingTiers.ts')))fs.writeFileSync(f,fs.readFileSync(index[f]));
 execFileSync(process.execPath,['tools/capture-hero-shot.mjs',...process.argv.slice(2).filter(a=>!a.startsWith('--phase='))],{stdio:'inherit'});
}finally{for(const[f,b]of current)fs.writeFileSync(f,b);}
