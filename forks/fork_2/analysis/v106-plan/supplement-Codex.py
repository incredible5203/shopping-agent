"""Reconcile the independent trail shop and permission schedules with the archived controls."""
from pathlib import Path
import runpy,sys,json
from collections import Counter
J=Path(__file__).resolve().parent
A=J.parent
U=runpy.run_path(str(J/'full-Codex.py'))
read,sha,pack,H,X,D=[U[k]for k in ('read','sha','pack','H','X','D')]
L=runpy.run_path(str(A/'v95-build/beacon-Codex.py'))
def collect():
    ref=read(A/'v105-build/physical-Codex.json')['panels']['beacon']
    source=A.parent/'agent_v105.py'
    assert sha(source.read_bytes())==read(J/'residual-Codex.json')['program']
    pair=H['load'](str(source))
    cs=L['cases']()
    assert sha(pack(cs))==ref['inputs']
    rows={k:H['visit'](L['visit'],pair,cs[k])for k in sorted(cs,reverse=True)}
    assert sha(pack(rows))==ref['observed']
    assert read(J/'screen-inscribed-Codex.json')['results']['beacon']['observed']==ref['observed']
    picks={}
    for k,t in sorted(rows.items()):
        c=cs[k]
        if c['expected']['paid'] and not t['result']['paid']:
            picks[k]=c,t
    print('Lighting',len(picks),Counter(k.split('/')[0]for k in picks),flush=True)
    assert len(picks)==ref['outcomes']['missed']==56
    samples={}
    trace=runpy.run_path(str(A/'v98-plan/path-Codex.py'))['trace']
    for k in ('waive/lamp/set/shared/direct/0','restock/fitted/set/shared/direct/0','restock/fitted/set/shared/direct/1','approve/lamp/set/shared/direct/0'):
        t,log=trace(pair,L['visit'],cs[k])
        assert t==rows[k]
        samples[k]=dict(due=cs[k]['due'],limit=cs[k]['limit'],paid=t['result']['paid'],actions=[a['role']for a in t['actions']],
            answers=cs[k]['answers'],amounts=[a['after'].get('pay_term')for a in log if a['method']=='note_reply'],
            holds=[a['decision']for a in log if a['method']=='purchase_hold'])
    print(samples,flush=True)
    groups,base=U['setup']()
    changes=D['unpack'](J/'full-inscribed-Codex.json.xz')
    table={}
    for n,g in groups.items():
        bucket={}
        for k,(_,c) in g.items():
            b=base[n][k]
            t=changes[n].get(k,b)
            r=X['evaluate'](c,b,t)
            label=c['script']
            x=bucket.setdefault(label,Counter())
            x.update(n=1,control=X['evaluate'](c,b,b)['correct'],candidate=r['correct'],lost=r['lost'],new=r['new'],
                paid=r['charges'],forbidden=r['forbidden_ops'],missed=r['missed'],unfinished=r['unfinished'])
        before=read(A/'v105-build/authority-Codex.json')['groups'][n]['stats']
        after=read(J/'full-inscribed-Codex.json')['stats'][n]
        total=sum(bucket.values(),Counter())
        assert total['n']==before['n']==after['n'] and total['control']==before['correct'] and total['candidate']==after['correct']
        assert not total['new']and not total['lost']
        table[n]=bucket
    return dict(lighting=dict(digest=ref['observed'],misses=sorted(picks),examples=samples),schedules=table)
if __name__=='__main__':
    data=collect()
    dst=J/'schedules-Codex.md'
    lines=['# Additional visit breakdown','', 'The [reproduction](supplement-Codex.py) checks the frozen source against the full trail shop digest and reconstructs each chronological control by its archived observation hashes. The payment, write, miss and unfinished columns describe the disposable candidate. The protected set is separate. All groups have zero lost successes and zero newly classified faults.', '',
        '| Schedule | Buyer script | Visits | v105 correct | Trial correct | Prohibited payments | Prohibited writes | Missed | Unfinished |','|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for n,rows in sorted(data['schedules'].items()):
        for k,r in sorted(rows.items()):
            lines.append('| '+' | '.join([n,k]+[str(r[v])for v in ('n','control','candidate','paid','forbidden','missed','unfinished')])+' |')
    lines+=['','## Trail shop control','','The following data cover all missed visit identifiers and four contrasting examples from the independent lighting shop. The digest covers all 848 visits.','', '```json',json.dumps(data['lighting'],indent=2,sort_keys=True),'```']
    text='\n'.join(lines)+'\n'
    if '--capture'in sys.argv:dst.write_text(text)
    assert dst.read_text()==text
