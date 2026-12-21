"""Reconcile each selected candidate observation with the earlier outcome and then with v90."""
from pathlib import Path
from hashlib import sha256
from contextlib import redirect_stdout
import io,sys,json,runpy,lzma
J=Path(__file__).parent
E=J.parent/'v87-plan'
T=runpy.run_path(str(J/'trials-Codex.py'))
read=lambda p:json.loads(p.read_bytes())
unpack=lambda p:json.loads(lzma.decompress(p.read_bytes()))
norm=lambda v:json.loads(json.dumps(v))
def run(q,mode):
    name='linked94'
    path=q/f'arms/{name}.py'
    assert path.read_text()==T['build'](name)
    result={}
    def match(tag,rows,expected):
        rows=norm(rows)
        assert rows.keys()==expected.keys()
        diff={k:r for k,r in rows.items()if r!=expected[k]}
        for k,r in diff.items():
            b=expected[k]
            assert set(r['errors'])<=set(b['errors']),k
            if not (not r['errors']and b['errors']):
                assert r.keys()==b.keys()and {f for f in r if r[f]!=b[f]}=={'stages'},k
            effort='effort' if 'effort'in r else 'resources'
            assert all(v<=b[effort][f]for f,v in r[effort].items()),k
            for field in ('questions','unavailable','contacts','local_inference','prompts','messages'):
                if field in r:assert r[field]==b[field],k
        result[tag]=dict(n=len(rows),changed=sorted(diff),gains=sorted(k for k in diff if expected[k]["errors"] and not diff[k]["errors"]),correct=sum(not r['errors']for r in rows.values()),
                         sha256=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())
        print(tag,len(rows),len(diff),flush=True)
    if mode=='edits':
        scorer=runpy.run_path(str(E/'score-edits-Codex.py'))
        ref=unpack(E/'edits-Codex.json.xz')
        for panel in scorer['panels']:
            baseline=ref[panel]['current']|ref[panel]['patch']
            rows=read(q/f'{panel}-{name}.json')
            stats=scorer['check'](baseline,rows,True)
            result[panel]=dict(n=len(rows),stats=stats,sha256=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())
            print(panel,len(rows),stats,flush=True)
        m=runpy.run_path(str(E/'interruption-Codex.py'))
        R=m['R']
        cases=m['cases']()
        pair=R['FIX']['load'](str(path))
        prior=unpack(E/'interruption-Codex.json.xz')
        assert prior['cases']==norm(cases)
        match('interruptions',{k:R['visit'](pair,c)for k,c in cases.items()},prior['rows']['verified'])
    elif mode=='shops':
        m=runpy.run_path(str(E/'spelling-Codex.py'))
        R=m['R']
        pair=R['FIX']['load'](str(path))
        for tag,cases,previous in [('orchard',R['contracts'](),unpack(J.parent/'v86-build/orchard-Codex.json.xz')['rows']['v86']),
                                   ('spelling',m['contracts'](),unpack(E/'spelling-Codex.json.xz')['rows']['together'])]:
            match(tag,{k:R['visit'](pair,c)for k,c in cases.items()},previous)
    else:
        assert mode in ('dialogue','weaving','fresh','numbers')
        m=runpy.run_path(str(E/'cross-payment-Codex.py'))
        ref=unpack(E/f'{mode}-Codex.json.xz')
        if mode=='dialogue':cs=m['C']['H']['fixture']()
        elif mode=='weaving':cs=m['A']['make_specs']()
        else:
            fresh=runpy.run_path(str(E/'delivery-shop-Codex.py'))['make'](m['A'])
            cs=fresh
            if mode=='numbers':
                cs={}
                for k,s in fresh.items():
                    if '/mixed/'in k:
                        cs['words/'+k]=s
                        cs['digits/'+k]=dict(s,request=s['request'].replace('six rivets','6 rivets'))
        assert norm(cs)==ref['specs']
        target=ref['rows']['joint']|unpack(E/'revised-payment-Codex.json.xz').get(mode+'-verified',{})
        if mode in ('fresh','numbers'):
            before=norm(m['run'](('base93',q/'arms/base93.py',cs)))
            assert (q/'arms/base93.py').read_text()==T['build']('base93')
            match(mode,before,target|unpack(J.parent/f'v90-plan/retention-{mode}.json.xz'))
            assert result[mode]['changed']==read(J.parent/f'v89-plan/retention-{mode}.json')[mode]['changed'] and result[mode]['sha256']==read(J.parent/f'v90-plan/retention-{mode}.json')[mode]['sha256']
            after=norm(m['run']((name,path,cs)))
            match(mode,after,before)
            for k,r in after.items():
                a=before[k]
                if a==r:continue
                if a['errors']==r['errors']:
                    assert {f for f in r if r[f]!=a[f]}=={'stages'}
                else:
                    assert a['errors']and not r['errors']
                    assert all(v==a['actual'][key]or v==ref['specs'][k]['expected'][key]for key,v in r['actual'].items())
            (q/f'retention-{mode}.json.xz').write_bytes(lzma.compress(json.dumps({k:r for k,r in after.items()if r!=before[k]},sort_keys=True).encode()))
        else:match(mode,m['run']((name,path,cs)),target)
    if mode not in ('fresh','numbers'):assert norm(result)==read(J.parent/f'v89-plan/retention-{mode}.json'),mode
    (q/f'retention-{mode}.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2])
