"""Diagnose price/quantity ambiguity separately and with the chosen authorization changes."""
from pathlib import Path
import sys,runpy,json,tokenize
from functools import lru_cache
J=Path(__file__).parent
T=runpy.run_path(str(J/'trials-Codex.py'))
A=runpy.run_path(str(J/'read-test-Codex.py'))
@lru_cache(None)
def source(arm):
    s=T['build']('nrac'if arm=='paired'else 'layout')
    key='quantity=[k for k in line if _words(k)in('
    if arm in ('single','joined','last','jointlast'):
        start="        for size in range(len(labels),0,-1):"
        cond='1' if arm in ('single','joined') else '1 if self.msg_limit-self.msg_used<=1 else len(labels)'
        target=T['one'](s,start,start.replace('len(labels)',cond))
        if arm in ('single','last'):return target
        s=target
    if arm=='broad':return T['one'](s,key,key.replace('if ','if k!=self.price_key and '))
    assert arm in ('narrow','paired','joined','jointlast')
    text="quantity=[k for k in line if not(not write and k==self.price_key=='amount' and 'item_count'in line) and _words(k)in("
    s=T['one'](s,key,text)
    if len(s.encode())>=900000:
        lines=s.splitlines(True)
        for t in [t for t in T['L']['tokens'](s)if t.type==tokenize.NL and t.line=='\n'][:30]:
            lines[t.start[0]-1]=''
        s=''.join(lines)
    return s
def measure(ref,rows,arm):
    f=A['measure']
    old=f.__globals__['trial']
    try:
        f.__globals__['trial']=lambda:source(arm)
        return f(ref,rows)
    finally:f.__globals__['trial']=old
def run(q,arm):
    c=runpy.run_path('forks/fork_2/analysis/v74-plan/pack-Codex.py')
    raw=source(arm).encode()
    assert len(raw)<900000
    (q/f'arms/{arm}.py').write_bytes(raw)
    def index(rows):return {r['scenario']+'/'+r['stub']:r for r in rows}
    ref=index(json.loads((q/'pack-nrac.json').read_bytes()))
    rows=index(c['run'](arm))
    assert ref.keys()==rows.keys()
    return dict(summary=measure(ref,rows,arm),delta={k:r for k,r in rows.items()if r!=ref[k]})
if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).parent,sys.argv[2]),sort_keys=True,separators=(',',':')))
