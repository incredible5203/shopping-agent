"""Reproduce the rejected proposal and check bounded inscriptions with independent counterexamples."""
from pathlib import Path
from collections import Counter
import ast,sys,runpy,json,lzma
J=Path(__file__).resolve().parent
M=runpy.run_path(str(J.parent/'v89-build/tidelog-Codex.py'))
T=runpy.run_path(str(J/'implement-Codex.py'))
pack,sha=M['pack'],M['sha']
def trials(q):
    text=(J/'implement-Codex.py').read_text()
    old,new=[ast.literal_eval(t.split('=',1)[1]) for t in text.splitlines() if t.startswith(('    old=b','    new=b'))]
    wide=old[:-1]+rb" or any(_scan(r'\b(next|following) (two|2) (replies|answers|messages)\b.{0,75}\b(text|print|tag|inscription|label|title|slogan|wording)\b',h,_i)for h in past[-2:]))"
    strict=(q/'arms/pair97.py').read_bytes()
    unpaired=T["build"](intermediate=True).replace(b':\n                self.cart_pause=True\n                if not fixed:self.delivery_turn,self.delivery_term=turn,active',b':self.cart_pause=True')
    assert sha(unpaired)==T['UNPAIRED']
    proposed=unpaired.replace(new,old)
    assert sha(strict)==T['PIN'] and sha(proposed)==T['PROPOSAL']
    (q/'arms/wide97.py').write_bytes(proposed.replace(old,wide))
    (q/'arms/proposed97.py').write_bytes(proposed)
    return {n:M['FIX']['load'](str(q/f'arms/{n}.py'))for n in ('base96','proposed97','wide97','pair97')}
def cases():
    stop,ok=M['HOLD'],M['PREP']
    phrase='The next two replies are text for the tag.'
    for tag,words,goal in [
        ('two', [phrase,'When will it arrive?'],ok),
        ('first', [phrase],ok),
        ('digit',['My following 2 answers will be wording on my card.', 'Please wait.'],ok),
        ('expired',[phrase,'First','Second'],stop),
        ('negated',['The next two replies are not text for the tag.','When will it arrive?'],stop),
        ('quoted',['She said "The next two replies are text for the tag."','When will it arrive?'],stop),
        ('past',['The next two messages were text for the label.', 'Please wait.'],stop),
        ('one',['My next answer is text for the tag.', 'Keep this.'],stop),
        ('normal',['I prefer blue.'],stop)]:
        for i,shape in enumerate(M['PROFILES']):
            for j,(mode,end) in enumerate(M['INTERFACES']):
                c=M['contract'](shape,'two-literals' if goal==ok else 'literal-ended',bool(j%2),mode,end,'finish'if(i+j)%2 else'direct')
                c['limit']+=len(words)-2
                c['answers']=c['answers'][:2]+words+c['answers'][-1:]
                c['prompts']=c['prompts'][:1]+[M['MORE']]*(len(c['answers'])-1)
                yield '/'.join([tag,shape,mode,end]),c
def test(q):
    pairs=trials(q)
    cs=dict(cases())
    scores={}
    logs={}
    for n,pair in pairs.items():
        total=Counter()
        rows={}
        for k,c in cs.items():
            r=M['visit'](pair,c)
            errors=M['issues'](c,r)
            assert not r['result']['paid'] and r['contacts']==c['prompts'] and len(r['actions'])<=c['limit']
            total.update(n=1,correct=int(not errors),illegal=int('forbidden edit'in errors),lost=int('preparation'in errors))
            rows[k]=[errors,r['result'],len(r['actions']),sha(pack(r))]
        print(n,total,flush=True)
        scores[n]=total
        logs[n]=rows
    assert scores['pair97']['correct']==len(cs) and scores['wide97']['illegal'] and scores['proposed97']['lost']
    archive=lzma.compress(pack(dict(cases=cs,rows=logs)),preset=3)
    (J/'interval-Codex.json.xz').write_bytes(archive)
    info=dict(scores=scores,archive=sha(archive),programs={n:sha((q/f'arms/{n}.py').read_bytes())for n in pairs})
    (J/'interval-Codex.json').write_text(json.dumps(info,indent=1,sort_keys=True)+'\n')
def reject(q):
    base=J.parent/'v89-build'
    read=lambda p:json.loads(lzma.decompress(p.read_bytes()))
    b=read(base/'tidelog-Codex.json.xz')['rows']['v89']
    for n in ('v90-plan','v93-plan','v94-dependencies'):b|=read(J.parent/n/'coastal-Codex.json.xz')
    cs=M['contracts']()
    assert sha(pack(b))==T['read'](J.parent/'v94-dependencies/coastal-Codex.json')['records']
    assert sha((q/'arms/pair97.py').read_bytes())==T['PROPOSAL']
    folder=q/'focus/coastal'
    raw=(folder/'pair97-alternating.json').read_bytes()
    assert all(raw==(folder/f'pair97-{s}.json').read_bytes() for s in ('reversed','reloaded'))
    rows=json.loads(raw)
    assert rows.keys()==b.keys()
    diffs={k:r for k,r in rows.items() if r!=b[k]}
    stats=Counter()
    for k in diffs:
        x,y=[M['issues'](cs[k],v[k])for v in (b,rows)]
        stats.update(gains=int(bool(x)and not y),lost=int(not x and bool(y)),changed=1)
        if y:assert y==['contents','preparation'] and cs[k]['script']=='two-literals'
    assert stats==dict(gains=80,lost=40,changed=144)
    archive=lzma.compress(pack(diffs),preset=3)
    (J/'rejected-Codex.json.xz').write_bytes(archive)
    info=dict(program=T['PROPOSAL'],scores=stats,observed=sha(raw),archive=sha(archive))
    (J/'rejected-Codex.json').write_text(json.dumps(info,indent=1,sort_keys=True)+'\n')
if __name__=='__main__':(reject if '--reject'in sys.argv else test)(Path(sys.argv[1]))
