"""Reconcile each historical result from the frozen baseline with the exact v95 build."""
import re,runpy,sys,json
from pathlib import Path
from hashlib import sha256
J=Path(__file__).parent
T=runpy.run_path(str(J/'implement-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
digest=lambda obj:sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
choice='proof95'
def compare(before,after):
    b=read(J.parent/'v94-build/validation-Codex.json')['historical']
    sources=[]
    texts=[]
    for root,arm in [(before,'linked94'),(after,choice)]:
        src=(root/f'arms/{arm}.py').read_text()
        assert sha256(src.encode()).hexdigest()==T['BASE' if arm=='linked94' else 'PIN']
        meta=read(root/'sources.json')['trials'][arm]
        assert meta==dict(bytes=len(src.encode()),room=899999-len(src.encode()),sha256=sha256(src.encode()).hexdigest())
        sources.append(meta)
        # Normalize the verified import spelling without shifting any line numbers.
        texts.append(re.sub(r'\b_i\b','re.I',src.replace('_rspl(','re.split(').replace('_esc(','re.escape(').replace('_sub(','re.sub(').replace('_mt(','re.match(')).splitlines())
        assert sorted((root/'ok').read_text().split())==sorted('bookbinding woodwork team recorded darkroom contacts gates supplies histories dependencies stores build'.split())
        assert set((root/'history.log').read_text().splitlines())=={'Completed '+n for n in ('controls','matrix','preserve','replay')}
        assert read(root/'history/comparison.json')['selected']==arm
    assert b['trial']==sources[0]
    def norm(v):
        if isinstance(v,list):return [norm(x)for x in v]
        if isinstance(v,dict):
            if v==sources[1]:return sources[0]
            return {norm(k):norm(t)for k,t in v.items()}
        return 'linked94' if v==choice else sources[0]['sha256'] if v==sources[1]['sha256'] else v
    results={}
    for n in sorted(b['reconciled']):
        f=('history/'if n in ('controls','matrix','preserve','replay')else '')+n+'.json'
        left,trial=[read(root/f)for root in (before,after)]
        if n=='contacts':
            a=read(J/'answers-Codex.json')
            short={k:v['after']for k,v in a['changes']['answers'].items()if k.endswith('/no order')}
            assert len(short)==12 and len(left['first'])==1
            base=left['first']['linked94']
            assert not base['public']and not base['changes']
            assert trial['first']=={choice:dict(base,changes=short,public=sorted(short),digest=a['summary']['answers']['digest'])}
            trial['first']={'linked94':base}
        if n=='controls':
            lamp=runpy.run_path(str(J/'controls-Codex.py'))
            delta=read(J/'lantern-Codex.json')
            old=read(J.parent/'v51-build/independent-Codex.json')['rows']['v51']
            assert trial['lantern']==dict(summary=dict(lantern=lamp['check'](old,delta)),changes=dict(lantern=delta),flags={})
            assert left['lantern']==dict(summary=lamp['C']['prior']['lantern'],changes={},flags={})
            trial['lantern']=left['lantern']
            answers=trial['answers']
            assert answers==read(J/'answers-Codex.json')
            prior=left['answers']
            a,earlier=[x['changes']['answers']for x in (answers,prior)]
            assert len(a)==24 and len(earlier)==12 and earlier.items()<=a.items()
            new=set(a)-set(earlier)
            diff=0
            for key in new:
                r,t=a[key]['before'],a[key]['after']
                assert key.endswith('/no order')and r['errors']==t['errors']==[]
                assert dict(r,public=t['public'])==t
                x,y=r['public'],t['public']
                assert dict(x,**{k:y[k]for k in ('calls','cost','model','models')})==y
                assert y['model']==x['model'][:9]and y['models']==9 and y['cost']<x['cost']
                assert y['calls']==x['calls'][:5]+['end_without_buying']and x['calls'][5:-1]in ([],['search_items'])
                diff+=len(x['model'])-9
            assert diff==78
            old=prior['flags']['answers']
            assert dict(answers['flags']['answers'],protected=old['protected'])==old
            assert set(answers['flags']['answers']['protected'])==new|set(old['protected'])
            assert dict(answers['summary']['answers'],digest=prior['summary']['answers']['digest'])==prior['summary']['answers']
            trial['answers']=prior
            trace=trial['previous']
            rows={key:r['after']for key,r in trace['changes']['trace'].items()}
            assert len(rows)==96 and digest(rows)==trace['summary']['trace']['digest']
            from difflib import SequenceMatcher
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
            v=read(J/'outdoor-Codex.json')
            assert t==v['detail']
            assert trial['retained']['outdoor']==digest(v['chosen'])
            assert left['retained']['outdoor']==digest(v['control'])
            trial['retained']['outdoor']=left['retained']['outdoor']
        normalized=norm(trial)
        if normalized!=left:
            raise AssertionError((n,[k for k in set(left)|set(normalized)if left.get(k)!=normalized.get(k)][:12]))
        assert normalized==left,n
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
