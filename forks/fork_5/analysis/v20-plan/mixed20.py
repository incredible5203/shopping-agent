"""Separate product-owned facts in different categories. Diagnostic arms only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from trace20 import *
p=products20

def raw(code,mode):
    mark='                if same and (item.musts or item.told):'
    body="""                if not same:
                    for need in item.musts:
                        k,sep,v = need.partition(':')
                        v = v.strip().casefold()
                        if sep and re.fullmatch('[a-z]{2,24}',v) and v not in STATED_LOOSE:
                            choices = [i for i in choices if all(TEST for block,attrs in self.rows[i].items()
                                if _words(block) in FIELD_GROUPS and isinstance(attrs,dict)
                                for x,y in attrs.items() if _words(x) == _words(k))]
"""
    cond=dict(exact='v == str(y).casefold()',word='v in _words(y).split()',
              atomic="not re.fullmatch('[a-z]+',str(y),re.I) or v == str(y).casefold()")[mode]
    assert code.count(mark)==1
    return code.replace(mark,body.replace('TEST',cond)+mark)

CASES={
    'plain':('white','white',True),
    'opposite':('white','magenta',False),
    'qualified':('white','pure white',True),
    'negative':('white','not white',False),
    'also':('navy','navy blue',True),
    'alias':('grey','gray',True),
    'truncated':('dark blue','blue',False),
    'both':('red','red or white at random',False),
    'different':('red','burgundy',False),
    'light':('blue','sky blue',True),
    'absent':('white',None,None),
    'striped':('green','green stripes on black',False)}
def run(code):
    a=ex.load(code)
    data={}
    class Mixed(p.Shop):
        def __init__(self,a,family,group,case):
            super().__init__(a,family,group,'named')
            name=p.FAMILIES[family][1]
            ask,shown,eligible=CASES[case]
            self.view['query']=self.view['query'].replace('white '+name,ask+' '+name)
            self.brief['items'][1]['musts']=['shade: '+ask.split()[-1]]
            if case=='truncated':self.brief['items'][1]['musts']=['shade: blue']
            attrs=self.view['opening']['results'][1]['attributes']
            if shown is None:attrs.pop('shade')
            else:attrs['shade']=shown
            if facts:attrs['material']='cotton'
            self.valid=bool(eligible)
    with patch.object(p,'Shop',Mixed):
        for family in ('table','clothing'):
            for facts in (False,True):
                for case,(_,_,eligible) in CASES.items():
                    r=p.one(a,family,'mixed',case)
                    if eligible is None:r['result']='unverified' if r['terminal']==['pay'] else 'held'
                    data[f'{family}/mixed/{int(facts)}/{case}']=r
    return normalize(data)

def measure():
    base=space()[0]
    result={}
    old=run(variant('v19'))
    for arm in ('v19','full','exact','word','atomic',FINAL):
        code=variant(arm) if arm in ('v19',FINAL) else scope20.variant(base,'allfacts') if arm=='full' else raw(base,arm)
        assert len(code.encode())<900000
        d=old if arm=='v19' else run(code)
        stats=p.metrics(old,d)
        result[arm]=dict(bytes=len(code.encode()),sha256=sha(code.encode()),stats=stats,
                         stories={k:{field:v[field] for field in ('input','result','actions','expected','cart','evidence')} for k,v in d.items()})
        print(arm,stats['outcomes'],len(stats['lost_correct']),flush=True)
    return normalize(result)
if __name__=='__main__':
    assert __debug__ and Path.cwd()==ROOT
    data=measure()
    if '--record' in sys.argv:save('mixed.json.xz',data)
    assert data==read('mixed.json.xz')
