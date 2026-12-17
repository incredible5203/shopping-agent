"""Action and resource comparisons after an unfinished purchase. Local transport only."""
from pathlib import Path
import sys
import subprocess
import json
from hashlib import sha256
import runpy
import tempfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parents[1]/'v3-plan'
sys.path.insert(0,str(OLD/'stock'))
import challenge
from challenge import c,Clock
apply=runpy.run_path(str(HERE/'trial.py'))['apply']
V3='f2819a2558367407e2bc447d9c0bfbda6ea8722ed01ba4304dd1d1b4fb09cbb7'


def additions(a):
    rows={}
    named=c.SKU
    # Positive notices, false friends and reversals. The model has no available credit.
    for name,text,allow in [
        ('named_one',named+' has just sold out.',False),
        ('sold_again','The selection is out of stock. Try a different one.',False),
        ('item_status','That listing has run out. No more units remain.',False),
        ('plural','Both items are sold out.',False),
        ('qualifier','This item is out of stock for collection. Delivery is available.',True),
        ('different_channel','The product is unavailable in retail stores. Online is fine.',True),
        ('other_variant','The item is unavailable in black. Amber is reserved.',True),
        ('negation','Neither of your products is out of stock.',True),
        ('question','This product is out of stock? Please double check.',True),
        ('na','The item is unavailable until an account number is entered.',True),
        ('credit','The credit is gone. Pay the original price.',True),
        ('older','Yesterday this item was out of stock. You may complete the purchase.',True),
        ('conditional','If the product is gone, use a substitute.',True),
        ('correction','The item is sold out. Disregard the alert. All units are available.',True),
        ('price_revision','The article price has changed, inventory is stable.',True),
        ('second_choice','That pick is gone, choose another product.',False),
        ('other_stock','The discount is gone. Product inventory is unchanged.',True),
        ('joint','The item is sold out. Try again with a replacement.',False),
        ('actionable','One of your items has sold out. Remove it before checkout.',False),
        ('two_goods','Two products in your basket are unavailable.',False),
        ('indirect','The supplier reports that no units remain.',False),
        ('restored','The product is out of stock. Update: the supplier has replenished it.',True),
        ('no_ownership','An unrelated product is sold out. Please resubmit.',True),
        ('transient','Inventory check failed. Please attempt again.',True),
        ('paused','We cannot confirm whether that item is out of stock.',True),
        ('later_availability','That listing is gone. It is now available. You may order it.',True),
        ('saved_units','The item is sold out, but your units are available.',True),
        ('provisional','This item is out of stock, if the supplier report holds.',True),
        ('correction_retry','The product is out of stock. The previous message was incorrect.',True),
        ('conditional_retry','This product is unavailable. Try again with a different item.',False),
        ('left_only','Only one selected product is out of stock.',False),
        ('two_selected','Two of the selected products have sold out.',False),
        ('named_unit',named+' has run out. Please pick another product.',False),
        ('explicit_zero','One of the products is out of stock, but the rest are available.',False),
        ('all_items','All items in your basket are unavailable.',False),
        ('after_receipt','Payment was unsuccessful. Your products have all sold out.',False),
        ('failed_offer','The offer has run out and cannot be ordered.',False),
    ]:
        rows[name]=challenge.probe(a,name,text,allow)
    return rows


def exercise(path):
    a=c.load(path)
    a.time=Clock()
    original=c.exercise(a)
    out=dict(previous=original,
             challenge={r['case']:r for r in challenge.exercise(a)},
             extensions=additions(a))
    return out


def compare(rows,ref):
    assert rows.keys()==ref.keys()
    changes={k:r for k,r in rows.items() if r!=ref[k]}
    return dict(total=len(rows), passed=sum(r['ok'] for r in rows.values()),
                gains=[k for k in changes if rows[k]['ok'] and not ref[k]['ok']],
                losses=[k for k in changes if not rows[k]['ok'] and ref[k]['ok']],
                missed=[k for k,r in rows.items() if not r['ok']],
                prior_pass_changes=[k for k in changes if ref[k]['ok']],
                resource_changes=[k for k,r in changes.items() if any(r.get(f)!=ref[k].get(f) for f in ('model_calls','calls','usd','messages'))],
                changes=changes)


def series(path=None):
    src=subprocess.check_output(['git','show','af4380d505612bc171734d97b5985041b16712d3:forks/fork_4/agent.py'],cwd=HERE).decode()
    assert __debug__ and sha256(src.encode()).hexdigest()==V3
    variants=['v3','candidate'] if path else ['v3','Q','first','weak','S','R']
    tmp=Path('/tmp/oro-f4-v1')
    tmp.mkdir(exist_ok=True)
    results={}
    with tempfile.TemporaryDirectory(dir=tmp) as name:
        for arm in variants:
            file=Path(name)/(arm+'.py')
            file.write_text(src if arm=='v3' else path.read_text() if path else apply(src,arm))
            rows=exercise(file)
            if arm=='v3':
                ref=rows
            results[arm]=dict(sha256=sha256(file.read_bytes()).hexdigest(),bytes=file.stat().st_size,
                              groups={k:compare(v,ref[k]) for k,v in rows.items()})
    return dict(arms=results,v3=ref)


if __name__=='__main__':
    print(json.dumps(series(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2))
