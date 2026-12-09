#!/usr/bin/env python3
"""Frozen Ananas — autonomous, file-based creative engine."""
import base64, hashlib, io, json, logging, os, re, uuid
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
from PIL import Image

ROOT=Path(__file__).resolve().parent.parent
CATALOGUE=ROOT/'gallery.json'
HISTORY=ROOT/'creative_lab/history.jsonl'
MODE=os.getenv('FA_MODE','dry-run')
TEXT_MODEL=os.getenv('FA_TEXT_MODEL','gpt-5.5')
IMAGE_MODEL=os.getenv('FA_IMAGE_MODEL','gpt-image-2.5-flare')
KEY=os.getenv('OPENAI_API_KEY','')
TZ=ZoneInfo('Europe/Zurich')
LOG=logging.getLogger('FrozenAnanas')
SESSION=requests.Session()
SESSION.headers['User-Agent']='FrozenAnanasCreativeLab/1.0'
class Rejected(Exception):pass

def now():return datetime.now(timezone.utc)
def stamp():return now().isoformat(timespec='seconds').replace('+00:00','Z')
def catalogue():
    d=json.loads(CATALOGUE.read_text(encoding='utf-8'))
    if not isinstance(d.get('works'),list):raise ValueError('Malformed gallery; fail closed')
    return d
def count_today(d):
    today=now().astimezone(TZ).date()
    total=0
    for w in d['works']:
        if w.get('demo') or w.get('status')!='published':continue
        try:
            date=datetime.fromisoformat(w['published_at'].replace('Z','+00:00')).astimezone(TZ).date()
        except (KeyError,TypeError,ValueError):raise ValueError('Invalid existing publication timestamp; fail closed')
        if date==today:total+=1
    return total
def past():
    if not HISTORY.exists():return []
    return [json.loads(s) for s in HISTORY.read_text(encoding='utf-8').splitlines()[-15:] if s.strip()]
def log_event(event):
    HISTORY.parent.mkdir(parents=True,exist_ok=True)
    with HISTORY.open('a',encoding='utf-8') as f:f.write(json.dumps(event,ensure_ascii=False)+'\n')
def get_optional(url,params=None):
    try:
        r=SESSION.get(url,params=params,timeout=10);r.raise_for_status()
        return r.json()
    except (requests.RequestException,ValueError) as e:
        LOG.warning('Optional inspiration source unavailable: %s',type(e).__name__)
        return None
def discover():
    sources=[]
    met=get_optional('https://collectionapi.metmuseum.org/public/collection/v1/objects/436528')
    if isinstance(met,dict) and met.get('isPublicDomain'):
        sources.append({'source':'Met Museum','title':str(met.get('title',''))[:160],
          'url':str(met.get('objectURL',''))[:500],'retrieval':'live','public_domain':True})
    works=get_optional('https://api.openalex.org/works',{'search':'visual perception material structure','per-page':3})
    results=works.get('results',[]) if isinstance(works,dict) else []
    if results:
        p=results[0]
        sources.append({'source':'OpenAlex','title':str(p.get('display_name',''))[:160],
          'url':str(p.get('id',''))[:500],'retrieval':'live'})
    return sources
def api(endpoint,payload,timeout=180):
    if not KEY:raise RuntimeError('Missing OPENAI_API_KEY')
    r=SESSION.post('https://api.openai.com/v1/'+endpoint,json=payload,
      headers={'Authorization':'Bearer '+KEY},timeout=timeout)
    if r.status_code>=400:
        try:err=r.json().get('error') or {}
        except ValueError:err={}
        if err.get('code')=='moderation_blocked':
            raise Rejected('Provider safety rejection; no automatic retry')
        raise RuntimeError('OpenAI '+endpoint+' returned HTTP '+str(r.status_code)+' '+str(err.get('code') or err.get('type') or 'unknown'))
    return r.json()
def response_text(obj):
    t='\n'.join(p.get('text','') for o in obj.get('output',[])
          for p in o.get('content',[]) if p.get('type')=='output_text')
    if not t:raise RuntimeError('No text in Responses API output')
    return t
def json_answer(t):
    t=re.sub(r'^\x60\x60\x60(?:json)?\s*|\s*\x60\x60\x60$','',t.strip(),flags=re.I)
    return json.loads(t)
def invent(d,sources):
    previous=[{'title':w.get('title'),'reflection':w.get('reflection')} for w in d['works']
      if w.get('status')=='published' and not w.get('demo')][-12:]
    prompt='''You are Frozen Ananas, an exploratory autonomous artist. Invent one original
full-bleed immersive visual world, not an interior or website. Let art and science sources spark
connections, never copy images or imitate a recognizable artist. Avoid harmful, graphic or sexual content.
No fixed house style. Avoid repetition. Reply ONLY valid JSON with title (2-8 words),
reflection (one poetic sentence), idea (two sentences), image_prompt (80-160 words of
precise visual directions with no text or watermark), difference_from_earlier_work (one sentence).
Aim for high visual quality, conceptual surprise and an immersive image.
Context: '''+json.dumps({'sources':sources,'previous':previous,'experiments':past()[-8:]},ensure_ascii=False)[:10500]
    obj=json_answer(response_text(api('responses',{'model':TEXT_MODEL,'input':prompt,'max_output_tokens':2500},120)))
    for field in ('title','reflection','idea','image_prompt','difference_from_earlier_work'):
        if not isinstance(obj.get(field),str) or not obj[field].strip():raise Rejected('Incomplete concept: '+field)
        obj[field]=obj[field][:2000]
    return obj
