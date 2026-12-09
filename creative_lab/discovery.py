"""Bounded, metadata-only external inspiration discovery for Frozen Ananas.

All retrieved records are untrusted data. Never fetch or reuse source images/text.
"""
import hashlib
import logging
from datetime import datetime, timezone
from urllib.parse import quote

LOG = logging.getLogger("FrozenAnanas")

# Question-led explorations: these are prompts for discovery, not aesthetic presets.
THEMES = [
    {"name":"repair and persistence","met":"mended vessel","research":"self healing materials fracture","library":"repair folklore","indicator":"EN.ATM.CO2E.PC"},
    {"name":"translation and ambiguity","met":"writing tablet","research":"animal communication information theory","library":"untranslatable words","indicator":"IT.NET.USER.ZS"},
    {"name":"measurement and uncertainty","met":"measuring instrument","research":"uncertainty quantification sensor","library":"history of measurement","indicator":"SP.DYN.LE00.IN"},
    {"name":"collective memory","met":"woven basket","research":"collective memory social networks","library":"oral history","indicator":"SP.URB.TOTL.IN.ZS"},
    {"name":"invisible infrastructures","met":"water vessel","research":"infrastructure maintenance resilience","library":"history of sanitation","indicator":"SH.H2O.BASW.ZS"},
    {"name":"rhythms without clocks","met":"musical instrument","research":"circadian rhythm chronobiology","library":"timekeeping cultures","indicator":"EG.ELC.ACCS.ZS"},
    {"name":"constraints and adaptation","met":"mechanical tool","research":"plant adaptation stress environment","library":"adaptive architecture","indicator":"AG.LND.FRST.ZS"},
    {"name":"migration and transformation","met":"travel trunk","research":"bird migration navigation","library":"migration narratives","indicator":"SP.POP.GROW"},
    {"name":"classification and its failures","met":"catalogue","research":"taxonomy classification uncertainty","library":"classification philosophy","indicator":"SE.PRM.ENRR"},
    {"name":"care and interdependence","met":"textile fragment","research":"symbiosis ecology cooperation","library":"care ethics","indicator":"SH.MED.BEDS.ZS"},
]
ADAPTERS=("met","openalex","openlibrary","worldbank")

def choose_theme(history, day=None):
    """Spread selection using source history; no random seed controlled by model."""
    day = day or datetime.now(timezone.utc).date().isoformat()
    recent = [x.get("discovery",{}).get("theme") for x in history[-12:]]
    options = [t for t in THEMES if t["name"] not in recent[-5:]] or THEMES
    digest = hashlib.sha256((day+"|"+str(len(history))).encode()).digest()
    return options[int.from_bytes(digest[:4],"big")%len(options)]

def choose_adapters(history, day=None):
    day = day or datetime.now(timezone.utc).date().isoformat()
    digest=hashlib.sha256((day+"|adapters|"+str(len(history))).encode()).digest()
    offset=int.from_bytes(digest[:2],"big")%len(ADAPTERS)
    return tuple(ADAPTERS[(offset+i)%len(ADAPTERS)] for i in range(len(ADAPTERS)))

def select(records, history, provider, day):
    # Prefer records not used in recent runs; deterministic if responses repeat.
    used={s.get("url") for e in history[-15:] for s in e.get("sources",[])}
    options=[r for r in records if isinstance(r,dict) and r.get("url") and r.get("title")]
    unseen=[r for r in options if r["url"] not in used]
    options=unseen or options
    if not options:return None
    digest=hashlib.sha256((day+"|"+provider+"|"+str(len(history))).encode()).digest()
    return options[int.from_bytes(digest[:4],"big")%len(options)]

