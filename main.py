import ipaddress, re, threading
from pathlib import Path
from urllib.parse import urlsplit
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

class Page(BaseModel):
    url: str = Field(max_length=4096)
    title: str = Field('',max_length=300)
    text: str = Field('',max_length=6000)
    fields: list[str] = Field(default_factory=list,max_length=32)
    actions: list[str] = Field(default_factory=list,max_length=64)
    links: list[str] = Field(default_factory=list,max_length=20)
    scripts: list[str] = Field(default_factory=list,max_length=20)

brands = {'paypal':['paypal.com'],'microsoft':['microsoft.com','live.com','office.com','microsoftonline.com'],
          'google':['google.com','google.co.in'],'amazon':['amazon.com','amazon.in'],
          'hdfc':['hdfcbank.com'],'sbi':['sbi.co.in','onlinesbi.sbi'],'lumenpay':['lumenpay.example']}

def address(url):
    try:
        parsed=urlsplit(url)
        if parsed.scheme in ('http','https') and parsed.hostname:
            return parsed.scheme, parsed.hostname.rstrip('.').lower()
    except ValueError:
        pass
    raise HTTPException(422,'Invalid web address')

def search_results(page):
    scheme,host=address(page.url)
    parsed=urlsplit(page.url)
    try:
        port=parsed.port
    except ValueError:
        raise HTTPException(422,'Invalid port')
    return (scheme=='https' and port in (None,443) and parsed.username is None
            and host in {'google.com','www.google.com','google.co.in','www.google.co.in',
                         'www.bing.com','bing.com'}
            and parsed.path=='/search' and not page.fields and not page.actions)

def rules(page):
    scheme,host=address(page.url)
    flags=[]
    if page.fields:
        if scheme=='http':
            flags.append((.55,'This page asks for sensitive information over unencrypted HTTP.'))
        for action in page.actions:
            try:
                transport,target=address(action)
            except HTTPException:
                flags.append((.8,'The form has an unusual destination.'))
                break
            if target!=host:
                flags.append((.8,'A sensitive form sends information to another host ('+target+').'))
                break
            if scheme=='https' and transport=='http':
                flags.append((.8,'This form sends information over unencrypted HTTP.'))
                break
    try:
        ipaddress.ip_address(host)
        flags.append((.42,'The address uses an IP number instead of a domain name.'))
    except ValueError:
        pass
    # A reference in an article or result snippet is not a credential request.
    if not page.fields:
        return flags
    for brand,domains in brands.items():
        if re.search(r'\b'+brand+r'\b',page.title+' '+page.text,re.I) and not any(host==d or host.endswith('.'+d) for d in domains):
            flags.append((.45,f'This page mentions {brand} but is outside its recognized domains.'))
            break
    return flags

models={}
lock=threading.Lock()

def load():
    import torch
    from transformers import MobileBertForSequenceClassification, MobileBertTokenizerFast
    torch.set_num_threads(min(4,torch.get_num_threads()))
    for kind in ('page','url'):
        path=Path('models',kind)
        if not path.exists() and kind=='page': path=Path('phishlang/src/model')
        if path.is_dir():
            models[kind]=(MobileBertTokenizerFast.from_pretrained(path,local_files_only=True),
                          MobileBertForSequenceClassification.from_pretrained(path,local_files_only=True,use_safetensors=True).eval())

def predict(url,content):
    import torch
    with lock,torch.inference_mode():
        scores={}
        for kind,(tok,model) in models.items():
            is_url=kind=='url'
            tokens=tok(url if is_url else content,max_length=128 if is_url else 512,truncation=True,return_tensors='pt')
            scores[kind]=round(model(**tokens).logits.softmax(-1)[0,1].item(),4)
        return scores

def combine(flags,scores,synthetic,short=False,results=False):
    reasons=[msg for _,msg in flags]
    # Synthetic paths are useful diagnostics but cannot establish URL risk.
    weight=0 if synthetic else .4
    page_weight=(.30 if short else .90) if synthetic else .60
    if results:
        page_weight=0
    ai=page_weight*scores.get('page',0)+weight*scores.get('url',0)
    risk=round(min(1,sum(w for w,_ in flags)+ai),4)
    for key,name in [('page','The page content'),('url','The web address')]:
        if (results and key=='page') or (synthetic and key=='url'):
            continue
        if risk>=.4 and scores.get(key,0)>=.4:
            reasons.append(name+' resembles examples marked as phishing.')
    if results:
        reasons.append('Search results can quote other sites. The page score is excluded. Links are checked when opened.')
    return dict(level='Dangerous' if risk>=.75 else 'Suspicious' if risk>=.4 else 'Safe',
                risk=risk,reasons=reasons,scores=scores,synthetic=synthetic)

@asynccontextmanager
async def lifespan(app):
    load()
    if set(models) != {'url','page'}:
        raise RuntimeError("Missing model files. Extract the entire PhishGuard ZIP, including models and phishlang.")
    yield

app=FastAPI(lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])

@app.get('/health')
def health():
    return {'service':'PhishGuard','ready':set(models)=={'url','page'},'engine':'url-diagnostics-2'}

@app.get('/')
def demo():
    return FileResponse('demo.html')

@app.post('/scan')
def scan(page:Page,request:Request):
    if request.headers.get('x-phishguard')!='1':
        raise HTTPException(403)
    flags=rules(page)
    content=f"TITLE: {page.title} INPUT: {' '.join(page.fields)} TEXT: {page.text} LINKS: {' '.join(page.links)} SCRIPTS: {' '.join(page.scripts)}"
    scores=predict(page.url,content)
    if len(scores)!=2: raise HTTPException(503,'Incomplete model pair')
    return combine(flags,scores,getattr(models['url'][1].config,'synthetic_training',False),
                   len(page.text)<128,search_results(page))
