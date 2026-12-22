"""Join every failing physical visit to its script, a traced pair and the alternative that changed it."""
from pathlib import Path
import runpy,sys,io,csv,json
from collections import Counter
K=Path(__file__).resolve().parent
P=runpy.run_path(str(K/'panels-Codex.py'))
clusters={
    'restart':'aqua/renew camp/restart ceramic/cancel-prepare-pay challenge/release-delayed challenge/release-valid foil/direct-restart trail/cancel-resume-pay trail/stop-restart',
    'negative':'aqua/spaced-negation boundary/negative',
    'reported time':'aqua/third-past boundary/past late/swap-future',
    'literal':'aqua/late-next-normal holdout/late-label isolate/cancel-1-question-copy isolate/stop-1-question-copy late/hidden late/label late/paused late/revoked late/rising',
    'prepare or reprice':'aqua/prepare-gap aqua/renew-rise holdout/prepare late/reprepare late/restart-cost',
    'pause lost':'aqua/cancel-hesitate aqua/stop-decline',
    'live stop':'aqua/after aqua/buyer-stop aqua/real-stop aqua/stop isolate/stop-1-immediate-live isolate/stop-1-question-live',
    'spacing and timing':'aqua/later-whitespace aqua/later aqua/spaced holdout/late holdout/receipt isolate/cancel-3-question-live isolate/stop-3-immediate-live isolate/stop-3-question-live late/cancel late/live-spaces late/wait-cancel'}
def build():
    index={k:kind for kind,cases in clusters.items()for k in cases.split()}
    assert len(index)==sum(len(c.split())for c in clusters.values())==46
    data=P['raw'](K/'base-visits-Codex.json.xz')
    trials=P['raw'](K/'interruptions-Codex.json.xz')
    events=P['raw'](K/'final/trace-pairs-Codex.json.xz')
    assert set(events)==set(trials['keys'])
    buf=io.StringIO()
    w=csv.writer(buf,delimiter='\t',lineterminator='\n')
    w.writerow(['group','case','intent','last_messages','fees_delta','v118_errors','charge','cart','trace_case','final_reply_state','alternative_effects_on_trace'])
    summary={}
    for k,r in sorted(data['rows'].items()):
        if not r['errors']:continue
        n,key=k.split('/',1)
        c=data['inputs'][n][key]
        label=k.rsplit('/',3)[0]
        group=index[label]
        t=k if k in events else label+('/linked/sparse/finish'if c['shape']=='linked'else'/single/full/direct')
        ref=data['rows'][t]
        assert ref['errors']==r['errors']and events[t]['base']['errors']==ref['errors']
        state=events[t]['base']['replies'][-1]['final']
        end={f:state[f]for f in ('ban','msg','eligible','recent','self.pay_term','self.cart_pause','self.cancelled_order','self.delivery_turn','self.mandate','self.copy_left','self.grant_note')if f in state}
        delta={a:v[t]['errors']for a,v in trials['delta'].items()if t in v and v[t]['errors']!=r['errors']}
        z=r['visit']['result']
        w.writerow([group,k,c['goal'],json.dumps(c['answers'][-3:]),c['fee_change'],','.join(r['errors']),z['charge'],
            json.dumps(z['cart']),t,json.dumps(end,sort_keys=True),json.dumps(delta,sort_keys=True)])
        summary.setdefault(group,Counter()).update(n=1)
        summary[group].update(r['errors'])
    assert sum(v['n']for v in summary.values())==368
    return buf.getvalue(),summary
if __name__=='__main__':
    text,summary=build()
    p=K/'losses-Codex.tsv'
    if '--write'in sys.argv:p.write_text(text)
    assert p.read_text()==text
    print(summary)