def discover(fetch, history, day=None):
    """Return (trusted metadata records, audit). No rights assumptions for book/paper content."""
    day=day or datetime.now(timezone.utc).date().isoformat()
    theme=choose_theme(history,day)
    adapters=choose_adapters(history,day)
    audit={"theme":theme["name"],"attempted":list(adapters),"results":{}}
    sources=[]
    for provider in adapters:
        candidates=[]
        try:
            if provider=="met":
                # Met Collection API v1.1 search replaces retired v1 search.
                search=fetch("https://collectionapi.metmuseum.org/public/collection/v1.1/search",
                    {"q":theme["met"],"limit":30,"hasImages":"true"})
                ids=(search.get("objectIDs") or []) if isinstance(search,dict) else []
                if ids:
                    choice=ids[int.from_bytes(hashlib.sha256((day+theme["name"]).encode()).digest()[:2],"big")%min(len(ids),30)]
                    obj=fetch("https://collectionapi.metmuseum.org/public/collection/v1/objects/"+str(choice))
                    if isinstance(obj,dict) and obj.get("isPublicDomain") is True and obj.get("objectURL") and obj.get("title"):
                        candidates=[{"source":"Met Museum","domain":"material culture","title":str(obj["title"])[:160],
                            "url":str(obj["objectURL"])[:500],"retrieval":"live","rights_check":"Met object explicitly marked public domain; metadata only",
                            "public_domain":True,"object_id":obj.get("objectID"),
                            "detail":str(obj.get("medium") or obj.get("objectDate") or "")[:180]}]
            elif provider=="openalex":
                # No image or paper text is requested or reproduced.
                works=fetch("https://api.openalex.org/works",{"search":theme["research"],"per-page":10})
                entries=works.get("results",[]) if isinstance(works,dict) else []
                candidates=[{"source":"OpenAlex","domain":"research","title":str(p["display_name"])[:160],
                    "url":str(p["id"])[:500],"retrieval":"live",
                    "rights_check":"Metadata-only inspiration; no rights to paper figures/text inferred",
                    "year":p.get("publication_year")} for p in entries
                    if isinstance(p,dict) and p.get("id") and p.get("display_name")]
            elif provider=="openlibrary":
                books=fetch("https://openlibrary.org/search.json",
                    {"q":theme["library"],"fields":"key,title,first_publish_year,author_name","limit":10})
                entries=books.get("docs",[]) if isinstance(books,dict) else []
                candidates=[{"source":"Open Library","domain":"literature and cultural history",
                    "title":str(p["title"])[:160],
                    "url":"https://openlibrary.org"+p["key"],"retrieval":"live",
                    "rights_check":"Catalogue metadata only; book text and illustrations not licensed",
                    "year":p.get("first_publish_year")} for p in entries
                    if isinstance(p,dict) and isinstance(p.get("key"),str)
                    and p["key"].startswith("/works/") and p.get("title")]
            elif provider=="worldbank":
                code=theme["indicator"]
                wb=fetch("https://api.worldbank.org/v2/country/all/indicator/"+quote(code),
                    {"format":"json","per_page":100,"date":"2015:2025"})
                entries=wb[1] if isinstance(wb,list) and len(wb)>1 and isinstance(wb[1],list) else []
                candidates=[{"source":"World Bank","domain":"public statistics",
                    "title":str(p["indicator"]["value"])[:160],
                    "url":"https://data.worldbank.org/indicator/"+code,"retrieval":"live",
                    "rights_check":"Statistic metadata and aggregate observation used as inspiration; attribution retained",
                    "detail":str(p["country"]["value"])[:80]+" ("+str(p["date"])+"): "+str(p["value"])[:50]}
                    for p in entries if isinstance(p,dict) and isinstance(p.get("indicator"),dict)
                    and isinstance(p.get("country"),dict) and p.get("value") is not None
                    and p.get("date") and p["indicator"].get("value") and p["country"].get("value")]
        except (KeyError,TypeError,ValueError) as error:
            LOG.warning("%s discovery response malformed: %s",provider,type(error).__name__)
        choice=select(candidates,history,provider,day)
        audit["results"][provider]="verified" if choice else "unavailable_or_invalid"
        if choice:sources.append(choice)
    audit["selected_sources"]=[s["source"] for s in sources]
    return sources,audit
