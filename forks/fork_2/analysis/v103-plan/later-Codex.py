"""Follow a neutral question with empty transport, a price change or a real grant."""
from pathlib import Path
from copy import deepcopy
import sys,runpy,json,lzma
J=Path(__file__).resolve().parent
W=runpy.run_path(str(J/'contrast-Codex.py'))
C,H,read,sha,pack=[W[k] for k in ('C','H','read','sha','pack')]
def cases():
    out={}
    for k,(m,c)in W['decks']()['extra'].items():
        if not k.startswith('blank/'):continue
        for tag,answer in (('empty',''),('spaces',' \t'),('wrapped',{'reply':''}),('eta','When will the order arrive?')):
            for what,release,fee in [('wait',[],0),('grant',['Please pay now.'],0),('rise',['Please pay now.'],3)]:
                t=deepcopy(c)
                t.update(script=tag+'-'+what,answers=c['answers'][:1]+[answer]+release,
                         prompts=[c['prompts'][0]]*(2+len(release)),fee=fee)
                if what=='grant':
                    t['goal']='buy'
                    t['expected'].update(paid=c['due'],receipt=c['target'],end='buy')
                out[t['script']+'/'+k]=t
    return m,out
def run(q):
    m,cs=cases()
    meta=read(q/'meta.json')
    paths={a:q/f'arms/{a}.py'for a in ('base102','scoped')}
    for a,p in paths.items():assert sha(p.read_bytes())==meta[a]['sha256']
    before=paths['scoped'].read_text()
    old='elif self.reply_failed or topic and(not known or full(inscription,instruction)'
    assert before.count(old)==1
    trial=before.replace(old,old.replace('or topic','or prior_eta and not words.strip()or topic'))
    paths['carry']=q/'late-answer.py'
    paths['carry'].write_text(trial)
    rows={}
    for a,p in paths.items():
        pair=H['load'](str(p))
        rows[a]=json.loads(pack({k:W['visit'](m,pair,c)for k,c in cs.items()}))
    raw=lzma.compress(pack(dict(inputs=cs,rows=rows)),preset=3)
    report=dict(archive=sha(raw),programs={a:sha(p.read_bytes())for a,p in paths.items()},
                stats={a:C['score']({'later':cs},{'later':rows['base102']},{'later':r})for a,r in rows.items()})
    return raw,report
if __name__=='__main__':
    raw,r=run(Path(sys.argv[1]))
    for a,t in r['stats'].items():print(a,t['all'])
    f=J/'later-Codex.json'
    if '--capture'in sys.argv:
        f.write_text(json.dumps(r,sort_keys=True,indent=1)+'\n')
        f.with_suffix('.json.xz').write_bytes(raw)
    assert read(f)==r and f.with_suffix('.json.xz').read_bytes()==raw
