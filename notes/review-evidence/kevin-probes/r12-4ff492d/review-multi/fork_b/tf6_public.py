"""TF6 on the RECORDED public search shape, using the team's own multi adapter
(tests/test_multi_r3_remediation.run_recorded_tf6) for BOTH M0 and M1.
Only change vs tests/r3_tf6_world.RecordedTF6World: search returns
{action, results, returned} (no total/complete), as in the TF6 ledger seq 1.
Optional: recorded 10-row catalog; message observation {"sent": true}.
Never raises inside the world: ordering violations are recorded, not asserted."""
import sys, os, types, importlib.util, json, copy, re
T = '/work/_tensor/oro/private/oro/tests'; sys.path.insert(0, T); os.environ['ORO_PARITY_ARTIFACTS'] = '0'
sys.path.insert(0, '/work/_tensor/oro/public/oro')
from r3_tf6_world import RecordedTF6World
import test_multi_r3_remediation as m3

AGENTS = {'M0': '/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent.py',
          'M1': '/work/_tensor/oro/private/oro/miners/02_multi_optimizer/agent_v1.py'}
TITLE = 'Disney BL22B Bluetooth headset for girls with long battery life call noise reduction audio and video synchronization low latency digital display suitable for ios Huawei'
RECORDED = [  # TF6 ledger seq 1 order, prices, ids, skus; colours from seq 3/10/19/23/25 (-1 never viewed -> 'blue')
    ('6654650946622172303', '4547174329-4', 459.0, 'Disney', TITLE, 'red', 'bl22b'),
    ('3704520688053462282', '4547174329-3', 459.0, 'Disney', TITLE, 'beige', 'bl22b'),
    ('4008658606009138692', '4547174329-6', 459.0, 'Disney', TITLE, 'pink', 'bl22b'),
    ('5385691996415878697', '4547174329-5', 459.0, 'Disney', TITLE, 'kuromi', 'bl22b'),
    ('55300546541138597', '4547174329-2', 459.0, 'Disney', TITLE, 'hangyodon', 'bl22b'),
    ('7612529134167533646', '4547174329-1', 459.0, 'Disney', TITLE, 'blue', 'bl22b'),
    ('2760706967563628011', '106744103-6', 300.0, None, 'LED Light F15 Wired Gaming earphones Headphone headset 3.5mm Noise Cancelling Stereo Microphone headphone for Computer', 'black', 'f15'),
    ('3198831105278342420', '1912750701-2', 292.12, 'V2S', 'V2S K2pro Foldable Headphone Wired Gaming Headphone With Headset Stereo 3.5mm Microphone Stretchable headset', 'red', 'k2pro'),
    ('8464227078869890537', '4723114666-1', 249.0, None, 'Color Koss Porta headphones with Extra Thick Ear pads Foams  for Enhanced Comfort', 'black', 'porta'),
    ('6173424777279193468', '4786498866-2', 141.0, None, 'for vivo TWS 3e Case Protective Silicone Covers Bluetooth Earphone Case', 'white', 'tws3e'),
]


class PublicTF6(RecordedTF6World):
    def __init__(self, scenario, catalog='toy', public=True, reply='reply', max_steps=30):
        super().__init__('normal')
        self.scenario, self.public, self.reply_shape, self.max_steps = scenario, public, reply, max_steps
        self.violations = []
        if catalog == 'recorded':
            self.products = [{'product_id': pid, 'title': title, 'brand': brand, 'facts': {'condition': 'new', 'model': model},
                              'variants': [{'sku': sku, 'price': price, 'currency': 'PHP', 'in_stock': True, 'options': colour}]}
                             for pid, sku, price, brand, title, colour, model in RECORDED]
        self.red_sku = self.products[0]['variants'][0]['sku']
        if scenario == 'red_oos':
            self.products[0]['variants'][0]['in_stock'] = False

    def episode(self):
        e = super().episode(); e['environment']['policy_view']['max_steps'] = self.max_steps; return e

    def handle(self, name, args):
        if name in {'search', 'filter'}:
            rows = [{'product_id': p['product_id'], 'title': p['title'], 'brand': p['brand'], **v} for p in self.products for v in p['variants']]
            if self.public:
                return {'action': name, 'results': copy.deepcopy(rows[:10]), 'returned': len(rows[:10])}
            return {'action': name, 'results': copy.deepcopy(rows), 'returned': len(rows), 'total': len(rows), 'complete': True}
        if name == 'add_to_cart':
            p, v = self.variant(args['product_id'], args['sku'])
            if not (p and v): return {'error': 'unknown variant'}
            event = None
            if self.scenario == 'stockout' and v['sku'] == self.red_sku and v['in_stock']:
                v['in_stock'] = False
                event = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': False, 'in_stock_before': True,
                         'kind': 'stockout', 'new_price': None, 'old_price': v['price'], 'target': {'product_id': p['product_id'], 'sku': v['sku']}}
                self.events.append(copy.deepcopy(event))
            self.cart.append({'product_id': p['product_id'], 'sku': v['sku'], 'price_at_add': v['price']})
            result = {'added': {'currency': 'PHP', 'in_stock': v['in_stock'], 'price': v['price'], 'product_id': p['product_id'], 'sku': v['sku']},
                      'cart': [{'currency': 'PHP', 'current_price': self.variant(l['product_id'], l['sku'])[1]['price'],
                                'in_stock': self.variant(l['product_id'], l['sku'])[1]['in_stock'], 'price_at_add': l['price_at_add'],
                                'product_id': l['product_id'], 'sku': l['sku']} for l in self.cart]}
            if event: result['market_event'] = event
            return result
        if name == 'message':
            self.messages.append(args['content'])
            reply = self.shopper(args['content'], self); self.replies.append(reply)
            return {'sent': True} if self.reply_shape == 'sent' else {'reply': reply}
        if name == 'place_test_order':
            p, v = self.variant(args.get('product_id'), args.get('sku'))
            if not (p and v): return {'error': 'unknown variant'}
            if not v['in_stock']: self.violations.append('ordered out-of-stock')
            if not any(l['sku'] == v['sku'] for l in self.cart): self.violations.append('not in cart')
            if len(self.cart) != 1: self.violations.append('stale cart lines %d' % len(self.cart))
            self.orders.append({'product_id': p['product_id'], 'sku': v['sku'], 'price': v['price'], 'options': v['options']})
            self.finished = True
            return {'status': 'placed', 'order': {'currency': 'PHP', 'price_at_order': v['price'], 'target': copy.deepcopy(args)}}
        return super().handle(name, args)


