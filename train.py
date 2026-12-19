"""Run with no arguments for a synthetic URL checkpoint or supply a labeled CSV."""
import sys, random, json
from pathlib import Path
import torch
from transformers import MobileBertTokenizerFast, MobileBertForSequenceClassification
from sklearn.metrics import f1_score
from sklearn.model_selection import StratifiedGroupKFold

def samples():
    for brand in "river oak sky mint fern sun lake blue pine north bloom reed star moon cloud dune".split():
        for path in ["login","home","account","help"]:
            yield f"https://{brand}.example/{path}", "", 0, brand
            yield f"https://{brand}-verify.secure{brand}.example/{path}", "", 1, brand
            yield f"https://www.{brand}.example/{path}", "", 0, brand
            yield f"https://{brand}-update-{path}.example/confirm", "", 1, brand

def dataset(file):
    import pandas as pd
    import tldextract
    from urllib.parse import urlsplit
    from bs4 import BeautifulSoup
    extract = tldextract.TLDExtract(suffix_list_urls=(), include_psl_private_domains=True)
    df = pd.read_csv(file).dropna(subset=['url','html','label']).drop_duplicates('url')
    for row in df.itertuples():
        site = urlsplit(row.url)
        if not site.hostname or site.scheme not in ('http','https'): continue
        soup = BeautifulSoup(row.html,'html.parser')
        for tag in soup.select('script,style,textarea,[contenteditable]'): tag.decompose()
        body = soup.get_text(' ',strip=True)
        if not body: continue
        fields = ' '.join(i.get('type','text') for i in soup.select('input')[:32])
        yield site.scheme+'://'+site.hostname+site.path, f"TITLE: {soup.title.get_text() if soup.title else ''} INPUT: {fields} TEXT: {body[:6000]}", int(row.label), extract(site.hostname).top_domain_under_public_suffix or site.hostname

def fit(kind,rows,train,val,base,quick):
    length = 128 if kind=='url' else 512
    texts = [r[int(kind=='page')] for r in rows]
    tok = MobileBertTokenizerFast.from_pretrained(base)
    model = MobileBertForSequenceClassification.from_pretrained(base)
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    model.to(device)
    if quick:
        model.mobilebert.requires_grad_(False)
        model.mobilebert.encoder.layer[-1].requires_grad_(True)
    opt = torch.optim.AdamW(filter(lambda p:p.requires_grad,model.parameters()),lr=0.0003 if quick else 3e-5,weight_decay=.01)
    weights = torch.tensor([len(train)/(2*sum(rows[i][2]==c for i in train)) for c in (0,1)],device=device)
    def batches(ids):
        for start in range(0,len(ids),16):
            batch = ids[start:start+16]
            x = tok([texts[i] for i in batch],padding=True,truncation=True,max_length=length,return_tensors='pt').to(device)
            yield model(**x).logits, torch.tensor([rows[i][2] for i in batch],device=device)
    best = -1
    for epoch in range(3):
        model.train()
        random.shuffle(train)
        for logits,y in batches(train):
            opt.zero_grad()
            torch.nn.functional.cross_entropy(logits,y,weight=weights).backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),1)
            opt.step()
        model.eval()
        with torch.no_grad():
            pred = [i for logits,_ in batches(val) for i in logits.argmax(1).tolist()]
        score = f1_score([rows[i][2] for i in val],pred,zero_division=0)
        print(kind,epoch,score,flush=True)
        if score>best:
            best=score
            model.config.synthetic_training=quick
            model.save_pretrained('models/'+kind)
            tok.save_pretrained('models/'+kind)

if __name__=='__main__':
    torch.manual_seed(42)
    random.seed(42)
    quick=len(sys.argv)==1
    rows=list(samples() if quick else dataset(sys.argv[1]))
    folds=[list(b) for _,b in StratifiedGroupKFold(7,shuffle=True,random_state=42).split(rows,[r[2] for r in rows],[r[3] for r in rows])]
    if not quick:
        for name,ids in zip(['test','validation','train'],[folds[0],folds[1],sum(folds[2:],[])]):
            Path(name+'.json').write_text(json.dumps([rows[i] for i in ids]))
    for kind in (['url'] if quick else ['url','page']):
        fit(kind,rows,sum(folds[2:],[]),folds[1],'phishlang/src/model' if quick else 'google/mobilebert-uncased',quick)
