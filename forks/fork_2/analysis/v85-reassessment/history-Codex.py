"""Reconcile local histories without ignoring product, customer or effort differences."""
from pathlib import Path
from hashlib import sha256
import sys, json, runpy
J=Path(__file__).parent
P=J.parent/'v85-plan'
G=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
digest=lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()

def validate(q,a='pricedrop'):
    old=read(P/'audit-Codex.json')['retained']['priced']
    programs=('priced',a)
    folders=[q/'retained-priced',q/('selected' if a=='pricedrop' else '')/f'retained-{a}']
    pins=[]
    texts=[]
    for arm,k in zip(programs,folders):
        s=(k/f'arms/{arm}.py').read_text()
        assert s==G['build'](arm)
        meta=read(k/'sources.json')['trials'][arm]
        assert meta==dict(sha256=G['T']['H'](s),bytes=len(s.encode()),room=899999-len(s.encode()))
        pins.append(meta)
        texts.append(s.splitlines())
        assert set((k/'history.log').read_text().splitlines())=={'Completed '+n for n in ('controls','matrix','preserve','replay')}
        assert read(k/'history/comparison.json')['selected']==arm
        required=set('bookbinding team woodwork recorded darkroom contacts gates histories supplies build dependencies stores'.split())
        completed=set((k/'ok').read_text().split())
        if arm==a:
            assert completed==required
        else:
            # Reuse the already audited technical checks only on the exact reference.
            assert required-{'build','gates'} <= completed <= required
            assert (k/'team.txt').read_bytes()==(P/'team-Codex.txt').read_bytes()
            assert read(P/'gates-Codex.json')['sha256']==meta['sha256']
            assert read(P/'comparison-Codex.json')['artifact_sha256']==meta['sha256']
            assert read(P/'comparison-Codex.json')['ok'] and read(P/'gates-Codex.json')['current_passed']==49
    assert pins[0]==old['source']
    def norm(v):
        if isinstance(v,list):return [norm(x)for x in v]
        if isinstance(v,dict):
            if v==pins[1]:return pins[0]
            return {norm(k):norm(t)for k,t in v.items()}
        return 'priced' if v==a else pins[0]['sha256'] if v==pins[1]['sha256'] else v
    results={}
    for n in sorted(old['normalized_results']):
        file=('history/' if n in ('controls','matrix','preserve','replay') else '')+n+'.json'
        before,now=[read(k/file)for k in folders]
        if n=='controls':
            trace=now['previous']
            rows={key:r['after']for key,r in trace['changes']['trace'].items()}
            assert len(rows)==96 and digest(rows)==trace['summary']['trace']['digest']
            steps=0
            for row in rows.values():
                for change in row['raw']['changes']:
                    ln=change[0]
                    assert 7892<=ln<8190 and texts[1][ln-1]==texts[0][ln-2]
                    change[0]-=1
                    steps+=1
            assert steps==470
            trace['summary']['trace']['digest']=digest(rows)
        if n=='recorded':
            log=now['totals']
            assert (log['cases'],log['wins'],log['requests'],log['actions'])==(74,51,1392,2569)
        if n=='histories':
            assert len(now)==28
            assert sum(v[a]['cases']for v in now.values())==6156
            assert sum(v[a]['correct']for v in now.values())==5880
        if n=='stores':assert len(now['shops'])==26 and now['alternating'][a]==739
        if n=='woodwork':assert now['interleaved'][a]==[248,76]
        assert norm(now)==before,n
        results[n]=digest(before)
    k=folders[1]
    gates=read(k/'gates.json')
    team=(k/'team.txt').read_text().splitlines()
    assert team[0].startswith('artifact '+pins[1]['sha256']+' ') and team[0].endswith('354 354')
    assert all(t.endswith(' 0 0')for t in team[1:-1]) and team[-1]=='worst 0'
    assert gates==dict(read(P/'gates-Codex.json'),**pins[1],team=[team[0],team[-1]])
    assert gates['current_passed']==49 and gates['independent_equal'] and not gates['static_findings']
    b=read(k/'build.json')
    assert b['artifact_sha256']==pins[1]['sha256'] and b['source_bytes']==b['artifact_bytes']==pins[1]['bytes']
    assert all(b[t] for t in ('ok','agent_main','similarity_ok','size_ok')) and b['compared']>=old['compared']
    assert all(not b[t]for t in ('security_faults','identity_findings','team_identity','explanatory_text'))
    return dict(reference=pins[0],candidate=pins[1],equivalent=results,trace_shift=1,trace_positions=steps,
                compared=b['compared'],team=team[0],entries=len(team)-2,worst=team[-1],replay=log,
                current=gates['current_passed'],historical=gates['historical'])

if __name__=='__main__':
    assert __debug__
    print(json.dumps(validate(Path(sys.argv[1])),sort_keys=True,indent=1))
