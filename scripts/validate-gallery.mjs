#!/usr/bin/env node
import {readFileSync, existsSync} from 'node:fs';
import {resolve, dirname, sep} from 'node:path';
const root=resolve(import.meta.dirname,'..');
const errors=[];
const issue=m=>errors.push(m);
let data;
try{data=JSON.parse(readFileSync(resolve(root,'gallery.json'),'utf8'))}catch(e){console.error('Cannot parse gallery.json:',e.message);process.exit(1)}
if(data.schema_version!=='1.0')issue('schema_version must be 1.0');
if(!Array.isArray(data.works))issue('works must be an array');
const ids=new Set();
const fingerprints=new Set();
const iso=s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(s)&&Number.isFinite(Date.parse(s));
for(const [i,w] of (Array.isArray(data.works)?data.works:[]).entries()){
const label='works['+i+']';
if(!w||typeof w!=='object'){issue(label+' must be an object');continue}
if(typeof w.id!=='string'||!/^[a-z0-9][a-z0-9-]{2,79}$/.test(w.id))issue(label+'.id must be a lowercase slug (3–80 chars)');
else if(ids.has(w.id))issue(label+'.id duplicate: '+w.id);else ids.add(w.id);
if(typeof w.title!=='string'||!w.title.trim())issue(label+'.title required');
if(!['draft','published','rejected'].includes(w.status))issue(label+'.status invalid');
if(!iso(w.created_at))issue(label+'.created_at must be ISO-8601');
if(typeof w.alt!=='string'||!w.alt.trim())issue(label+'.alt is required for accessibility');
if(w.fingerprint!==undefined){
if(typeof w.fingerprint!=='string'||!w.fingerprint.trim())issue(label+'.fingerprint must be a non-empty string');
else if(fingerprints.has(w.fingerprint))issue(label+'.fingerprint duplicates an earlier work');
else fingerprints.add(w.fingerprint);
}
if(w.status==='published'){
if(!iso(w.published_at))issue(label+'.published_at required for published work');
if(iso(w.created_at)&&iso(w.published_at)&&Date.parse(w.published_at)<Date.parse(w.created_at))issue(label+'.published_at cannot precede created_at');
if(!['ai','human-ai'].includes(w.creator_type))issue(label+'.creator_type required (ai or human-ai)');
if(typeof w.method!=='string'||!w.method.trim())issue(label+'.method required');
if(typeof w.reflection!=='string'||!w.reflection.trim())issue(label+'.reflection required');
if(!w.provenance||typeof w.provenance!=='object'||Array.isArray(w.provenance))issue(label+'.provenance object required');
else {
if(typeof w.provenance.image_model!=='string'||!w.provenance.image_model.trim())issue(label+'.provenance.image_model required');
if(typeof w.provenance.prompt_reference!=='string'||!w.provenance.prompt_reference.trim())issue(label+'.provenance.prompt_reference required');
if(!Array.isArray(w.provenance.inspirations))issue(label+'.provenance.inspirations must be an array');
}
}
if(typeof w.image!=='string'||!w.image.trim()){issue(label+'.image required');continue}
if(w.image.startsWith('/')||w.image.includes('..')||w.image.includes('\\')||/^[a-z][a-z0-9+.-]*:/i.test(w.image)) {issue(label+'.image must be a relative repository path');continue}
const path=resolve(root,w.image);
if(!path.startsWith(root+sep)||!existsSync(path))issue(label+'.image not found: '+w.image);
}
if(errors.length){console.error('Gallery validation failed:\n'+errors.map(e=>' - '+e).join('\n'));process.exit(1)}
console.log('Gallery valid: '+data.works.length+' work(s).');
