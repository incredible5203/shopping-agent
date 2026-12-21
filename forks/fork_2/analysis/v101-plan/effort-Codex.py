"""Separate local vetoes from attempted and dispatched operations on the changed paths."""
import json,lzma,sys
from pathlib import Path
from collections import Counter
J=Path(__file__).resolve().parent
def read(n):return json.loads(lzma.decompress((J/(n+'-Codex.json.xz')).read_bytes()))
def compare(rows):
    t=Counter()
    for b,a in rows:
        t['visits']+=1
        delta=len(a['attempts'])-len(b['attempts'])
        if delta>0:
            t['higher']+=1
            assert b['result']!=a['result'] and len(b['actions'])>=len(a['actions'])
        t['largest']=max(t['largest'],delta)
        t['attempts']+=delta
        assert b['contacts']==a['contacts']
        reads=[]
        for sign,x in ((-1,b),(1,a)):
            count=0
            for event in x['attempts']:
                key='sent'if event['dispatched']else 'cart'if event['edit_veto']else 'payment'if event['pay_veto']else 'other'
                t[key]+=sign
                if key!='sent'and event['to']!=event['step']:
                    assert event['to']==event['step']+1 and x['actions'][event['step']]['role']=='cart_view'
                    count+=1
            reads.append(count)
        assert reads[1]<=reads[0]
        t['reads']+=reads[1]
    assert t['attempts']==sum(t[k] for k in ('sent','cart','payment','other'))
    assert t['largest']<=3 and not t['other'] and t['sent']<=0
    return t
def report():
    d=read('contrast')
    results={}
    for arm in ('revision','protect','failed','protected','combined'):
        results[arm]=compare((d['base'][n][k],a)for n,v in d['changes'][arm].items()for k,a in v.items())
    results['primary']=compare((b,a)for g in read('screen-combined').values()for c,b,a in g.values())
    assert results['primary']['attempts']==448 and results['combined']['attempts']==332
    lines=['# Attempts on changed visits','',
    'All deltas use frozen v100 as the control. Higher counts visits with more attempts. Maximum is the largest increase on one visit. Cart and payment count locally rejected proposals. Sent counts actual calls. The primary panel and the comparison panel have separate denominators. Every positive increase accompanies a changed result. The [check](effort-Codex.py) requires identical contacts. A refusal can contain a nested cart read. Each such interval must contain exactly one read and its count cannot rise on a visit. The combined comparison contains three such reads on each side.','',
    '| Comparison | Changed | Higher | Maximum | Attempts Δ | Cart Δ | Payment Δ | Sent Δ |',
    '|---|---:|---:|---:|---:|---:|---:|---:|']
    for name,r in results.items():
        lines.append('| '+name+' | '+' | '.join(str(r[k])for k in ('visits','higher','largest','attempts','cart','payment','sent'))+' |')
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    text=report()
    p=J/'effort-Codex.md'
    if '--capture'in sys.argv:p.write_text(text)
    assert p.read_text()==text
    print(text)
