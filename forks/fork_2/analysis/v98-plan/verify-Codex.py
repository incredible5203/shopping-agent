"""Recompute the evidence ledger from archived visits and the frozen program, including per-turn effects."""
from pathlib import Path
from collections import Counter
import sys,runpy,json,lzma
J=Path(__file__).resolve().parent
X=runpy.run_path(str(J/'experiment-Codex.py'))
T,G,H,D,sha,pack,read=[X[k]for k in ('T','G','H','D','sha','pack','read')]
I,B=T['I'],T['B']
def doc(n):return read(J/(n+'-Codex.json'))
def archive(n):
    path=J/(n+'-Codex.json.xz')
    assert sha(path.read_bytes())==doc(n)['archive']
    return D['unpack'](path)
def signatures():
    f=I['F']
    source=(f/'agent_v97.py').read_bytes()
    assert source==(f/'agent.py').read_bytes()==(f/'dist/agent.py').read_bytes()
    assert sha(source)==I['PIN']==read(f/'agent_v97.json')['artifact']['sha256']
    programs={}
    for name,s in T['variants'](source.decode()).items():
        raw=s.encode()
        compile(raw,'trial.py','exec')
        programs[name]=dict(bytes=len(raw),sha256=sha(raw),room=899999-len(raw))
        assert programs[name]['room']>=0
    return programs
def inspect(mode,groups,prior,delta):
    total={}
    actual={}
    for n,rows in groups.items():
        current=actual[n]={}
        assert set(delta.get(n,{}))<=rows.keys()
        for k,(_,c)in rows.items():
            b=prior[n][k]
            t=current[k]=delta.get(n,{}).get(k,b)
            row=X['evaluate'](c,b,t)
            if mode!='loose':
                assert not any(row[v]for v in ('new','lost','extra','contacts','exhausted','local','writes')),(n,k,mode)
                assert t['result']['cart']==b['result']['cart']
                if t['result']['paid']:assert b['result']['paid']==t['result']['paid']
                assert not (t['result']['paid']and b['result']['receipt']!=t['result']['receipt'])
                if 'allowed'in c:assert all(i<=z for i,z in zip(G['timing'](c,t),G['timing'](c,b),strict=True))
                assert [v for v in b['actions'] if v['role']=='cart']==[v for v in t['actions'] if v['role']=='cart']
            for tag in ('all',n,n+'/'+c.get('script',''),n+'/shape/'+str(c.get('shape')),n+'/route/'+str(c.get('route'))):
                total.setdefault(tag,Counter()).update(row)
    return total,sha(pack(actual))
def comparisons(programs):
    baseline=X['history']()
    groups=G['decks']()
    local=read(B/'authority-Codex.json')
    for n,r in baseline.items():
        assert sha(pack(r))==local['groups'][n]['digest']
    ledger={}
    for stem,deck in [('complete',groups),('contrast',X['choose'](groups))]:
        meta=doc(stem)
        assert meta['programs']==programs
        assert meta['inputs']==sha(pack({n:{k:c for k,(_,c)in g.items()}for n,g in deck.items()}))
        delta=archive(stem)
        ref=baseline if stem=='complete'else delta['base97']
        if stem=='contrast':
            assert not delta['rename']
            for n,rows in ref.items():
                if n!='fresh':assert all(r==baseline[n][k]for k,r in rows.items())
        rows={}
        for arm in (('base97','joint')if stem=='complete'else T['arms']):
            stats,digest=inspect(arm,deck,ref,delta.get(arm,{}))
            if arm in meta['results']:
                assert meta['results'][arm]==dict(stats=stats,observed=digest)
                repeats=3 if stem=='contrast'and arm in ('base97','joint','words')else 1
                assert meta['orders'][arm]==[digest]*repeats
            rows[arm]={k:v for k,v in stats.items()if '/'not in k}
        ledger[stem]=rows
        print(stem,rows['joint']['all'],flush=True)
    s=ledger['contrast']
    assert [s[a]['all']['correct']for a in T['arms']]==[1050,1050,1242,1090,1321,1167]
    assert s['loose']['all']['lost']==75 and s['joint']['all']['valid']==610
    assert ledger['complete']['joint']['all']['gains']==672
    it=doc('interactions')
    assert it['programs']==programs
    data=archive('interactions')
    for arm,by in data['observed'].items():
        selected={n:{k:(None,c)for k,c in g.items()}for n,g in data['inputs'].items()if n in it['stats'][arm]}
        stats,_=inspect(arm,selected,data['observed']['base97'],by)
        for k in selected:assert stats[k]==it['stats'][arm][k]
    assert sha(pack(data['observed']['base97']['protected']))==local['groups']['protected']['digest']
    panel=doc('screen')
    assert panel['program']==programs['joint']and not archive('screen')
    physical=read(B/'physical-Codex.json')
    assert panel['results'].keys()==physical['panels'].keys()
    for n,r in panel['results'].items():
        p=physical['panels'][n]
        assert r['n']==p['visits']and r['observed']==r['baseline']==p['observed']
    assert sum(x['n']for x in panel['results'].values())==39554
    assert len(archive('path'))==len(doc('path')['cases'])==138
    assert doc('residual')['program']==I['PIN']and len(archive('residual')['failures'])==1016
    for axis,values in doc('residual')['axes'].items():
        if axis in ('panel','dialogue','items','units'):assert sum(sum(x.values())for x in values.values())==34640
    first=doc('first')
    assert first['program']==I['PIN'] and len(archive('first'))==len(first['pairs'])==35
    assert set(archive('first'))==set(archive('residual')['examples'])
    return ledger
def check():
    programs=signatures()
    ledger=comparisons(programs)
    assert runpy.run_path(str(J/'repeat-Codex.py'))['compare']((J/'repeat-Codex.json.xz').read_bytes())==doc('repeat')
    return dict(frozen=I['PIN'],programs=programs,comparisons=ledger,
        evidence={k:sha(pack(doc(k)))for k in ('contrast','complete','interactions','path','first','screen','residual','graph','flow','components','trace','repeat')})
if __name__=='__main__':
    results=check()
    if '--capture'in sys.argv:(J/'verified-Codex.json').write_text(json.dumps(results,indent=1,sort_keys=True)+'\n')
    assert results==doc('verified')
    print('Verified v97 review and disposable alternatives')
