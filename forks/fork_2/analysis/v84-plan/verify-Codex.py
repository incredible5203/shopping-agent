"""Recompute the dialogue decision from actual effects, buyer contracts and frozen baselines."""
from pathlib import Path
from hashlib import sha256
from functools import lru_cache
from collections import Counter
import sys,json,runpy
if not __debug__:raise SystemExit('Require assertions')
if hasattr(runpy,'_get_code_from_file'):runpy._get_code_from_file=lru_cache(None)(runpy._get_code_from_file)
J=Path(__file__).parent
A=J.parent
M=A/'v83-plan'
B=A/'v83-build'
T=runpy.run_path(str(J/'trials-Codex.py'))
R=runpy.run_path(str(J/'retained-Codex.py'))
V=runpy.run_path(str(M/'verify-Codex.py'))
P=V['P']
read,unpack,pack,digest,delta=map(V.get,('read','unpack','pack','digest','delta'))
audit=read(M/'audit-Codex.json')
base='v83'
selected=T['flags']
groups={'slice':T['arms'],'medals':[base,'slim',selected]}
for n in ('edges','continuation','contracts','terms'):groups[n]=runpy.run_path(str(J/f'{n}-Codex.py'))['arms']
@lru_cache(None)
def earlier():
    before={}
    for f in ('outcomes','edits'):
        for name,rows in unpack(M/f'{f}-Codex.json.xz').items():
            if name=='slice':continue
            assert name not in before
            before[name]=rows['v82']|rows['mqwax']
    for mode,d in unpack(B/'holdouts-Codex.json.xz')['mqwax'].items():before['tins-'+mode]=d
    return before
def collect(q):
    obs={}
    def add(n,a,rows):
        p=obs.setdefault(n,{})
        if a==base:p[base]=rows
        else:p[a]=delta(p[base],rows)
    for n,ref in earlier().items():add(n,base,ref)
    for arm,root in (('slim',q),(selected,q/'broad')):
        partial=P['collect'](root,arm)[1]
        for n in earlier():
            if n.startswith(('aquatics-','tins-')):
                group,mode=n.split('-')
                data=read(root/f'{group}-{arm}.json')[mode]
            elif n in partial:data=partial[n]
            elif n in ('objects','garden','cancellation'):data=read(q/f'{n}-{arm}.json')
            else:data=read(root/f'{n}-{arm}.json')
            add(n,arm,data)
    for n in ('objects','garden','cancellation'):assert read(q/f'{n}-{base}.json')==earlier()[n]
    for n,arms in groups.items():
        for a in arms:
            assert (q/f'arms/{a}.py').read_text()==T['build'](a)
            add(n,a,read(q/f'{n}-{a}.json'))
    return obs
def safe(name,ref,trial):
    diff=P['M']['diff'](ref,trial)
    assert not any(diff[k]for k in ('losses','new','more')),(name,diff['losses'][:2],diff['new'][:2],diff['more'][:2])
    old=dict(trial)
    authorized=[]
    for k in diff['actual_changes']:
        r,t=ref[k],trial[k]
        if r['errors']!=['missed order']:continue
        x,y=r['public'],t['public']
        assert t['permitted']and r['permitted'] and r['expected']==t['expected']==x['cart']==y['cart']==y['receipt']
        assert t['actual']==r['actual']==y['paid']>0 and y['attempts']==1 and x['attempts']==0
        assert x['writes']==y['writes']and y['messages']==x['messages']and x['steps']>=y['steps']
        assert not t['errors']and y['status']=='bought'and not y['models']and not y['cost']
        assert y['calls'][-1]=='checkout '+str(y['paid'])and x['calls'][-1]=='end_without_buying'
        assert [c for c in x['calls'][:-1]if c!='open_item']==[c for c in y['calls'][:-1]if c!='open_item']
        assert k.startswith(('plaque/quote/','plaque/literal/','plaque/waive/','plaque/plain/new/','plaque/delivered/new/')),k
        old[k]=r
        authorized.append(k)
    short=V['V']['no_harm'](name,ref,old)
    assert short==sum(r['public']!=old[k]['public']and not r['errors'] for k,r in ref.items())
    return authorized
def evaluate(data):
    assert set(data)==set(earlier())|set(groups)
    results={}
    orders={}
    for n,x in data.items():
        ref=x[base]
        assert set(x)==set(groups.get(n,[base,'slim',selected]))
        if n in earlier():assert ref==earlier()[n]
        if n in ('language','syntax'):
            assert not (x[selected]or x['slim'])
            continue
        group=results[n]={}
        for a,d in x.items():
            current=ref|d
            assert len(current)==len(ref)
            if a!=base:assert delta(ref,current)==d
            if a in (selected,'slim'):
                restored=safe(n,ref,current)
                if a==selected:orders[n]=restored
            if a=='local':assert not d
            group[a]=dict(cases=len(ref),**P['measure'](ref,current))
            if n=='slice'and a in (base,selected):
                visits=data['medals'][base]|data['medals'][a]
                assert current=={k:visits[k]for k in current}
    primary={}
    for a in (base,'slim',selected):
        totals,errors=Counter(),Counter()
        for name in V['primary']():
            r=results[name][a]
            totals.update(r['totals'])
            errors.update(r['errors'])
        primary[a]=dict(totals=dict(totals),errors=dict(errors))
    assert primary[base]==audit['primary']['mqwax']
    assert primary[selected]==primary['slim']==primary[base]
    return dict(scores=results,orders={k:v for k,v in orders.items()if v},primary=primary)