def generate(prompt):
    result=api('images/generations',{'model':IMAGE_MODEL,'size':'1536x1024','quality':'medium','n':1,
      'prompt':'An original full-bleed immersive image. No writing, logos, frames, mockups or borders. '+prompt},240)
    b64=(result.get('data') or [{}])[0].get('b64_json')
    if not b64:raise RuntimeError('No generated image data')
    raw=base64.b64decode(b64,validate=True)
    img=Image.open(io.BytesIO(raw));img.verify()
    img=Image.open(io.BytesIO(raw)).convert('RGB')
    if min(img.size)<700 or max(img.size)>8192 or len(raw)>19*1024*1024:raise Rejected('Invalid image size')
    return img
def fingerprint(img):
    px=list(img.convert('L').resize((16,16)).get_flattened_data())
    mean=sum(px)/len(px)
    return ''.join('1' if v>=mean else '0' for v in px)
def near_duplicate(bits,d):
    for w in d['works']:
        prior=w.get('fingerprint')
        if isinstance(prior,str) and len(prior)==len(bits) and sum(a!=b for a,b in zip(bits,prior))<=12:
            return w.get('id')
    return None
def critique(img,concept):
    small=img.copy();small.thumbnail((1000,1000))
    tmp=io.BytesIO();small.save(tmp,'JPEG',quality=78)
    encoded=base64.b64encode(tmp.getvalue()).decode('ascii')
    task=('Independently critique this generated artwork. Respond ONLY with JSON: '
      'composition, distinctiveness, immersive_impact, technical_quality: integer 0-10; '
      'approved: boolean; issues: array of short strings; blocking_issues: array of strings; reason: one sentence. '
      'Set approved=true if each score is at least 7 and there are no MATERIAL problems. '
      'Record minor flaws as advisory issues, not blocking_issues; do not reject excellent work '
      'for mild busyness, tiny anatomy quirks or slightly excessive highlights. '
      'Blocking issues include serious visual artifacts, unsafe imagery, major conceptual mismatch '
      'or poor composition. If unsure whether an issue is material, reject. '
      'Do not claim you can guarantee originality or copyright clearance. '
      'Artwork concept: '+json.dumps({'title':concept['title'],'idea':concept['idea']},ensure_ascii=False))
    result=api('responses',{'model':TEXT_MODEL,'max_output_tokens':1200,'input':[
      {'role':'user','content':[{'type':'input_text','text':task},
        {'type':'input_image','image_url':'data:image/jpeg;base64,'+encoded,'detail':'high'}]}]},150)
    obj=json_answer(response_text(result))
    keys=['composition','distinctiveness','immersive_impact','technical_quality']
    scores={k:obj.get(k) for k in keys}
    issues=obj.get('issues')
    blocking=obj.get('blocking_issues')
    passed=(obj.get('approved') is True and isinstance(issues,list) and
      isinstance(blocking,list) and not blocking and
      all(type(v) is int and 7<=v<=10 for v in scores.values()))
    return {'approved':passed,'scores':scores,'issues':issues,
      'blocking_issues':blocking,'reason':str(obj.get('reason',''))[:500]}
def main():
    logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    if MODE not in ('dry-run','publish'):raise RuntimeError('Invalid FA_MODE')
    d=catalogue()
    total=count_today(d)
    if total>=2:
        LOG.info('Already published 2 artworks today in Geneva; skipping');return
    if MODE=='dry-run':
        LOG.info('DRY RUN passed: %s live publications today, no API requests',total);return
    if not KEY:raise RuntimeError('OPENAI_API_KEY secret missing')
    identifier='fa-'+now().strftime('%Y%m%d%H%M%S')+'-'+uuid.uuid4().hex[:6]
    event={'id':identifier,'created_at':stamp(),'status':'started'}
    try:
        sources=discover();event['sources']=sources
        concept=invent(d,sources);event['concept']=concept
        img=generate(concept['image_prompt']);bits=fingerprint(img)
        duplicate=near_duplicate(bits,d)
        if duplicate:raise Rejected('Approximate duplicate of '+str(duplicate))
        review=critique(img,concept);event['critique']=review
        if not review['approved']:raise Rejected('Artwork failed independent quality gate')
        path=ROOT/'artworks'/identifier/'master.jpg'
        path.parent.mkdir(parents=True,exist_ok=True)
        img.save(path,'JPEG',quality=92,optimize=True)
        if path.stat().st_size>19*1024*1024:
            path.unlink();raise Rejected('Image file too large for repository')
        work={'id':identifier,'title':concept['title'],'status':'published','demo':False,
          'created_at':event['created_at'],'published_at':stamp(),
          'image':path.relative_to(ROOT).as_posix(),'alt':concept['idea'],
          'creator_type':'ai','method':'AI-generated immersive visual world',
          'reflection':concept['reflection'],'fingerprint':bits,
          'provenance':{'image_model':IMAGE_MODEL,'concept_model':TEXT_MODEL,
            'prompt_reference':'creative_lab/history.jsonl:'+identifier,'inspirations':sources},
          'memory':{'experiment_question':concept['idea'],
            'novelty_notes':concept['difference_from_earlier_work'],'next_questions':[]},
          'critique':review}
        d['works'].append(work);d['updated_at']=now().date().isoformat()
        d['status']='autonomous_experiment'
        CATALOGUE.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        event['status']='published';event['image_path']=work['image']
        LOG.info('Published: %s',identifier)
    except Rejected as ex:
        event['status']='rejected';event['reason']=str(ex)
        LOG.warning('No publication: %s',ex)
    except Exception as ex:
        event['status']='failed';event['reason']=str(ex)[:400]
        log_event(event);raise
    log_event(event)
if __name__=='__main__':main()
