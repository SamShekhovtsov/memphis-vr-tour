import fs from 'node:fs';import assert from 'node:assert/strict';import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex'),file='content/scene-data/garment-finish.revision.json';
export const garmentRevision=fs.existsSync(file)?JSON.parse(fs.readFileSync(file)):null;
export function garmentExpected(f,previous,normalized=false){const r=garmentRevision?.files[f];if(!r)return previous;assert.equal(previous,normalized?r.before:r.beforeRaw,'Garment finish baseline mismatch: '+f);return normalized?r.after:r.afterRaw;}
export function garmentRead(f){const r=garmentRevision?.files[f];if(!r)return fs.readFileSync(f);assert.equal(sha(fs.readFileSync(f)),r.afterRaw,'Unrecorded garment/lighting finish: '+f);const b=fs.readFileSync(r.baseline);assert.equal(sha(b),r.beforeRaw,'Immutable finish baseline changed: '+f);return b;}
