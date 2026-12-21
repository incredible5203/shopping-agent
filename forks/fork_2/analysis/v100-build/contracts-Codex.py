"""Fresh script checks with the independently constructed artifact and isolated output paths."""
import json,sys,runpy,lzma,time
from pathlib import Path
from itertools import zip_longest
J=Path(__file__).resolve().parent
P=J.parent/'v100-plan'
I=runpy.run_path(str(J/'implement-Codex.py'))
read,sha=I['read'],I['sha']
def run(q):
    source=q/'arms/reply100.py'
    assert sha(source.read_bytes())==I['PIN']
    root=q/'contracts'
    root.mkdir(exist_ok=True)
    if '--remaining'not in sys.argv:
        t=runpy.run_path(str(P/'trials-Codex.py'))
        t['build'](root,I['F']/'agent_v99.py')
        assert (root/'arms/reply.py').read_bytes()==source.read_bytes()
        (root/'arms/reply.py').write_bytes(source.read_bytes())
        X=runpy.run_path(str(P/'contrast-Codex.py'))
        d=X['D']['unpack'](P/'contrast-Codex.json.xz')
        groups=X['decks']()
        batches=[[(n,k,m,c)for k,(m,c)in group.items()]for n,group in groups.items()]
        mixed=[x for batch in zip_longest(*batches)for x in batch if x]
        times={}
        for arm in ('reply','base99','rename'):
            pair=X['H']['load'](str(root/f'arms/{arm}.py'))
            st=time.process_time()
            start=time.monotonic()
            for n,k,m,c in reversed(mixed):
                assert c==d['inputs'][n][k]
                obs=X['visit'](m,pair,c)
                assert obs==d['changes'][arm][n].get(k,d['base'][n][k]),(n,k,arm)
            times[arm]=[time.process_time()-st,time.monotonic()-start]
            print(arm,len(mixed),times[arm],flush=True)
        assert len(mixed)==1434
        (q/'effort.json').write_text(json.dumps(times,sort_keys=True,indent=1)+'\n')
    else:
        assert (root/'arms/reply.py').read_bytes()==source.read_bytes()
        assert set(read(q/'effort.json'))=={'base99','rename','reply'}
    for study in ('wording','headroom','follow','shipping','retained'):
        if '--remaining'in sys.argv and study in ('wording','headroom','follow'):continue
        script=P/(study+'-Codex.py')
        code=script.read_text().replace('(J/','(root/').replace("runpy.run_path(str(root/'contrast-Codex.py'))","runpy.run_path(str(J/'contrast-Codex.py'))")
        # Only the output directory moves. All original assertions run.
        target=study+('-reply'if study=='retained'else '')+'-Codex.json'
        script2=root/script.name
        script2.write_text('root='+repr(str(root))+'\n'+code.replace('J=Path(__file__).resolve().parent','J=Path('+repr(str(P))+')\nroot=Path(root)'))
        import subprocess
        subprocess.run([sys.executable,'-IB',str(script2),str(root),'reply'],check=True)
        for f in (target,target+'.xz'):
            if (P/f).exists():assert (root/f).read_bytes()==(P/f).read_bytes(),f
        print('Checked',study,flush=True)
if __name__=='__main__':run(Path(sys.argv[1]))
