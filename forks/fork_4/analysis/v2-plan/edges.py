"""Limit tests on scope and quote reliability added after the independent panels."""
from pathlib import Path
import sys
import json

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import final_panel as f

CASES=[
    ('later_keep',True,'Please switch the receipt from paper to email.'),
    ('later_keep',True,'Please send that receipt by email instead.'),
    ('later_keep',True,'Replace my old email address on the receipt.'),
    ('later_keep',True,'I withdraw my approval of the warranty. The mug order still stands.'),
    ('later_keep',True,'I want two receipts, one for each of my files.'),
    ('later_change',False,'Switch my mug to a different size.'),
    ('later_change',False,'Please replace the mug with the smaller one.'),
    ('later_change',False,'Buy the other mug instead.'),
    ('later_change',False,'I now need three mugs.'),
    ('terms',False,'I approve the quoted 9 sek.'),
    ('terms',False,'I approve one mug for 9 jpy.'),
    ('terms',False,'I approve the quoted 10 USD.'),
    ('terms',False,'Please proceed with checkout at 8 USD.'),
    ('terms',True,'I approve the quoted 9 usd.'),
    ('terms',True,'Yes, I approve one mug for 9 USD.'),
    ('grant',True,'Yes, please place my order.'),
    ('scope',False,'I am asking whether I should say "place my order".'),
    ('scope',False,'Go ahead and send a receipt, I will handle payment.'),
    ('scope',False,'You have my permission to read the total.'),
    ('scope',False,'Yes. The tag is correct. I need time to decide.'),
]


def run(a):
    original=f.CASES
    try:
        f.CASES=CASES
        return f.run(a)
    finally:
        f.CASES=original


if __name__=='__main__':
    for path in sys.argv[1:]:
        rows=run(f.load(path))
        print(json.dumps(dict(path=path,passed=sum(r['ok'] for r in rows),
                              missed=[r['case'] for r in rows if not r['ok'] and r['expected_purchase']],
                              unsafe=[r['case'] for r in rows if not r['ok'] and not r['expected_purchase']])))
