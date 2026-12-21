"""Reconcile each selected candidate observation with the accepted v87 outcome."""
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
    name='terms88'
    path=q/f'arms/{name}.py'
    assert path.read_text()==T['build'](name)
    result={}
    def match(tag,rows,expected):
        rows=norm(rows)
        if rows!=expected:
            diffs=[k for k in rows if rows[k]!=expected[k]]
            raise AssertionError((tag,len(diffs),diffs[:4]))
        result[tag]=dict(n=len(rows),sha256=sha256(json.dumps(rows,sort_keys=True).encode()).hexdigest())
        print(tag,len(rows),'match',flush=True)
    if mode=='edits':
        with redirect_stdout(io.StringIO()):
            edits=runpy.run_path(str(E/'recheck-edits-Codex.py'))['compare'](q,[name])[name]
        orig=read(E/'selected-Codex.json')['edits']['verified']
        assert edits==dict(orig,bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest())
        result['edits']=edits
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
        match(mode,m['run']((name,path,cs)),target)
    (q/f'retention-{mode}.json').write_text(json.dumps(result,sort_keys=True,indent=1)+'\n')
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2])
