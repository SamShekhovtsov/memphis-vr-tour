import {execFileSync} from 'node:child_process';
const blender=process.env.BLENDER_BIN??'C:/Program Files/Blender Foundation/Blender 5.1/blender.exe';
for(const script of ['test_garment_geometry.py','author_garment_finish.py','audit_garment_finish.py'])execFileSync(blender,['--background','--python-exit-code','1','--python','tools/blender/'+script],{stdio:'inherit'});
execFileSync(process.execPath,['tools/record-garment-finish.mjs'],{stdio:'inherit'});
execFileSync(process.execPath,['tools/validate-garment-finish.mjs'],{stdio:'inherit'});
