"""Experimental page classifier. Never overwrite the running checkpoints."""
import io, random, re, zipfile, json
from pathlib import Path
import torch
from transformers import MobileBertForSequenceClassification, MobileBertTokenizerFast
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import GroupShuffleSplit

def examples():
    parts=sorted(Path('phishlang/training_data').glob('parsed_samples_part_*'))
    outer=zipfile.ZipFile(io.BytesIO(b''.join(p.read_bytes() for p in parts)))
    rng=random.Random(108)
    seen=set()
    for label,kind in enumerate(['benign','phish']):
        archive=zipfile.ZipFile(io.BytesIO(outer.read('parsed_'+kind+'_samples.zip')))
        files=[f for f in archive.infolist() if f.filename.endswith('.txt') and f.file_size<500000]
        rng.shuffle(files)
        count=0
        for f in files:
            data=archive.read(f).decode('utf8','ignore')
            tags=re.findall(r'(TITLE|H[123]|P|LABEL|BUTTON):\s*\{\s*"text":\s*"([^"]*)"',data)
            title=next((v for k,v in tags if k=='TITLE'),'')[:300]
            text=' '.join(v for k,v in tags if k!='TITLE' and v!='<EMPTY>')[:6000]
            if not text.strip() or text in seen: continue
            seen.add(text)
            field='password' if re.search(r'INPUT:.*?"type": "password"',data[:12000]) else ''
            group=Path(f.filename).stem.split('+')[0]
            yield f'TITLE: {title} INPUT: {field} TEXT: {text} LINKS:  SCRIPTS: ',label,group
            count+=1
            if count==500:break

if __name__=='__main__':
    torch.set_num_threads(4)
    texts,labels,groups=zip(*examples())
    base='phishlang/src/model'
    tok=MobileBertTokenizerFast.from_pretrained(base)
    model=MobileBertForSequenceClassification.from_pretrained(base).eval()
    vectors=[]
    with torch.inference_mode():
        for i in range(0,len(texts),16):
            x=tok(list(texts[i:i+16]),padding=True,truncation=True,max_length=128,return_tensors='pt')
            vectors.append(model.mobilebert(**x).pooler_output)
            if i%160==0: print(i,flush=True)
    X=torch.cat(vectors)
    y=torch.tensor(labels)
    train,val=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(X,y,groups))
    scaler=StandardScaler().fit(X[train].numpy())
    clf=LogisticRegression(max_iter=1500,class_weight='balanced').fit(scaler.transform(X[train].numpy()),y[train].numpy())
    weights=clf.coef_[0]/scaler.scale_
    with torch.no_grad():
        old=model.classifier(X[val]).softmax(1)[:,1]
        model.classifier.weight.zero_()
        model.classifier.bias.zero_()
        model.classifier.weight[1].copy_(torch.tensor(weights))
        model.classifier.bias[1]=float(clf.intercept_[0]-weights@scaler.mean_)
        new=model.classifier(X[val]).softmax(1)[:,1]
    report={name:confusion_matrix(y[val],score>=.4).tolist() for name,score in [('original',old),('candidate',new)]}
    print(report)
    model.save_pretrained('candidate')
    tok.save_pretrained('candidate')
    Path('candidate/validation.json').write_text(json.dumps(report))
