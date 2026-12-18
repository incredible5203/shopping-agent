"""Re-read visible public receipts and repeated checkout observations, without running a winner."""
from collections import Counter,defaultdict
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import check
import history

def probe(a):
    q=check.p.initial(a)
    q.id_key=q.price_key=q.units_key=None
    totals=defaultdict(Counter)
    shape_errors=Counter()
    for rec in csv.DictReader(history.INDEX.open()):
        race=rec['race']
        eid=rec['episode']
        parent=history.CACHE/(f"magic-2026-12-18/race{race}" if race!="54" else "wesley-2026-12-15/race54/raw")
        raw=json.loads(gzip.decompress((parent/"feedback"/eid[:2]/(eid+".json.gz")).read_bytes()))
        data=raw.get("body",raw)
        assert sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()==rec["feedback_sha256"]
        calls=[c for t in data['interaction'] for c in t['calls']]
        family=totals[rec['family']]
        family['episodes']+=1
        passed=rec["result"]=="passed"
        for c in calls[:-1]:
            obs=c['observation']
            if c["tool_name"]==calls[-1]["tool_name"] and c["args"]==calls[-1]["args"] and rec["terminal"]=="placed_order":
                family['earlier_same_order']+=1
                family['explicit_refusal']+=int(q.purchase_refused(dict(observation=obs)))
            expected=history.cart(obs)
            if not expected:
                continue
            bag,value=expected
            lines=obs.get("current_selection")
            if lines and all(type(t.get("number")) is int and type(t.get("amount")) is int for t in lines):
                assert sum(t['number'] * t['amount'] for t in lines)==value
                bag=sorted((history.sku(t).pop(),t["number"]) for t in lines)
                family["corrected_unit_key"]+=1
            q.rows={i:{} for i,_ in bag}
            read=q.read_basket(obs)
            matched=bool(read and sorted(read[0].items())==bag and not read[4])
            due=bool(matched and read[2]==value)
            family['structured']+=1
            family['matched_lines']+=int(matched)
            family['matched_amount']+=int(due)
            if passed:
                family['in_success']+=1
                family['amount_in_success']+=int(due)
            if not due:
                shape_errors[' '.join(sorted(obs.keys()))]+=1
    counts=sum(totals.values(),Counter())
    assert counts['episodes']==720
    return dict(totals=counts,by_family=totals,unmatched_shapes=shape_errors)

if __name__=="__main__":
    path=check.FORK/("agent_v1.py" if "--frozen" in sys.argv else "agent.py")
    print(json.dumps(probe(check.load(path)),indent=1,sort_keys=True))
