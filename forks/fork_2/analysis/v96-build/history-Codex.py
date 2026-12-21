"""Compare v95 to v96 on the same historical runners. Retain all original expectations."""
from pathlib import Path
from hashlib import sha256
from difflib import SequenceMatcher
import runpy,sys,json
J=Path(__file__).parent
T=runpy.run_path(str(J/'implement-Codex.py'))
read=T['read']
digest=lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
choice='terms96'
def compare(before,after):
    b=read(J.parent/'v95-build/validation-Codex.json')['historical']
    sources=[]
    texts=[]
    for root,arm,pin in [(before,'proof95',T['BASE']),(after,choice,T['PIN'])]:
        raw=(root/f'arms/{arm}.py').read_bytes()
        meta=read(root/'sources.json')['trials'][arm]
        assert meta==dict(bytes=len(raw),room=899999-len(raw),sha256=pin)and T['sha'](raw)==pin
        sources.append(meta)
        texts.append(raw.decode().replace('_ia(','isinstance(').splitlines())
        assert sorted((root/'ok').read_text().split())==sorted('bookbinding woodwork team recorded darkroom contacts gates supplies histories dependencies stores build'.split())
        assert set((root/'history.log').read_text().splitlines())=={'Completed '+n for n in ('controls','matrix','preserve','replay')}
        assert read(root/'history/comparison.json')['selected']==arm
    assert b['trial']==sources[0]
    def norm(v):
        if isinstance(v,list):return [norm(x)for x in v]
        if isinstance(v,dict):
            if v==sources[1]:return sources[0]
            return {norm(k):norm(t)for k,t in v.items()}
        return 'proof95' if v==choice else sources[0]['sha256'] if v==sources[1]['sha256'] else v
    results={}
    for n in sorted(b['reconciled']):
        f=('history/'if n in ('controls','matrix','preserve','replay')else '')+n+'.json'
        left,trial=[read(root/f)for root in (before,after)]
        if n=='recorded':
            assert trial['totals']==b['replay']
        if n=='controls':
            trace=trial['previous']
            rows={key:r['after']for key,r in trace['changes']['trace'].items()}
            assert len(rows)==96 and digest(rows)==trace['summary']['trace']['digest']
            lines={}
            for i,j,count in SequenceMatcher(None,*texts,autojunk=False).get_matching_blocks():
                for offset in range(1,count+1):lines[j+offset]=i+offset
            steps=moved=0
            for row in rows.values():
                for change in row['raw']['changes']:
                    ln=change[0]
                    steps+=1
                    change[0]=lines[ln]
                    moved+=int(ln!=change[0])
                    assert texts[1][ln-1]==texts[0][change[0]-1],ln
            assert steps==moved==470
            trace['summary']['trace']['digest']=digest(rows)
        if n=='dependencies':
            t=read(after/'outdoor-detail.json')
            assert t==read(J/'outdoor-Codex.json')
            chosen=dict(cases=256,digest=t['digest'],summary=t['by']['total'])
            assert trial['retained']['outdoor']==digest(chosen)
            assert left['retained']['outdoor']==digest(read(J.parent/'v95-build/outdoor-Codex.json')['chosen'])
            trial['retained']['outdoor']=left['retained']['outdoor']
        normalized=norm(trial)
        if normalized!=left:
            raise AssertionError((n,[k for k in set(left)|set(normalized)if left.get(k)!=normalized.get(k)][:12]))
        results[n]=digest(left)
    assert len(results)==13
    gates=read(after/'gates.json')
    team=(after/'team.txt').read_text().splitlines()
    assert team[0].startswith('artifact '+sources[1]['sha256']+' ')and team[0].endswith('354 354')
    assert all(t.endswith(' 0 0')for t in team[1:-1])and team[-1]=='worst 0'
    assert gates==dict(read(before/'gates.json'),**sources[1],team=[team[0],team[-1]])
    assert gates['current_passed']==49 and gates['independent_equal'] and not gates['static_findings']
    r=read(after/'build.json')
    assert r['artifact_sha256']==sources[1]['sha256']and r['source_bytes']==r['artifact_bytes']==sources[1]['bytes']
    assert all(r[t] for t in ('ok','agent_main','similarity_ok','size_ok'))and r['compared']>=b['compared']
    assert all(not r[t]for t in ('security_faults','identity_findings','team_identity','explanatory_text'))
    return dict(control=sources[0],trial=sources[1],reconciled=results,checked_locations=steps,moved=moved,
                compared=r['compared'],team=team[0],entries=len(team)-2,worst=team[-1],replay=b['replay'],
                current=gates['current_passed'],historical=gates['historical'])
if __name__=='__main__':print(json.dumps(compare(*map(Path,sys.argv[1:])),sort_keys=True,indent=1))