def paths(rows,data):
    prior=unpack(M/'paths-Codex.json.xz')['mqwax']
    assert rows[base]['evidence']==prior
    for a,d in rows.items():
        for k,r in d['stages'].items():
            assert r['row']==(data['slice'][base]|data['slice'][a])[k+'/kit/0/direct']
        for k,r in d['evidence']['episodes'].items():
            assert r['row']==(data['garden'][base]|data['garden'][a])[k+'/kit/0/direct']
        for k in ('facts','rejects','retry','roles'):assert d['evidence'][k]==prior[k]
    return digest(rows)
def mixed(q=None):
    records=unpack(M/'products-Codex.json.xz')
    if q:
        for a,root in (('slim',q),(selected,q/'broad')):
            assert V['D']['D']['A']['index'](read(root/f'pack-{a}.json'))==records['v82']['rows']
            assert read(root/f'stress-{a}.json')==records['stress']
    return dict(rows=digest(records['v82']['rows']),stress=digest(records['stress']))
def programs():
    sources={a:T['describe'](a)for a in sorted(set().union(*groups.values()))}
    assert sources[base]==read(B/'validation-Codex.json')['source']
    assert sources[selected]==dict(bytes=899893,room=106,sha256='9f6c716bc2e8f21a36d8acd0c57c3e8357342c33dc21b0735ef678cb27102cb5')
    assert all(r['room']>=0 for r in sources.values())
    savings={a:T['proof'](a) for a in ('local','slim',selected)}
    assert savings==dict(local=112,slim=56,psthda=148)
    return dict(sources=sources,reuse=savings)
def interactions(r,data):
    scores=r['scores']
    def targets(n,a):
        x=data[n]
        return {k for k,v in (x[base]|x[a]).items() if not v['errors']}
    def count(n,a):return len(targets(n,a))
    assert len(T['subsets'](T['flags']))==63
    for a in T['subsets'](T['flags']):
        assert not any(scores['slice'][a][k]for k in ('losses','new','more'))
        keys=targets('slice',base).union(*(targets('slice',k)for k in a))
        if 'd'in a and 'a'in a:keys|=targets('slice','da')
        assert targets('slice',a)==keys,a
    assert data['slice']['s']==data['slice']['bkf']
    for n in ('slice','medals','objects','cancellation','garden','sequence','tins-sparse','tins-detailed'):
        assert data[n]['slim']==data[n][selected],n
    for n,control,short,picked in [
        ('slice',16,33,33),('medals',984,1216,1216),('objects',292,336,336),
        ('cancellation',352,384,384),('garden',464,472,472),('sequence',496,512,512),
        ('edges',228,266,272),('continuation',134,146,164),('contracts',48,80,80),
        ('tins-sparse',492,528,528),('tins-detailed',492,528,528)]:
        assert [count(n,a)for a in (base,'slim',selected)]==[control,short,picked],n
    assert [count('edges',a)for a in ('pstda','trimh','permit')]==[266,272,288]
    assert [count('continuation',a)for a in ('pstda','trimh','permit')]==[162,146,176]
    for n in ('edges','continuation'):
        assert targets(n,'slim')<=targets(n,selected)<=targets(n,'permit')
    for a in ('silence','block','prefix'):assert scores['slice'][a]['losses']
    assert count('contracts','carry')==216 and sum(scores['contracts']['carry']['losses'].values())==16
    assert scores['medals'][selected]['errors']=={'unauthorized payment':104,'missed order':96,'unauthorized edit':48,'cart':48}
    assert scores['medals'][selected]['totals']['steps']==7800
    assert scores['medals'][selected]['totals']['valid']==384
def check(q=None):
    if q:
        d=collect(q)
        traces={a:{n:read(q/f'{n}-{a}.json')for n in ('stages','evidence')}for a in (base,'slim',selected)}
        for name,obj in [('outcomes',d),('paths',traces)]:(q/f'{name}-Codex.json.xz').write_bytes(pack(obj))
        controls={a:V['bind'](V['V']['controls'],selected=a)(root)for a,root in [('slim',q),(selected,q/'broad')]}
    else:
        d=unpack(J/'outcomes-Codex.json.xz')
        traces=unpack(J/'paths-Codex.json.xz')
        prior=read(B/'validation-Codex.json')
        controls={a:{k:prior[k]for k in ('inherited','extra','alternating','questions')}for a in ('slim',selected)}
    r=dict(**programs(),**evaluate(d),records=digest(d),paths=paths(traces,d),mixed=mixed(q),
        controls=controls,simulator=[19,23],release=False,selected=selected)
    interactions(r,d)
    return r
def retained(q,summary):
    saved=read(J/'audit-Codex.json')if not q else None
    records=summary['retained']={}
    for arm in ('slim',selected):
        if q:record=R['check'](q if arm=='slim'else q/'broad',arm)
        else:record=saved['retained'][arm]
        R['validate'](record)
        assert record['source']==summary['sources'][arm]
        records[arm]=record
    if not q:
        assert saved==summary
        rec=records[selected]
        build,gate=read(J/'comparison-Codex.json'),read(J/'gates-Codex.json')
        assert build['ok']and build['artifact_sha256']==gate['sha256']==rec['source']['sha256']
        assert gate['current_passed']==49 and build['compared']==rec['compared']
        team=(J/'team-Codex.txt').read_text().splitlines()
        assert team[0]==rec['team']and team[-1]=='worst 0'and all(x.endswith(' 0 0')for x in team[1:-1])
    return summary
if __name__=='__main__':
    if sys.argv[1]=='--archive':
        retained(None,check())
        print('Recomputed trial sources, per-visit effects, interactions, traces and retained evidence.')
    else:
        q=Path(sys.argv[1])
        result=check(q)
        if '--panels'not in sys.argv:retained(q,result)
        print(json.dumps(result,sort_keys=True,indent=1))
