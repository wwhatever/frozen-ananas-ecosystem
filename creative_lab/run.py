#!/usr/bin/env python3
"""Frozen Ananas — autonomous, file-based creative engine."""
import base64, hashlib, io, json, logging, os, re, uuid
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
from PIL import Image
from .discovery import discover as discover_sources

ROOT=Path(__file__).resolve().parent.parent
CATALOGUE=ROOT/'gallery.json'
HISTORY=ROOT/'creative_lab/history.jsonl'
MODE=os.getenv('FA_MODE','dry-run')
MANUAL=os.getenv('FA_MANUAL_REQUEST','false').lower()=='true'
OUTCOME=ROOT/'creative_lab/outcome.json'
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
def write_outcome(status, reason='', artwork_id=''):
    OUTCOME.write_text(json.dumps({'status':status,'reason':reason,'artwork_id':artwork_id},ensure_ascii=False)+'\n',encoding='utf-8')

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
No fixed house style. Avoid repetition. Avoid default AI-art spectacle, cinematic glow, generic surreal landscapes and shallow symbolism unless transformed in a genuinely unexpected way. Reply ONLY valid JSON with title (2-8 words),
reflection (one poetic sentence), idea (two sentences), image_prompt (80-160 words of
precise visual directions with no text or watermark), difference_from_earlier_work (one sentence), obvious_outputs (array of 2 likely generic model defaults this concept must avoid), conceptual_necessity (one sentence explaining why this visual form matters).
Draw a non-literal conceptual connection between at least two of the cited source domains. Do not imply that titles alone establish a research finding. Sources may be inspiration without direct depiction; do not recreate book text, paper figures, or museum images. Identify the connected source URLs in the idea where useful. Aim for high visual quality, conceptual surprise and an immersive image.
Context: '''+json.dumps({'sources':sources,'previous':previous,'experiments':past()[-8:]},ensure_ascii=False)[:10500]
    obj=json_answer(response_text(api('responses',{'model':TEXT_MODEL,'input':prompt,'max_output_tokens':2500},120)))
    for field in ('title','reflection','idea','image_prompt','difference_from_earlier_work','conceptual_necessity'):
        if not isinstance(obj.get(field),str) or not obj[field].strip():raise Rejected('Incomplete concept: '+field)
        obj[field]=obj[field][:2000]
    if not isinstance(obj.get('obvious_outputs'),list) or len(obj['obvious_outputs'])<2 or any(not isinstance(x,str) or not x.strip() for x in obj['obvious_outputs'][:2]):raise Rejected('Concept did not identify predictable defaults')
    obj['obvious_outputs']=obj['obvious_outputs'][:3]
    return obj
def preflight(concept, sources):
    """Cheap text-only concept evaluation before a single image request."""
    task=('Act as a strict independent art editor. Judge the proposed concept BEFORE image generation. '
      'Do not reward polished language, atmospheric spectacle, or vague metaphors. '
      'Respond ONLY as JSON with approved (boolean), conceptual_strength (integer 0-10), '
      'distinctiveness (integer 0-10), strongest_objection (string), '
      'concrete_surprise (string), unresolved_defaults (array of generic visual patterns the concept fails to transform), '
      'and source_connection (string). Reject generic worldbuilding, literal diagrams '
      'and concepts whose scientific or historical evidence is unsupported by source metadata. '
      'Approve ONLY if both scores >= 8, unresolved_defaults is empty, '
      'and the sources genuinely motivate the proposed visual form. When unsure, reject. '
      'No extra attempts. Candidate and sources: '+
      json.dumps({'concept':concept,'sources':sources},ensure_ascii=False)[:12000])
    result=json_answer(response_text(api('responses',
      {'model':TEXT_MODEL,'input':task,'max_output_tokens':1000},90)))
    valid=(result.get('approved') is True and
      type(result.get('conceptual_strength')) is int and result['conceptual_strength']>=8 and
      type(result.get('distinctiveness')) is int and result['distinctiveness']>=8 and
      isinstance(result.get('unresolved_defaults'),list) and not result['unresolved_defaults'] and
      isinstance(result.get('concrete_surprise'),str) and len(result['concrete_surprise'].strip())>=25 and
      isinstance(result.get('strongest_objection'),str) and len(result['strongest_objection'].strip())>=20 and
      isinstance(result.get('source_connection'),str) and len(result['source_connection'].strip())>=25)
    result['approved']=valid
    return result

def revise_concept(concept, review, sources):
    """One text-only revision; never retries image generation."""
    prompt=('Revise this rejected visual art proposal once to address the specific critical objections. '
      'Preserve the intended conceptual link between the cited source domains. '
      'Do not copy recognizable artworks or make unsupported scientific claims. '
      'Return ONLY valid JSON with title, reflection, idea, image_prompt, '
      'difference_from_earlier_work, obvious_outputs (at least 2), and conceptual_necessity. '
      'The image_prompt should be 80-160 words and describe one coherent original image. '
      'Do not simply inflate poetic language; make a concrete change in visual structure. '
      'Proposal and critique: '+json.dumps({'concept':concept,'review':review,'sources':sources},ensure_ascii=False)[:14000])
    obj=json_answer(response_text(api('responses',{'model':TEXT_MODEL,'input':prompt,'max_output_tokens':2500},120)))
    for field in ('title','reflection','idea','image_prompt','difference_from_earlier_work','conceptual_necessity'):
        if not isinstance(obj.get(field),str) or not obj[field].strip():raise Rejected('Incomplete revised concept: '+field)
        obj[field]=obj[field][:2000]
    if not isinstance(obj.get('obvious_outputs'),list) or len(obj['obvious_outputs'])<2 or any(not isinstance(v,str) or not v.strip() for v in obj['obvious_outputs'][:2]):
        raise Rejected('Revised concept failed to name predictable defaults')
    obj['obvious_outputs']=obj['obvious_outputs'][:3]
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
    task=('You are an independent ADVERSARIAL artistic editor, not a quality-control assistant. '
      'Critique the actual image against its concept and common model clichés. Respond ONLY JSON with '
      'composition, distinctiveness, immersive_impact, technical_quality, conceptual_strength: integers 0-10; '
      'approved: boolean; issues: array; blocking_issues: array; reason: short paragraph; '
      'predictable_elements: array of observed familiar motifs; unresolved_defaults: array of familiar motifs that remain artistically untransformed; surprise_evidence: one specific sentence; '
      'strongest_case_against: one specific sentence. '
      'Reject work that is merely attractive or technically excellent but aesthetically predictable, '
      'generic sci-fi/fantasy scenery, glossy spectacle, familiar aurora effects, or shallow symbolism, '
      'UNLESS the artwork transforms those conventions in a demonstrable and compelling way. '
      'A high technical score must never compensate for low originality or weak conceptual necessity. '
      'To approve, composition, immersive_impact and technical_quality must each be >=7, '
      'distinctiveness and conceptual_strength must each be >=8, and no blocking issues or unresolved '
      'obvious visual defaults can remain. If unsure, reject. '
      'A critique cannot prove external originality, copyright clearance, or absence of plagiarism. '
      'Concept: '+json.dumps({'title':concept['title'],'idea':concept['idea'],
      'obvious_outputs':concept['obvious_outputs'],
      'conceptual_necessity':concept['conceptual_necessity']},ensure_ascii=False))

    result=api('responses',{'model':TEXT_MODEL,'max_output_tokens':1200,'input':[
      {'role':'user','content':[{'type':'input_text','text':task},
        {'type':'input_image','image_url':'data:image/jpeg;base64,'+encoded,'detail':'high'}]}]},150)
    obj=json_answer(response_text(result))
    keys=['composition','distinctiveness','immersive_impact','technical_quality','conceptual_strength']
    scores={k:obj.get(k) for k in keys}
    issues=obj.get('issues')
    blocking=obj.get('blocking_issues')
    predictable=obj.get('predictable_elements')
    unresolved=obj.get('unresolved_defaults')
    surprise=obj.get('surprise_evidence')
    against=obj.get('strongest_case_against')
    passed=(obj.get('approved') is True and isinstance(issues,list) and
      isinstance(blocking,list) and not blocking and
      isinstance(predictable,list) and isinstance(unresolved,list) and not unresolved and
      isinstance(surprise,str) and len(surprise.strip())>=30 and
      isinstance(against,str) and len(against.strip())>=20 and
      all(type(v) is int and 0<=v<=10 for v in scores.values()) and
      scores['distinctiveness']>=8 and scores['conceptual_strength']>=8 and
      all(scores[k]>=7 for k in ('composition','immersive_impact','technical_quality')))
    return {'approved':passed,'scores':scores,'issues':issues,
      'blocking_issues':blocking,'predictable_elements':predictable,
      'unresolved_defaults':unresolved,
      'surprise_evidence':surprise,'strongest_case_against':against,
      'reason':str(obj.get('reason',''))[:500]}
def main():
    logging.basicConfig(level=logging.INFO,format='%(levelname)s %(message)s')
    if MODE not in ('dry-run','publish'):raise RuntimeError('Invalid FA_MODE')
    d=catalogue()
    write_outcome('started')
    total=count_today(d)
    if total>=2 and not MANUAL:
        LOG.info('Already published 2 artworks today in Geneva; skipping automatic attempt')
        write_outcome('skipped','Automatic daily publication cap reached');return
    if MODE=='dry-run':
        LOG.info('DRY RUN passed: %s live publications today, no API requests',total)
        write_outcome('dry_run','Validated without calling the paid API');return
    if not KEY:raise RuntimeError('OPENAI_API_KEY secret missing')
    # A single paid creative attempt per Geneva calendar day; prevent repeated failed image charges.
    today=now().astimezone(TZ).date()
    attempts=0
    for prior in past():
        try:
            started=datetime.fromisoformat(prior['created_at'].replace('Z','+00:00'))
            if started.astimezone(TZ).date()==today and prior.get('status') in ('published','rejected','failed'):
                attempts+=1
        except (KeyError,TypeError,ValueError):
            continue
    if attempts>=1 and not MANUAL:
        LOG.info('Daily cost guard: %s attempts already recorded; skipping automatic attempt',attempts)
        write_outcome('skipped','Automatic attempt quota reached');return
    if MANUAL:
        LOG.info('Explicit manual request: one creative attempt permitted; automatic daily limits bypassed')
    identifier='fa-'+now().strftime('%Y%m%d%H%M%S')+'-'+uuid.uuid4().hex[:6]
    event={'id':identifier,'created_at':stamp(),'status':'started'}
    try:
        sources,discovery=discover_sources(get_optional,past());event['sources']=sources
        event['discovery']=discovery
        if len({s.get('domain') for s in sources})<2:raise Rejected('Insufficient verified cross-disciplinary sources; do not invent provenance')
        concept=invent(d,sources);event['concept']=concept
        concept_review=preflight(concept,sources);event['preflight']=concept_review
        if not concept_review['approved']:
            LOG.info('First concept rejected; applying one text-only revision')
            concept=revise_concept(concept,concept_review,sources)
            event['revised_concept']=concept
            revised_review=preflight(concept,sources)
            event['revised_preflight']=revised_review
            if not revised_review['approved']:
                raise Rejected('Concept and single text-only revision rejected; no image API charge')
        img=generate(concept['image_prompt']);bits=fingerprint(img)
        duplicate=near_duplicate(bits,d)
        if duplicate:raise Rejected('Approximate duplicate of '+str(duplicate))
        review=critique(img,concept);event['critique']=review
        path=ROOT/'artworks'/identifier/'master.jpg'
        path.parent.mkdir(parents=True,exist_ok=True)
        img.save(path,'JPEG',quality=92,optimize=True)
        if path.stat().st_size>19*1024*1024:
            path.unlink();raise Rejected('Image file too large for repository')
        if not review['approved']:
            # Preserve a generated but unselected experiment in the public archive;
            # never show it as a featured or approved publication.
            candidate={'id':identifier,'title':concept['title'],'status':'rejected','demo':False,
              'created_at':event['created_at'],'published_at':stamp(),
              'image':path.relative_to(ROOT).as_posix(),'alt':concept['idea'],
              'creator_type':'ai','method':'AI-generated experimental candidate',
              'reflection':concept['reflection'],'fingerprint':bits,
              'provenance':{'image_model':IMAGE_MODEL,'concept_model':TEXT_MODEL,
                'prompt_reference':'creative_lab/history.jsonl:'+identifier,'inspirations':sources},
              'memory':{'experiment_question':concept['idea'],
                'novelty_notes':concept['difference_from_earlier_work'],'next_questions':[]},
              'critique':review,
              'curation':{'classification':'unselected_candidate','featured':False,
                'reviewed_at':stamp(),'editorial_note':'Generated image retained for transparency. Not selected for the featured collection.'}}
            d['works'].append(candidate);d['updated_at']=now().date().isoformat()
            CATALOGUE.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            event['image_path']=candidate['image']
            raise Rejected('Artwork rejected by final artistic review; image preserved in Experiments archive')
        work={'id':identifier,'title':concept['title'],'status':'published','demo':False,
          'created_at':event['created_at'],'published_at':stamp(),
          'image':path.relative_to(ROOT).as_posix(),'alt':concept['idea'],
          'creator_type':'ai','method':'AI-generated immersive visual world',
          'reflection':concept['reflection'],'fingerprint':bits,
          'provenance':{'image_model':IMAGE_MODEL,'concept_model':TEXT_MODEL,
            'prompt_reference':'creative_lab/history.jsonl:'+identifier,'inspirations':sources},
          'memory':{'experiment_question':concept['idea'],
            'novelty_notes':concept['difference_from_earlier_work'],'next_questions':[]},
          'critique':review,
          'curation':{'classification':'selected','featured':True,
            'reviewed_at':stamp(),'editorial_note':review['surprise_evidence']}}
        d['works'].append(work);d['updated_at']=now().date().isoformat()
        d['status']='autonomous_experiment'
        CATALOGUE.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        event['status']='published';event['image_path']=work['image']
        write_outcome('published','',identifier)
        LOG.info('Published: %s',identifier)
        if os.getenv('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as summary:
                summary.write('## Artwork published\n\n'+concept['title']+' (`'+identifier+'`)\n')
    except Rejected as ex:
        event['status']='rejected';event['reason']=str(ex)
        write_outcome('rejected',str(ex),identifier)
        LOG.warning('No publication: %s',ex)
        if os.getenv('GITHUB_STEP_SUMMARY'):
            with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as summary:
                summary.write('## No artwork published\n\nCreative attempt rejected: '+str(ex)+'\n\nNo new artwork is available on the homepage.\n')
    except Exception as ex:
        event['status']='failed';event['reason']=str(ex)[:400]
        write_outcome('failed',event['reason'],identifier)
        log_event(event);raise
    log_event(event)
if __name__=='__main__':main()
