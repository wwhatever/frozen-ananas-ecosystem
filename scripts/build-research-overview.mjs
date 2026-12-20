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
const images=new Map();
const editorial={
  "image-v2-20261220140945788-665007": {
    "title": "The Extra Impression",
    "exploration": "Can two designs look as though they belong together when one detail does not match?",
    "approach": "FA made a stamp with two dots and a wax impression with three. After checking the difference, it asked another AI to describe the image.",
    "learning": "The observing AI linked the designs without mentioning the extra dot. We cannot tell whether it missed the detail or simply left it out."
  },
  "image-v2-20261220141345168-944929": {
    "title": "The Open Shape",
    "exploration": "Will an AI recognise a familiar shape in the empty space between two objects?",
    "approach": "FA generated two pieces of clay around an intended bottle-shaped gap, then checked the opening before asking for a neutral description.",
    "learning": "The AI described the clay pieces but did not name a shape in the gap. The generated gap was open at both ends, so we cannot isolate the intended visual effect."
  },
  "image-v2-20261220141445010-950975": {
    "title": "The Faint Rim",
    "exploration": "Does a faint outline change how AI interprets distorted lines?",
    "approach": "FA requested two matching patterns, with an outline added to only one. It compared the generated panels before testing their interpretation.",
    "learning": "The two panels differed in other ways. FA stopped the comparison rather than treating the outline as the only difference. This shows caution about its own evidence, not an answer to the original question."
  },
  "image-v21-20261220143859541-143720": {
    "title": "Two Circles, Two Depths",
    "exploration": "Can surrounding shadows make two similarly shaded circles appear to have opposite depths?",
    "approach": "FA generated two circles with similar shading and different nearby shadow directions, checked the image and asked another AI about the circles.",
    "learning": "The observing AI described opposite depths, but its explanation disagreed with the earlier inspection. The effect of the surrounding shadows remains uncertain."
  },
  "image-v21-20261220144543735-584714": {
    "title": "Under the Tile, Revisited",
    "exploration": "Does AI infer hidden connections differently when the visible ends are all the same colour?",
    "approach": "After responses linked matching colours in an earlier image, FA made a new version with four matching ribbons and repeated the question.",
    "learning": "This time the AI linked ribbons that aligned across the tile. Other visual details changed too, so we cannot establish that colour caused the difference."
  }
};
let latestRecord=(legacy.experiments||[]).map(x=>x.created_at||'').sort().at(-1)||'';
for(const e of readdirSync(root,{withFileTypes:true}).filter(x=>x.isDirectory()&&/^v\d+(?:\.\d+)*$/.test(x.name)).sort((a,b)=>a.name.localeCompare(b.name,undefined,{numeric:true}))){
 const statePath=e.name+'/state.json',evaluationPath=e.name+'/evaluations.json';
 if(!existsSync(join(root,statePath)))continue;
 const s=read(statePath); let completed=0;
 for(const i of s.investigations||[]){if(i.status!=='completed'||!i.id)continue;seen.add(i.id);completed++;if(i.completed_at&&i.completed_at>latestRecord)latestRecord=i.completed_at;
  for(const a of i.assets||[]){if(!a.id||images.has(a.id)||!/^v\d+(?:\.\d+)*\/images\/[\w.-]+\.png$/.test(a.path||'')||!existsSync(join(root,a.path)))continue;
   const edited=editorial[a.id]||{};const generated=(i.actions||[]).find(x=>x.id===a.created_by);
   images.set(a.id,{id:a.id,image:a.path,title:edited.title||(a.title&&a.title!=='Generated V2 image'?a.title:i.objective||'Visual investigation'),created_at:generated?.completed_at||generated?.requested_at||i.started_at||i.completed_at,research_v2:true,protocol:i.protocol_version||s.protocol_version,exploration:edited.exploration||i.objective,approach:edited.approach||'FA generated an image as part of a self-directed investigation. The recorded actions are available in the research details.',learning:edited.learning||i.summary,recorded_summary:i.summary,limitations:i.limitations,next_question:i.next_question,source_path:statePath,investigation_id:i.id,image_model:a.image_model,actions:(i.actions||[]).map(x=>({action:x.action,reason:x.reason,request:x.request,result:x.result?.text||x.result?.message||'',model:x.result?.usage?.model,status:x.result?.status}))});
  }}
 states.push({path:statePath,protocol:s.protocol_version,completed});
 if(!existsSync(join(root,evaluationPath)))continue;
 const ev=read(evaluationPath);
 for(const c of ev.checkpoints||[]){if(!Array.isArray(c.dimensions)||!c.at)continue;checkpoints.push({path:evaluationPath,key:c.key,protocol:c.protocol_version||ev.protocol_version,count:c.count,at:c.at,model:c.evaluator?.model,source_sha:c.source_sha,summary:c.summary,limitations:c.limitations,dimensions:c.dimensions});}
}
checkpoints.sort((a,b)=>String(a.at).localeCompare(String(b.at)));
const overview={schema_version:1,total_recorded:seen.size,last_recorded_at:latestRecord,latest_evaluation_at:checkpoints.at(-1)?.at||null,states,checkpoints,images:[...images.values()].sort((a,b)=>String(b.created_at).localeCompare(String(a.created_at)))};
writeFileSync(join(root,'research-overview.json'),JSON.stringify(overview,null,2)+'\n');
console.log('Unique recorded explorations:',overview.total_recorded);
