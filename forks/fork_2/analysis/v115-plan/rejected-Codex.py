"""Preserve the disagreement on the 3,312 wide quantity cases after the historical equality gate stopped."""
from pathlib import Path
import runpy,lzma,json,sys
from collections import Counter
K=Path(__file__).resolve().parent
P=K.parent/'v109-plan'
def main(q,out):
    info=json.loads((q/'meta.json').read_bytes())
    assert info['selected']==info['complete']
    ctx=runpy.run_path(str(P/'expanded-Codex.py'))
    env=ctx['run'].__globals__
    env.update(wide=True,q=q,meta=info)
    pack,sha=ctx['pack'],ctx['sha']
    env['deck']=ctx['cases']()
    old=json.load(lzma.open(P/'wide-Codex.json.xz'))
    assert json.loads(pack(env['deck']))==old['inputs']
    rows=json.loads(pack(ctx['run']('selected')[1]))
    assert len(rows)==3312
    before=old['rows']['scale']
    diff={k:[old['inputs'][k],before[k],v]for k,v in rows.items()if before[k]!=v}
    stats=Counter()
    for k,(c,b,r)in diff.items():
        stats.update(changed=1,lost=int(not b['errors']and bool(r['errors'])),gained=int(bool(b['errors'])and not r['errors']),
                     result=int(b['result']!=r['result']),writes=int(b['result']['writes']!=r['result']['writes']),
                     contacts=int(b['contacts']!=r['contacts']),more=int(len(r['actions'])>len(b['actions'])))
    data=lzma.compress(pack(diff),preset=3)
    (out/'rejected-wide-Codex.json.xz').write_bytes(data)
    summary=dict(archive=sha(data),stats=stats,scripts=Counter(k.split('/')[2]for k in diff),program=info['selected'],control=sha(pack(before)))
    (out/'rejected-wide-Codex.json').write_text(json.dumps(summary,indent=1,sort_keys=True)+'\n')
    print(summary)
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
