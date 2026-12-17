"""Run unmodified candidates with only the original idle suggestions. No injected evidence."""
import json
from pathlib import Path
import sys
import hashlib

HERE=Path(__file__).resolve().parent
REVIEW=HERE.parent/'v13-review'/'discovery'
sys.path.insert(0,str(REVIEW))
from probe import compare, Store, TRIALS
import no_read


def run(path,pin):
    assert __debug__ and hashlib.sha256(path.read_bytes()).hexdigest()==pin
    mod=compare.load(path,pin)
    base={row['name']:row['idle'] for row in json.loads((REVIEW/'results.json').read_text())['rows']}
    rows={}
    for trial in TRIALS:
        store=Store(trial,'idle')
        row=store.trial(mod,trial)
        for k in ('inputs','suggestions','actions'):
            del row[k]
        rows[trial.name]=row
    no_read.PIN=pin
    close=no_read.run(path)
    return dict(sha256=pin, passed=sum(r['ok'] for r in rows.values()),
                good_orders=sum(r['ok'] and r['terminal']=='buy' for r in rows.values()),
                lost=[k for k,r in rows.items() if not r['ok'] and base[k]['ok']],
                gained=[k for k,r in rows.items() if r['ok'] and not base[k]['ok']],
                missed=[k for k,r in rows.items() if not r['ok']],
                total_models=sum(r['models'] for r in rows.values()),total_store=sum(r['store'] for r in rows.values()),
                more_models_without_gain=[k for k,r in rows.items() if r['models']>base[k]['models'] and r['ok']==base[k]['ok']],
                more_store_without_gain=[k for k,r in rows.items() if r['store']>base[k]['store'] and r['ok']==base[k]['ok']],
                no_read={k:v for k,v in close.items() if k!='rows'},rows=rows)


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]),sys.argv[2]),indent=2))
