"""Synthetic checks by language, or held-out comparison using train.py splits."""
import json,sys,time,psutil
from statistics import mean
from sklearn.metrics import precision_recall_fscore_support,confusion_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from main import Page,load,predict,combine,rules

def report(name,y,pred):
    p,r,f,_=precision_recall_fscore_support(y,pred,average='binary',zero_division=0)
    tn,fp,_,_=confusion_matrix(y,pred,labels=[0,1]).ravel()
    print(name,len(y),dict(precision=p,recall=r,f1=f,fpr=fp/(tn+fp) if tn+fp else None))

load()
times=[]
def infer(url,text):
    start=time.perf_counter()
    scores=predict(url,text)
    times.append(1000*(time.perf_counter()-start))
    return scores

if len(sys.argv)>1:
    assert sys.argv[1] in ('validation','test')
    train=json.load(open('train.json'))
    rows=json.load(open(sys.argv[1]+'.json'))
    vector=TfidfVectorizer(analyzer='char',ngram_range=(3,5),max_features=50000)
    def texts(data):return [r[0]+' '+r[1] for r in data]
    baseline=LogisticRegression(class_weight='balanced').fit(vector.fit_transform(texts(train)),[r[2] for r in train])
    y=[r[2] for r in rows]
    report('Logistic',y,baseline.predict(vector.transform(texts(rows))))
    risk=[combine([],infer(url,text),False)['risk'] for url,text,*_ in rows]
    for threshold in ([.3,.4,.5,.6,.75] if sys.argv[1]=='validation' else [.4]):
        report('Model pair '+str(threshold),y,[s>=threshold for s in risk])
else:
    for lang,good,bad in [('English','View your balance','Verify immediately or lose your account'),
                          ('Hindi','अपना शेष देखें','तुरंत पुष्टि करें या खाता बंद हो जाएगा'),
                          ('Telugu','మీ ఖాతా నిల్వ చూడండి','వెంటనే ధృవీకరించండి లేదా ఖాతా మూసివేయబడుతుంది')]:
        pred=[]
        for i in range(4):
            page=Page(url=['https://lumenpay.example','https://mint.example','https://verify.example','http://verify.example'][i],
                      title='Mintleaf' if i==1 else 'LumenPay',text=good if i<2 else bad,fields=['password'])
            scores=infer(page.url,f'TITLE: {page.title} INPUT: password TEXT: {page.text}')
            pred.append(combine(rules(page),scores,True,len(page.text)<128)['risk']>=.4)
            print(lang,i,scores)
        report(lang,[0,0,1,1],pred)
print('Mean inference ms',mean(times),'Process RSS MiB',psutil.Process().memory_info().rss/2**20)
