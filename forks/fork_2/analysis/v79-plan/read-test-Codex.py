"""Estimate the effect of suppressing just the second preflight read. Leave checkout verification intact."""
from pathlib import Path
from collections import Counter
import json,sys,runpy
from hashlib import sha256
J=Path(__file__).parent
def trial():
    t=runpy.run_path(str(J/'trials-Codex.py'))
    key='if self.cart_touched and self.cart_seen_at<self.cart_at and self.role(\'cart_view\')and'
    s=t['one'](t['build']('layout'),key,key+" (not self.step_rows or self.step_rows[-1][3]!=self.role('cart_view'))and")
    assert len(s.encode())<900000
    return s
def measure(ref,rows):
    diag=runpy.run_path(str(J/'diagnostics-Codex.py'))
    changed=[k for k in rows if ref[k]!=rows[k]]
    def more(k):return [n for n in changed if rows[n][k]>ref[n][k]]
    return dict(sha256=sha256(trial().encode()).hexdigest(),changed=sorted(changed),
          gains=sorted(k for k in changed if ref[k]['grade']<rows[k]['grade']),
          losses=sorted(k for k in changed if ref[k]['grade']>rows[k]['grade']),
          decisions=sorted(k for k in changed if ref[k]['final']!=rows[k]['final']),
          increased={k:sorted(more(k))for k in ('model_calls','messages','cost','steps')},
          result=diag['summarize'](rows.values(),'acts'))
def run(q):
    c=runpy.run_path('forks/fork_2/analysis/v74-plan/pack-Codex.py')
    (q/'arms/read_once.py').write_text(trial())
    def index(rows):return {r['scenario']+'/'+r['stub']:r for r in rows}
    ref=index(json.loads((q/'pack-nrac.json').read_bytes()))
    rows=index(c['run']('read_once'))
    assert ref.keys()==rows.keys()
    return dict(summary=measure(ref,rows),delta={k:r for k,r in rows.items()if r!=ref[k]})
if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).parent),sort_keys=True,separators=(',',':')))
