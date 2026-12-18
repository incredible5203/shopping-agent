"""Feed the requested bytes through the store drivers and unmodified historical expectations."""
from pathlib import Path
import sys,json,lzma
from unittest.mock import patch
from collections import Counter
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build14 as b
from build14 import plan,source,challenge,HERE,read,sha,prev
from core14 import normalize,encode
from close14 import CHOSEN,earlier,price14,joint14,margins14,entered14
import ledger14,verify14

def stores(code):
    def bind(arm):
        if arm=='v13':return challenge.SOURCE.decode()
        assert arm==CHOSEN
        return code
    with patch.object(entered14,'variant',bind),patch.object(joint14,'variant',bind),patch.object(
            margins14,'guarded',bind),patch.object(margins14,'CANDIDATE',CHOSEN):
        return dict(entered=entered14.one(CHOSEN)[1],joint=joint14.run([CHOSEN])[CHOSEN],boundaries=margins14.ranks())

def run(name,code):
    def supply(arm):
        assert arm==CHOSEN
        return code
    if name=='controls':return challenge.controls(code)
    if name=='stores':return stores(code)
    if name=='history':
        with patch.object(earlier,'variant',supply),patch.object(earlier,'FINAL',CHOSEN):
            return earlier.run()
    if name=='stress':
        with patch.object(price14,'variant',supply):
            return price14.run({k:[CHOSEN] for k in (*price14.PILOT,'history')},workers=4)
    raise ValueError(name)

GROUPS=('history','stress','stores','controls')
def save(name,value):
    raw=encode(value).encode()
    (HERE/(name+'.json.xz')).write_bytes(lzma.compress(raw,preset=3))
def saved(name):
    return json.loads(lzma.decompress((HERE/(name+'.json.xz')).read_bytes()))

def availability(rows):
    assert set(rows)=={'plan','v13','v14','S','C','U'}
    planned=plan.closed(CHOSEN)
    permitted={'verified','original-exact','alternative-exact','third-out','third-cheaper','third-tied'}
    disputed={'third-inconsistent','third-nested','third-flag','third-text','third-units'}
    missing={'original-missing'}
    currency={'third-unit'}
    rejected={'S':missing,'C':disputed,'U':currency}
    all_cases=permitted|disputed|missing|currency
    controls=rows['v13']['cases']
    grants={}
    for arm,entry in rows.items():
        raw={'v13':b.core14.SOURCE,'plan':planned.encode(),'v14':source('agent.py').encode()}.get(arm)
        if raw is None:raw=b.amend(planned,arm).encode()
        assert sha(raw)==entry['sha256'] and len(raw)==entry['bytes']<900000
        cases=entry['cases']
        assert len(cases)==len(challenge.CASES)==27 and set(cases)==set(challenge.CASES)
        offered={k for k,r in cases.items() if r['offers']}
        expected={'v13':set(),'plan':all_cases,'v14':permitted}.get(arm,all_cases-rejected.get(arm,set()))
        assert offered==expected,(arm,offered^expected)
        grants[arm]=len(offered)
        for k,r in cases.items():
            ref=controls[k]
            assert len(r['terminal'])==1 and len(r['contacts'])<=1
            assert r['paid']+r['unknown']<=48855 and r['steps']==len(r['actions'])
            if k not in offered:
                assert {i:v for i,v in r.items() if i!='events'}=={i:v for i,v in ref.items() if i!='events'},(arm,k)
                continue
            notes=[e for e in r['events'] if e['method']=='Loom.reconsider_edit' and e['result']]
            assert len(notes)==1 and notes[0]['step']==0 and notes[0]['recheck'] and not notes[0]['cart']
            assert notes[0]['result'].startswith('No step used. Lower observed price')
            assert {e['method'] for e in r['events'] if e['step']==0}>=set(read('closed-probes.json.xz')['inventory']['changed'])
            expected_id='NB-99' if k=='third-cheaper' else 'NB-52'
            assert r['offers']==(['NB-52','NB-99'] if k=='third-tied' else [expected_id])
            assert r['cart']=={expected_id:2} and r['outcome']=='pay'
            assert [v['name'] for v in r['actions']]==['insert','consult','submit_order']
            total=10 if k=='third-cheaper' else 14
            assert r['contacts']==[f'Do you approve this order at {total} GBP?']
            assert r['requests']==ref['requests']+1 and r['paid']==ref['paid']+1000
    return dict(n=len(controls),suggestions=grants,withheld=sorted(all_cases-permitted))

