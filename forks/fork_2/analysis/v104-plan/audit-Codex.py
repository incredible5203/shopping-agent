"""Audit irreversible changes, per-product slices and actual resources outside the trial scorer."""
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,json,lzma,sys
J=Path(__file__).resolve().parent
def read(n):return json.loads((J/(n+'-Codex.json')).read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def rows(n):
    raw=(J/(n+'-Codex.json.xz')).read_bytes()
    assert sha(raw)==read(n)['archive']
    return json.loads(lzma.decompress(raw))
def describe():
    v=read('verified')
    assert all(sha((J/k).read_bytes())==h for k,h in v['evidence'].items())
    affected=rows('screen-renew')
    failures={(n,k):g for n,k,g in rows('residual')['failures']}
    assert set(failures)<={(n,k)for n,g in affected.items()for k in g}
    stats=defaultdict(Counter)
    axes=read('residual')['axes']
    for n,g in affected.items():
        for k,(c,b,t)in g.items():
            r=t['result']
            assert b['contacts']==t['contacts'] and r['end']=='refuse' and not r['paid']
            assert not r['receipt'] and not any(a['role']=='buy'for a in t['actions'])
            assert all(t['effort'][f]<=b['effort'][f]for f in ('requests','reads','steps','contacts','models','cost','edits'))
            assert r['writes']==b['result']['writes'][:len(r['writes'])]
            correct=r==c['expected']
            if n=='nursery':
                assert correct and r==b['result'] and not r['writes']
                assert t['frames'][-1]['ledger']==r['cart']!=b['frames'][-1]['ledger']
            elif n=='studio':
                assert correct and r['writes']==c['expected']['writes']
            else:
                assert correct==bool(c['initial'])and len(r['writes'])==int(not c['initial'])
            gain=int((n,k)in failures and correct)
            change=Counter(visits=1,gains=gain,remaining=int(not correct),stopped=int(bool(b['result']['paid'])),
                           removed=len(b['result']['writes'])-len(r['writes']),higher=int(len(t['attempts'])>len(b['attempts'])),
                           proposals=len(t['attempts'])-len(b['attempts']),sent=len(t['actions'])-len(b['actions']),
                           reads=t['effort']['reads']-b['effort']['reads'])
            for label in ('all',n):stats[label].update(change)
            for axis,values in axes.items():
                label=dict(panel=n,units=sum(c['target'].values()),items=len(c['target']),dialogue=len(c['answers'])).get(axis,c.get(axis))
                if label is not None:
                    assert str(label)in values
                    stats[axis+'/'+str(label)].update(change)
    t=stats['all']
    assert (t['visits'],t['gains'],t['stopped'],t['removed'],t['remaining'])==(160,96,72,72,16)
    assert t['sent']==-88 and t['proposals']==60 and t['reads']==-16
    out=['# Effects by interface and request','','The [independent audit](audit-Codex.py) checks action prefixes, contacts, completion, stock, the final observed ledger and buyer terms against the frozen control. The columns count visits except for removed write operations and signed changes in local proposals, dispatched steps and reads. Higher counts visits with more proposals. A changed visit can retain a correct outcome. Each axis partitions the applicable observations. Do not sum across axes.','','| Slice | Total | v103 correct | Changed | Gains | Lost | Trial correct | Stopped payments | Writes removed | Higher | Δ proposals | Δ steps | Δ reads |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for axis,values in [('overall',{'all':read('residual')['classes']}),*axes.items()]:
        for label,counts in sorted(values.items()):
            key='all'if axis=='overall'else axis+'/'+label
            t=stats[key]
            before=counts.get('correct',0)
            assert sum(counts.values())==before+t['gains']+t['remaining']
            out.append('| '+' | '.join(map(str,[key,sum(counts.values()),before,t['visits'],t['gains'],0,before+t['gains'],t['stopped'],t['removed'],t['higher'],t['proposals'],t['sent'],t['reads']]))+' |')
    print({k:dict(stats[k])for k in ('all','boundary','studio','nursery')})
    return '\n'.join(out)+'\n'
if __name__=='__main__':
    dest=J/'coverage-Codex.md'
    result=describe()
    if '--capture'in sys.argv:dest.write_text(result)
    assert dest.read_text()==result
