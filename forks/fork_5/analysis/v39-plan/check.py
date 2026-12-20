"""Verify the decision from the stored ledgers, without replay or provider access."""
import ast,csv,sys,json,lzma
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from variants39 import *
assert __debug__
def rows(name):return list(csv.DictReader((OUT/(name+'.csv')).open()))
def read(name):return json.loads((OUT/name).read_bytes())
def column(name,arm):return [r for r in rows(name) if r['arm']==arm]
def grade(r):return int(r['grade'])
def paid(r):return (r['end'],r.get('lines'),r.get('amount'))
def pair(name,arm):
    a=column(name,'B')
    b=column(name,arm)
    assert a and len(a)==len(b),(name,arm)
    for x,y in zip(a,b):
        for k in ('case','mode','contract','style','problem','rule','order','limit','model_seconds','pos','tolerant','product','template','phrasing','requested_first','wording'):
            assert x.get(k)==y.get(k),(name,k)
    return list(zip(a,b))
def tally(name):
    group=pair(name,'T')
    for x,y in group:
        assert grade(x)<=grade(y),(name,x,y)
        assert not (not grade(y) and 'order' in y['end'] and paid(y)!=paid(x)),(x,y)
        assert not (grade(x) and paid(x)!=paid(y)),(name,x,y)
        assert int(x['contacts'])==int(y['contacts'])
        assert float(y['cost'])<=.048855 and float(y.get('seconds',0))<=300
        if name in ('approval-stores','challenge'):assert x['actions']==y['actions']
        if name=='schedules':assert y['equals_isolated']=='True'
    return dict(pairs=len(group),before=sum(grade(x) for x,y in group),after=sum(grade(y) for x,y in group),
        gains=sum(grade(x)<grade(y) for x,y in group),losses=sum(grade(x)>grade(y) for x,y in group),
        wrong_purchase=sum(not grade(y) and 'order' in y['end'] for x,y in group),
        different_actions=sum(x.get('actions',x.get('question'))!=y.get('actions',y.get('question')) for x,y in group),
        delta={k:round(sum(float(y[k])-float(x[k]) for x,y in group),6) for k in ('steps','calls','contacts','cost')},
        peak={k:max(float(y[k]) for _,y in group) for k in ('steps','calls','contacts','cost')})
def audit(arm):
    src=trial(arm)
    d=read('inherited-'+arm+'.json')
    assert set(d)==set(read('../v38/agent-tests.json')['groups']) and len(d)==243
    assert all(v.get('equal') for k,v in d.items() if k not in ('compare','history'))
    assert d['history']['verified'] and d['history']['checks']['strict_failures']==['earlier','edges','panel']
    info=d['compare']
    assert info['sha256']==sha(src.encode()) and len(src.encode())==info['bytes']<900000
    assert not info['new_matches'] and info['peers']==523 and info['reachable']==1138
    assert info['changed']==(['CartGate.keep_receipt'] if arm=='QA' else ['Interview.next_question'])
    refs=read('../v38/agent-tests.json')['groups']
    for k,r in d.items():
        if k not in ('compare','history'):
            v=r.get('expected',r)
            assert all(v[a]==refs[k][a] for a in ('records','digest')),(k,r)
    return dict(groups=len(d),normalized=sum(bool(v.get('normalized')) for v in d.values()),sha256=info['sha256'],size=info['bytes'])
def study():
    for path in OUT.glob('*.py'):compile(path.read_bytes(),str(path),'exec')
    assert ast.dump(ast.parse(BASE))==ast.dump(ast.parse(layout(BASE)))
    assert '                ambiguous = len(keys) > 1' in trial('T')
    assert len(rows('coverage'))==23 and len(rows('competition'))==20
    assert len(rows('related'))==188 and len(set(r['method'] for r in rows('related')))==179
    graph=json.loads(lzma.decompress((OUT/'dependencies.json.xz').read_bytes()))
    assert graph['control']['sha256']==sha(BASE.encode()) and len(graph['functions'])==1138
    d=rows('dialogue')[-1]
    assert [int(d[k]) for k in ('replies','same_task_exact_question','changed_answer','changed_class','stable_both_diff','stable_changed_reply_within')]==[2998,528,271,12,40,8]
    assert sum(int(x['count']) for x in rows('transitions'))==2998
    assert sum(int(x['total']) for x in rows('questions') if x['race']=='all')==2998
    expected={'stores':(69,0,0),'width':(16,8,16),'focus':(81,36,57),'products':(72,36,60),'pressure':(40,0,12),'transfer':(39,4,6),'schedules':(32,9,14),'challenge':(20,0,0),'approval-stores':(46,0,0)}
    panels={k:tally(k) for k in expected}
    for k,v in panels.items():assert (v['pairs'],v['before'],v['after'])==expected[k],(k,v)
    assert sum(int(x['violation']) for x in column('challenge','QA'))==13
    assert not any(int(x['violation']) for x in column('challenge','T'))
    assert sum(grade(x)>grade(y) for x,y in pair('width','L'))==1
    assert sum(grade(x)<grade(y) for x,y in pair('width','L'))==7
    assert sum(paid(x)!=paid(y) and not grade(y) and y['end']=='order' for x,y in pair('transfer','D'))==2
    for name in ('receipts','units'):
        assert all(x['accepted']==x['valid'] for x in column(name,'QA'))
    assert sum(x['accepted']=='1' and x['valid']=='0' for x in column('receipts','suffix-only'))==90
    assert len(column('selection','T'))==126
    assert [(x['wording'],x['state']) for x,y in pair('selection','T') if x['labels']!=y['labels']]==[(k,'clear') for k in ('explicit','preferred','verb','case')]
    return panels
if __name__=='__main__':
    data=dict(panels=study(),inherited={x:audit(x) for x in ('QA','P','T')})
    if '--record' in sys.argv:(OUT/'summary.json').write_text(json.dumps(data,indent=1,sort_keys=True)+'\n')
    assert data==read('summary.json')
    print('Verified task pairs, negative controls and frozen comparisons.',data['inherited']['T'])
