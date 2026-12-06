"""Recorded-like TF6 catalogue: the 10 recorded search rows (ids, skus, prices, titles), 6 BL22B single-variant products
(colours red/beige/pink/kuromi/hangyodon as recorded; '-1' colour not in the record -> 'purple' here), recorded view shape
{brand,facts:{condition,model},product_id,title,variants}. Search returns {action,results} only."""
import json, copy
REC = json.load(open('/work/_tensor/oro/public/oro/trajectory-viewer/tests/fixtures/oro-episodes/TF6-recovery-200000.json'))['episode']
ROWS = REC['ledger'][1]['payload']['results']
COL = {'4547174329-4': 'red', '4547174329-3': 'beige', '4547174329-6': 'pink', '4547174329-5': 'kuromi', '4547174329-2': 'hangyodon', '4547174329-1': 'purple'}
OTHER = {'106744103-6': 'f15', '1912750701-2': 'k2pro', '4723114666-1': 'porta', '4786498866-2': 'tws3e'}
def products():
    out = []
    for r in ROWS:
        bl = r['sku'] in COL
        out.append({'product_id': r['product_id'], 'title': r['title'], 'brand': r['brand'],
                    'facts': {'condition': 'new', 'model': 'bl22b' if bl else OTHER[r['sku']]},
                    'variants': [{'sku': r['sku'], 'price': r['price'], 'currency': 'PHP', 'in_stock': True, 'options': COL.get(r['sku'], 'black')}]})
    return out
RED = ('6654650946622172303', '4547174329-4')
GOLD = {'4547174329-6', '4547174329-1'}
