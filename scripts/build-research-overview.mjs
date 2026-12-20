// Build a small public overview from all completed exploration records.
// Version directories can copy earlier records; deduplicate by stable investigation ID.
// Do not infer substantive findings from volume or promote a pilot to a conclusion.
import { readdirSync, readFileSync, writeFileSync, existsSync } from 'node:fs';
import { join } from 'node:path';
const root=process.cwd();
const read=p=>JSON.parse(readFileSync(join(root,p),'utf8'));
const legacy=read('perception.json');
const seen=new Set((legacy.experiments||[]).filter(x=>x.id).map(x=>x.id));
const checkpoints=[];
const states=[];
let latestRecord=(legacy.experiments||[]).map(x=>x.created_at||'').sort().at(-1)||'';
for(const e of readdirSync(root,{withFileTypes:true}).filter(x=>x.isDirectory()&&/^v\d+(?:\.\d+)*$/.test(x.name)).sort((a,b)=>a.name.localeCompare(b.name,undefined,{numeric:true}))){
 const statePath=e.name+'/state.json',evaluationPath=e.name+'/evaluations.json';
 if(!existsSync(join(root,statePath)))continue;
 const s=read(statePath); let completed=0;
 for(const i of s.investigations||[]){if(i.status!=='completed'||!i.id)continue;seen.add(i.id);completed++;if(i.completed_at&&i.completed_at>latestRecord)latestRecord=i.completed_at;}
 states.push({path:statePath,protocol:s.protocol_version,completed});
 if(!existsSync(join(root,evaluationPath)))continue;
 const ev=read(evaluationPath);
 for(const c of ev.checkpoints||[]){if(!Array.isArray(c.dimensions)||!c.at)continue;checkpoints.push({path:evaluationPath,key:c.key,protocol:c.protocol_version||ev.protocol_version,count:c.count,at:c.at,model:c.evaluator?.model,source_sha:c.source_sha,summary:c.summary,limitations:c.limitations,dimensions:c.dimensions});}
}
checkpoints.sort((a,b)=>String(a.at).localeCompare(String(b.at)));
const overview={schema_version:1,total_recorded:seen.size,last_recorded_at:latestRecord,latest_evaluation_at:checkpoints.at(-1)?.at||null,states,checkpoints};
writeFileSync(join(root,'research-overview.json'),JSON.stringify(overview,null,2)+'\n');
console.log('Unique recorded explorations:',overview.total_recorded);