def historical(result):
    expected=read('closed-comparison.json.xz')
    history=read('../v13/behavior.json')['history']
    failures={k for k in history if not result[k]['matched']}
    assert failures=={'earlier','edges','panel'}
    assert result.keys()==expected.keys() and len(result)==32
    for k in set(history)-failures:
        assert set(result[k])=={'matched','digest'} and len(result[k]['digest'])==64
        expected[k]['digest']=result[k]['digest']
    expected['legacy'][prev.FINAL]['additional']=result['additional']
    expected['tail']['digests']['previous']=result['tail']['digests']['previous']
    actual=deepcopy(result)
    for rec in (expected,actual):
        for row in rec['traces'][prev.FINAL].values():
            for e in row['trace']:del e['line']
    assert expected==actual,[k for k,v in actual.items() if v!=expected[k]]
    assert result['tail']['matched']==1079 and len(result['tail']['changed_predicates'])==64
    assert len(result['independent'])==34 and len(result['exclusions'])==74
    assert sum(len(v) for k,v in result.items() if k.startswith('panel/'))==2786
    assert sum(r['outcome'][prev.FINAL]['literal']=='simplified' for r in result['projection'].values())==14
    return dict(groups=len(result),history={k:result[k] for k in history},tail=result['tail'],
                independent=len(result['independent']),exclusions=len(result['exclusions']),
                study={k:len(v) for k,v in result['study'].items()},strict_failures=sorted(failures))

def evidence(data):
    stress=data['stress']
    assert stress==read('closed-stress.json.xz')
    table,info=ledger14.effects()
    assert table==(HERE.parent/'v14-plan/effects.csv').read_text()
    assert info==read('summary.json')['stress'] and len(table.splitlines())==2613
    assert Counter(r['result'] for r in stress['price'][CHOSEN].values())==dict(
        correct_order=336,correct_decline=90,false_decline=66,not_cheapest=48)
    proposed=read('closed-probes.json.xz')
    shops=data['stores']
    expected=dict(entered=proposed['entered'][CHOSEN],joint=proposed['joint'][CHOSEN],boundaries=proposed['boundaries'])
    assert shops==expected
    return dict(sha256=b.SHA,plan=b.PLAN,reference=b.PREVIOUS,trial=b.TRIAL,selection=CHOSEN,
                availability=availability(data['controls']),historical=historical(data['history']),
                stress=info,effects_sha256=sha(table.encode()),pairs=2612,
                store_cases={**{k:len(v) for k,v in shops['entered'].items()},
                             'joint':len(shops['joint']),'boundaries':len(shops['boundaries'][CHOSEN])},
                digests={k:sha(encode(v).encode()) for k,v in data.items()})

def verify(target,full=False,write=False):
    code=source(target)
    records={name:saved(name) for name in GROUPS}
    if full:
        for name in GROUPS:
            assert normalize(run(name,code))==records[name],name
            print('Reproduced',name,flush=True)
    data=evidence(records)
    dest=HERE/'behavior.json'
    if write:
        assert target=='dist/agent.py'
        dest.write_text(encode(data))
    assert dest.read_text()==encode(data) and source(target)==code
    print('Verified',target,data['pairs'],'paired decisions',data['historical']['groups'],'groups',flush=True)

if __name__=='__main__':
    assert __debug__
    name=sys.argv[1]
    target=sys.argv[2]
    if name in GROUPS:
        code=source(target)
        result=normalize(run(name,code))
        assert code==source(target)
        save(name,result)
        print('Executed',name,sha(code.encode()),flush=True)
    elif name=='record':verify(target,write=True)
    else:raise ValueError(name)