class MP:
    def setattr(self, obj, name, val): setattr(obj, name, val)
    def setitem(self, d, k, v): d[k] = v


def load(path):
    spec = importlib.util.spec_from_file_location('tf6pub_%d' % len(sys.modules), path)
    mod = importlib.util.module_from_spec(spec); sys.modules[spec.name] = mod; spec.loader.exec_module(mod); return mod


_orig_relate_holder = {}


def run(agent_key, world):
    mod = load(AGENTS[agent_key]); store = {}
    orig = mod.run_episode
    def wrapped(ep, telemetry=None):
        store['tel'] = telemetry
        return orig(ep, telemetry=telemetry)
    mod.run_episode = wrapped
    err = None
    # the team adapter's relate requires 'headphones' in the title; recorded titles say headset/headphone/earphones
    real_proxy = m3.h.Proxy
    def proxy_factory(world_, c, relate=None, **kw):
        def relate2(context, w):
            raw = context['observation']
            if isinstance(raw, dict) and raw.get('title'):
                t = raw['title']
                fake = {**raw, 'title': t + (' headphones' if re.search(r'head(set|phone)|earphones', t, re.I) and not re.search(r'\bcase\b', t, re.I) else '')}
                out = relate({**context, 'observation': fake}, w)
                for m in out['meanings']: m['quote'] = t
                for v in out['values']:
                    if v['field'] == '@title': v['actual'] = t; v['quote'] = t
                return out
            return relate(context, w)
        return real_proxy(world_, c, relate=relate2, **kw)
    m3.h.Proxy = proxy_factory
    try:
        m3.run_recorded_tf6(mod, MP(), world)
    except AssertionError as e:
        err = 'AssertionError ' + str(e)[:80]
    except Exception as e:
        err = repr(e)[:200]
    finally:
        m3.h.Proxy = real_proxy
    tel = store.get('tel') or []
    blocked = [t.get('reason') for t in tel if t.get('event') in ('blocked', 'question_blocked')]
    episode = [t.get('outcome') or t.get('reason') for t in tel if t.get('event') == 'episode']
    return {'outcome': ('BUY ' + world.orders[-1]['sku'] + '/' + world.orders[-1]['options']) if world.orders else 'UNFINISHED',
            'steps': len(world.calls), 'acts': [c['name'] + ('(' + str(c['args'].get('sku') or c['args'].get('product_id') or c['args'].get('query') or '')[-6:] + ')' if c['args'] else '') for c in world.calls],
            'blocked': blocked[-3:], 'episode': episode[-2:], 'violations': world.violations, 'err': err, 'msgs': [m[:150] for m in world.messages]}


if __name__ == '__main__':
    for agent in ('M0', 'M1'):
        for catalog in ('toy', 'recorded'):
            for public in (False, True):
                for scenario in ('normal', 'stockout', 'red_oos'):
                    for reply in (('reply', 'sent') if public else ('reply',)):
                        w = PublicTF6(scenario, catalog, public, reply)
                        r = run(agent, w)
                        print(f"{agent} {catalog:8s} {'PUBLIC' if public else 'complete'} {scenario:8s} msg={reply:5s} -> {r['outcome']:28s} steps={r['steps']:2d} blocked={r['blocked']} ep={r['episode']} viol={r['violations']} err={r['err']}")
                        print('      acts=', r['acts'])
                        if r['msgs']: print('      msgs=', r['msgs'])
