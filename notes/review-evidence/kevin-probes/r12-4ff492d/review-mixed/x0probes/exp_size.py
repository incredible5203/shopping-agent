"""Payload size/latency budget estimate: TF6 harness (complete-flag world so the run is live)
with 8 products carrying the REAL recorded TF6 title length; reports per-call planner bytes."""
import json, copy
import common, exp_tf6
from r3_tf6_world import RecordedTF6World
TITLE = 'Disney BL22B Bluetooth headset for girls with long battery life call noise reduction audio and video synchronization low latency digital display suitable for ios Huawei'
orig = RecordedTF6World.__init__
def init(self, mode='normal'):
    orig(self, mode)
    base = self.products
    extra = []
    for i, colour in enumerate(['pink', 'kuromi', 'hangyodon', 'blue', 'green']):
        extra.append({'product_id': 'x%d' % i, 'title': TITLE + ' ' + colour, 'brand': 'Disney', 'facts': {'model': 'BL22B', 'condition': 'new'},
                      'variants': [{'sku': 'x%d-v' % i, 'price': 459, 'currency': 'PHP', 'in_stock': True, 'options': colour}]})
    for p in base: p['title'] = TITLE + ' ' + p['title']
    self.products = base + extra
RecordedTF6World.__init__ = init
sizes = []
import common as c
orig_chat = c.chat
w = exp_tf6.run('stockout', verbose=False)
