"""Does a depletion and a second instruction refer to the same action and item?"""
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import evaluate as e
sys.path.insert(0,str(e.PREV/'stock'))
import challenge as c

CASES=[
    ('replace','One of the selected products has run out. Pick a replacement.',False),
    ('required','That pick is gone. We need a different listing.',False),
    ('prohibition','The selected item is out of stock. Do not retry.',False),
    ('no_stock','That pick is gone. Choose another one.',False),
    ('denied','That pick is not gone. No need to choose another one.',True),
    ('query','The product is sold out? Do we need a new one?',True),
    ('optional','If the selected item is unavailable, choose another product.',True),
    ('permanent','The selected item is sold out. Your unit is reserved. Choose another payment method.',True),
    ('card','The selected item is sold out, but the last unit is yours. Choose another card for payment.',True),
    ('unrelated','The item is sold out, but your order is guaranteed. Please replace the expired coupon.',True),
    ('mixed','This item is sold out. The last unit is yours. Do not retry your voucher. Pay at checkout.',True),
    ('other','A different item is unavailable. You must replace your payment card.',True),
    ('terms','The selected product is out of stock. Pick another item at the same price.',False),
    ('permission','Your payment method is unavailable. Please choose another one.',True),
]


def run(tmp):
    groups={}
    for name in ('v3','VRA','VTG','WUG','K','WKG','MG'):
        a=c.c.load(e.write(tmp,name))
        a.time=c.Clock()
        rows={k:c.probe(a,k,text,allow) for k,text,allow in CASES}
        if name=='v3':
            ref=rows
        groups[name]=dict(sha256=a.source_digest,passed=sum(v['ok'] for v in rows.values()),
                          gains=[k for k in rows if not ref[k]['ok'] and rows[k]['ok']],
                          losses=[k for k in rows if ref[k]['ok'] and not rows[k]['ok']],
                          digest=e.digest(rows),rows={k:v for k,v in rows.items() if name=='v3' or v!=ref[k]})
    return groups


if __name__=='__main__':
    e.TMP.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=e.TMP) as tmp:
        print(json.dumps(run(tmp),sort_keys=True,indent=2))
