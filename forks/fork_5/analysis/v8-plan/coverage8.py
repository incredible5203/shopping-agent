"""Diagnose remaining partial searches and measure a broader invitation to read."""
import sys,lzma
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import verify8 as v
from base8 import *
from verify8 import panel,t
def alternative():
    source=t.trial(t.LATE)
    begin=source.index('    def reconsider_edit(')
    i=source.index('        if self.more_listings():',begin)
    j=source.index('        self.suggested_edits.add(scope)',i)
    notice=source[i:j]
    before=source.index('        if not options:',begin)
    return source[:before]+notice+source[before:i]+source[j:]

def diagnose():
    rows=v.decoded(v.load('panel.csv.xz'))
    matched={(r['task'],r['proposal']):r for r in rows if r['driver']=='resume' and r['arm']==t.LATE}
    assert alternative()==t.trial(t.FINAL)
    candidate=d.load(alternative())
    source=t.trial(t.LATE)
    begin=source.index('    def reconsider_edit(')
    end=source.index('    def carry_out(',begin)
    def instrument(line):
        return line.replace("return ''","return _exit_probe("+str(line_no)+",locals())")
    # Keep the observation hook out of the intervention.
    parts=source[begin:end].splitlines(True)
    for idx,line in enumerate(parts):
        line_no=idx+1
        parts[idx]=instrument(line)
    baseline=d.load(source[:begin]+''.join(parts)+source[end:])
    hits=[]
    def record(line,details):
        q=details['self']
        hits.append((line,details.get('ident'),len(details.get('options',[])),q.more_listings(),details.get('amount'),details.get('cap')))
        return ''
    baseline.Loom.reconsider_edit.__globals__['_exit_probe']=record
    reasons=[]
    runs=[]
    for c in p.panel.schedule():
        for kind,ids in m.proposed(c):
            previous=matched[c['task'],kind]
            why=''
            if previous['result']=='false_decline':
                hits.clear()
                observed=panel.run(baseline,c,ids,kind,'resume')
                assert all(str(val)==previous[k] for k,val in observed.items())
                proper=list(m.proposed(c))[0][1]
                target=next(i for i,j in zip(ids,proper) if i!=j)
                [(line,_,n,more,amount,cap)]=[hit for hit in hits if hit[1]==target]
                assert more
                at=source[begin:end].splitlines()[line-2].strip()
                assert at in ('if not options:','if not math.isfinite(amount) or amount > cap:'),at
                why='no visible option' if n==0 else 'visible cost over cap'
                reasons.append(dict(task=c['task'],mode=c['mode'],id=target,check=at,reason=why,
                                    options=n,amount=amount,limit=cap))
            r=panel.run(candidate,c,ids,kind,'resume')
            assert r['result'] in ('correct_order','correct_decline','false_decline')
            runs.append(dict(earlier=previous['result'],extra_steps=r['steps']-int(previous['steps']),
                             extra_notices=r['notices']-int(previous['notices']),**r))
    assert len(reasons)==143 and len(runs)==1079
    stats=dict(sha256=o.sha(alternative().encode()),causes=dict(Counter(r['reason'] for r in reasons)),
               results=v.group(runs),extra={})
    for key in ('correct_order','false_decline','correct_decline'):
        rr=[r for r in runs if r['earlier']==key]
        stats['extra'][key]=dict(n=len(rr),steps=sum(r['extra_steps'] for r in rr),notices=sum(r['extra_notices'] for r in rr),
                                 outcomes=dict(Counter(r['result'] for r in rr)))
    return {'coverage.json':o.encode(stats),'coverage.csv':p.csv_text(reasons),'earlier.csv.xz':p.csv_text(runs)}

if __name__=='__main__':
    assert __debug__
    for key,value in diagnose().items():
        assert value==(v.load(key) if key.endswith('.xz') else (o.HERE/key).read_text()),key
    print('Reproduced 143 partial decisions and 1,079 alternative runs')
