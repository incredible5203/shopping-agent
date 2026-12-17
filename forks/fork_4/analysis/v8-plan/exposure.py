"""Audit attempted orders inside preserved prefixes. A divergent prefix receives no inferred score."""
from collections import Counter
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import capacity as c
import history8

def audit(paid):
    counts=Counter()
    for r in c.read(c.HERE.parent/'v3-plan/prefixes.json')['rows']:
        folder=paid/(r['cell']+'-v2-s0')/'worlds'
        file,=folder.glob('*-'+r['task']+'.json')
        x=c.read(file)
        n=r['trial']['actions']
        seq=[z['name'] for z in x['canonical_calls'][:n]]
        obs=x['canonical_observations'][:n]
        orders=[i for i,name in enumerate(seq) if name=='submit_purchase']
        counts['assignments']+=1
        counts['attempts']+=len(orders)
        counts['repeated']+=int(len(orders)>1)
        for i in orders:
            if 'refusal' not in obs[i]:
                continue
            counts['checkout_refusal']+=1
            j=next((k for k in orders if k>i),None)
            if j is None:
                counts['without_later_payment']+=1
                continue
            updated='put_quantity' in seq[i+1:j]
            key='immediate' if i+1==j else 'after_edit' if updated else 'after_other_action'
            counts[key]+=1
            if r['trial']['stop'] is None and r['logged']['original_credit']:
                counts[key+'_credited']+=1
    assert counts['attempts']==82 and counts['repeated']==24 and counts['checkout_refusal']==26
    assert counts['immediate']==2 and counts['immediate_credited']==1
    return counts

def run(paid):
    # Apply the same mechanical hold after *every* nonterminal purchase.
    # This loses the distinction between changed requirements and an unsafe repeat.
    text=c.reduced()
    marker="        if name==buy and order and not data.get('finished'):\n"
    assert text.count(marker)==1
    path=c.LAB/'blind.py'
    path.write_text(text.replace(marker,marker+'          self.stale_order=self.cart_lines.copy()\n'))
    result=history8.review(path,paid,'blind')
    return dict(observed=audit(paid),blanket_hold=dict(sha256=result['sha256'],summary=result['summary'],
                confirmed_before_stop=result['confirmed_before_stop']))

if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
