import pytest
from main import Page,combine,rules,search_results

def test_synthetic_path_cannot_trigger_warning():
    # Old calculation: 0.38 * 0.9 + 0.7531 * 0.1 = 0.41731
    for url in (0, .7531, 1):
        result=combine([],dict(page=.38,url=url),True)
        assert result['risk']==.342 and result['level']=='Safe'
        assert result['scores']['url']==url and not result['reasons']
    assert combine([],dict(page=.38,url=.7531),False)['level']=='Suspicious'

def test_repository_is_still_scanned():
    p=Page(url='https://github.com/example/-PhishGuard',fields=['password'],
           actions=['https://other.example'])
    result=combine(rules(p),dict(page=0,url=.7531),True)
    assert result['level']=='Dangerous' and len(result['reasons'])==1
    assert combine([],dict(page=.91,url=0),True)['level']=='Dangerous'

def test_search_screenshot_and_dynamic_form():
    page=Page(url='https://www.google.com/search',title='Google Search',text='Amazon results '*20)
    scores={'page':.66,'url':0}
    assert not rules(page)
    result=combine(rules(page),scores,True,results=search_results(page))
    assert result['level']=='Safe' and result['risk']==0
    page.fields=['password']
    page.actions=['https://other.example']
    assert not search_results(page)
    assert combine(rules(page),scores,True)['level']=='Dangerous'

@pytest.mark.parametrize('url',['https://www.google.com.example/search','https://google.com@other.example/search',
                                 'https://www.google.com/login','http://www.google.com/search',
                                 'https://www.google.com:8080/search','https://unknown.example/search'])
def test_search_scope(url):
    assert not search_results(Page(url=url))

def test_brand_mention():
    page=Page(url='https://news.example/',text='Amazon product review')
    assert not rules(page)
    page.fields=['one-time-code']
    assert rules(page)

@pytest.mark.parametrize("score,level",[(.399,"Safe"),(.4,"Suspicious"),(.749,"Suspicious"),(.75,"Dangerous")])
def test_thresholds(score,level):
    assert combine([],dict(url=score,page=score),False)['level']==level

def test_rules():
    p=Page(url='http://192.0.2.1',title='LumenPay',actions=['https://other.example'],fields=['password'])
    assert len(rules(p))==4
    p.url='https://id.lumenpay.example'
    p.actions=[p.url]
    assert not rules(p)
    p.url='https://id.lumenpay.example.impostor.example'
    assert len(rules(p))==2

def test_transport():
    p=Page(url='https://site.example',fields=['card'],actions=['http://site.example'])
    assert rules(p)[0][0]>=.75
