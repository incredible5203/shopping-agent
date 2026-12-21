"""Trace reply state and actual effects under different interpretations of the same words."""
from pathlib import Path
import runpy,lzma,json,sys
J=Path(__file__).resolve().parent
C=runpy.run_path(str(J/'contrast-Codex.py'))
G,H,D,pack,sha,read=[C[k] for k in ('G','H','D','pack','sha','read')]
base=runpy.run_path(str(J.parent/'v98-plan/path-Codex.py'))
trace=base['trace']
trace.__globals__.update(H=dict(H,visit=C['visit']))
trace.__globals__['fields'].extend('fee_turn free_seen delivery_term count_lock withdraw_at requested_lines msg_limit cancelled_order refused_baskets reply_failed payment_context tag_left free_due checkout_quote_checked cart_lines checkout_quote_start'.split())
def run(q):
    root=q
    out={}
    g=C['decks']()
    for stem,q,arms in [('contrast',root,['base103','quiet','duplicate','stock','stop','refresh','pause','plan','dispatch','target']),
                        ('renewed',root/'phase3',['base103','early','empty','renew'])]:
        meta=read(q/'meta.json')
        data=D['unpack'](J/(stem+'-Codex.json.xz'))
        for a in arms:assert sha((q/f'arms/{a}.py').read_bytes())==meta[a]['sha256']
        pairs={a:H['load'](str(q/f'arms/{a}.py'))for a in arms}
        for n,rows in g.items():
            for k,(m,c)in sorted(rows.items()):
                b=data['base'][n][k]
                assert c==data['inputs'][n][k]
                tag=stem+'/'+n+'/'+c['script']+('/ready'if c['initial']==c['target']else '/partial')
                if not any(k in data['changes'][a][n]for a in arms)and n not in ('boundary','studio','nursery'):continue
                if any(k in data['changes'][a][n] and G['errors'](c,data['changes'][a][n][k])-G['errors'](c,b)for a in arms):tag+='/adverse'
                if tag in out:continue
                sample=out[tag]=dict(key=k,answers=c['answers'],request=c['request'],expected=c['expected'],arms={})
                for a,pair in pairs.items():
                    r,events=trace(pair,m,c)
                    assert r==data['changes'][a][n].get(k,b),(n,k,a)
                    sample['arms'][a]=dict(events=events,effects=r['actions'],result=r['result'],
                        timing=G['timing'](c,r)if 'allowed'in c else None,faults=sorted(G['errors'](c,r)))
    return out
if __name__=='__main__':
    rows=run(Path(sys.argv[1]))
    raw=lzma.compress(pack(rows),preset=3)
    (J/'path-Codex.json.xz').write_bytes(raw)
    brief={}
    for k,item in rows.items():
        def view(r):
            return dict(faults=r['faults'],paid=r['result']['paid'],edits=len(r['result']['writes']),
                        hold=[t['decision']for t in r['events']if t['method']=='purchase_hold'][-1:],
                        turns=[[t['after'].get(x)for x in ('msg_used','msg_limit','delivery_turn','pay_term','cart_rule','cart_pause','cancelled_order')]
                               for t in r['events']if t['method']=='note_reply'])
        brief[k]={a:view(r)for a,r in item['arms'].items()}
    report=dict(archive=sha(raw),examples=len(rows),runs=sum(len(x['arms'])for x in rows.values()),comparisons=brief)
    (J/'path-Codex.json').write_text(json.dumps(report,indent=1,sort_keys=True)+'\n')
    print(report['examples'],report['runs'])
