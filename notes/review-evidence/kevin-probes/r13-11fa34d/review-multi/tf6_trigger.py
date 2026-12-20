"""TF6 recorded-shape stockout WITH the new optional fallbacks[i].trigger field.
Reuses fork_b/tf6_public.py (PublicTF6 world: public search shape {action,results,returned})
and the team's run_recorded_tf6 contract, adding trigger={kind:selected_offer_loss,quote,from_tier,to_tier}.
Parts:
 A  real TF6 request text, trigger quote honestly taken from the real request (two spans)
 A2 same, but the scripted compiler drops the trigger on the repair attempt (as a real model would after the error)
 B  request text rewritten to the ONLY phrasing the new validator accepts (synthetic, not the recorded text) + twins
"""
import sys, os, re, copy, types, time, json
from pathlib import Path
sys.dont_write_bytecode = True
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
ROOT = Path(__file__).resolve().parents[5]
FB = ROOT / 'notes/review-evidence/kevin-probes/r12-4ff492d/review-multi/fork_b'
sys.path.insert(0, str(FB))
import tf6_public as tp
import test_multi_r3_remediation as m3
h, end = m3.h, m3.end

REAL_FALLBACK = 'I strongly prefer the red BL22B. If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models'
SYN_SENT = 'If the selected offer becomes unavailable, use the next tier instead.'

def contract(trigger=None, fallback_quote=REAL_FALLBACK):
    c = end.tf6_contract()
    c['budget']['quote'] = 'at or below 459 PHP'
    c['predicates'][0]['field'] = 'options'
    c['predicates'][1]['field'] = '@title'
    fb = {'item': '1', 'quote': fallback_quote, 'tiers': [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]}
    if trigger is not None: fb['trigger'] = trigger
    c['fallbacks'] = [fb]
    detail = next(a for a in c['actions'] if a['role'] == 'detail')
    detail['records'].pop('attributes', None)
    detail['records']['variants']['fields'] = {'options': ['options']}
    return c

def relate_fn(context, observed_world):
    raw = context['observation']; source = str(context['source'])
    if not isinstance(raw, dict) or not raw.get('variants'): return {'meanings': [], 'values': [], 'bindings': []}
    meanings, values = [], []
    for variant in raw['variants']:
        meanings.append({'item': '1', 'id': raw['product_id'], 'sku': variant['sku'], 'member': 'headphones' in raw['title'].casefold(), 'source': source, 'quote': raw['title']})
        for predicate in context['predicates'].values():
            actual = raw['title'] if predicate['field'] == '@title' else variant.get(predicate['field'])
            if not isinstance(actual, str): continue
            expected = str(predicate['value'])
            same = bool(re.search(r'(?<!\w)' + re.escape(expected) + r'(?!\w)', actual, re.I)) if predicate['field'] == '@title' else actual.casefold() == expected.casefold()
            values.append({'item': '1', 'id': raw['product_id'], 'sku': variant['sku'], 'field': predicate['field'], 'actual': actual,
                           'expected': predicate['value'], 'relation': 'equal' if same else 'different', 'source': source, 'quote': actual})
    return {'meanings': meanings, 'values': values, 'bindings': []}

def relate2(context, w):  # same title adaptation as tf6_public.run
    raw = context['observation']
    if isinstance(raw, dict) and raw.get('title'):
        t = raw['title']
        fake = {**raw, 'title': t + (' headphones' if re.search(r'head(set|phone)|earphones', t, re.I) and not re.search(r'\bcase\b', t, re.I) else '')}
        out = relate_fn({**context, 'observation': fake}, w)
        for m in out['meanings']: m['quote'] = t
        for v in out['values']:
            if v['field'] == '@title': v['actual'] = t; v['quote'] = t
        return out
    return relate_fn(context, w)

class SeqProxy(h.Proxy):
    def __init__(self, world, compiled_seq, **kw):
        super().__init__(world, compiled_seq[0], relate=relate2, **kw)
        self.seq = list(compiled_seq); self.compiles = 0
    def model_output(self, payload):
        if self.purpose(payload) == 'compile':
            c = self.seq[min(self.compiles, len(self.seq) - 1)]; self.compiles += 1
            return copy.deepcopy(c)
        return super().model_output(payload)

def run(agent_key, world, compiled_seq):
    mod = tp.load(tp.AGENTS[agent_key]); events = []
    proxy = SeqProxy(world, compiled_seq)
    mod.ProxyClient = lambda **kw: proxy
    clock = [0.0]
    def tick(): clock[0] += .01; return clock[0]
    mod.time = types.SimpleNamespace(monotonic=tick, time=time.time, sleep=lambda s: None)
    err = None
    try: mod.run_episode(world.episode(), telemetry=events)
    except Exception as e: err = repr(e)[:160]
    blocked = [t.get('reason') for t in events if t.get('event') in ('blocked', 'question_blocked')]
    ep = [t.get('outcome') or t.get('reason') for t in events if t.get('event') == 'episode']
    fails = [str(t.get('error') or t.get('failure') or t.get('reason'))[:90] for t in events if t.get('event') == 'inference' and t.get('outcome') not in ('successful',)]
    out = ('BUY ' + world.orders[-1]['sku'] + '/' + world.orders[-1]['options']) if world.orders else 'UNFINISHED'
    acts = [c['name'] + ('(' + str(c['args'].get('sku') or c['args'].get('product_id') or c['args'].get('query') or '')[-6:] + ')' if c['args'] else '') for c in world.calls]
    return out, len(world.calls), blocked[-2:], ep[-1:], fails[-2:], proxy.compiles, world.violations, err, acts

def show(tag, agent, world, seq, acts=False):
    out, steps, blocked, ep, fails, compiles, viol, err, a = run(agent, world, seq)
    print(f'{tag:58s} {agent} -> {out:24s} steps={steps:2d} compiles={compiles} blocked={blocked} ep={ep} inf_fail={fails} viol={viol} err={err}', flush=True)
    if acts: print('      acts=', a)

class World(tp.PublicTF6):
    """scenario extras: 'stockout_other' = stockout event on beige when beige is added (red stays);
    'stockout_all_model' = red stockout at add, and every other BL22B variant already out of stock."""
    def __init__(self, scenario, catalog='recorded', query=None):
        base = scenario if scenario in ('normal', 'stockout', 'red_oos') else 'normal'
        super().__init__(base, catalog, True, 'reply')
        self.extra = scenario
        if query: self.query = query
        if scenario == 'stockout_all_model':
            self.scenario = 'stockout'
            for p in self.products[1:]:
                if 'bl22b' in p['title'].casefold() or 'BL22B' in p['title']:
                    for v in p['variants']: v['in_stock'] = False
        if scenario == 'event_other':
            # unrelated stale event: a stockout notice for a product never selected, delivered with the red add
            self.scenario = 'normal'
    def handle(self, name, args):
        r = super().handle(name, args)
        if self.extra == 'event_other' and name == 'add_to_cart' and isinstance(r, dict) and 'market_event' not in r:
            other = self.products[1]; v = other['variants'][0]
            r['market_event'] = {'contract_version': 'oro_event_v3', 'currency': 'PHP', 'in_stock_after': False, 'in_stock_before': True,
                                 'kind': 'stockout', 'new_price': None, 'old_price': v['price'], 'target': {'product_id': other['product_id'], 'sku': v['sku']}}
        return r

if __name__ == '__main__':
    real_q = tp.PublicTF6('normal').query
    print('REAL QUERY:', real_q)
    T = lambda quote, f=0, t=1: {'kind': 'selected_offer_loss', 'quote': quote, 'from_tier': f, 'to_tier': t}
    honest = {'full': 'If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models',
              'short': 'If that exact color/model disappears'}
    for agent in ('M0', 'M1'):
        print(f'\n===== {agent} PART A: real request text, honest trigger quote =====')
        for hk, hq in honest.items():
            for catalog in ('toy', 'recorded'):
                for sc in ('stockout', 'red_oos', 'normal'):
                    show(f'A {hk:5s} {catalog:8s} {sc}', agent, World(sc, catalog), [contract(T(hq))])
        print(f'\n===== {agent} PART A2: trigger rejected -> repair attempt without trigger =====')
        for catalog in ('toy', 'recorded'):
            for sc in ('stockout', 'normal'):
                show(f'A2 full {catalog:8s} {sc}', agent, World(sc, catalog), [contract(T(honest['full'])), contract(None)])
        print(f'\n===== {agent} PART B: synthetic accepted phrasing (NOT the recorded text) =====')
        syn_q = real_q.replace('If that exact color/model disappears, keep the budget and stock requirement firm; try another color of the same model before changing models.',
                               SYN_SENT + ' Keep the budget and stock requirement firm; try another color of the same model before changing models.')
        assert syn_q != real_q
        fbq = 'I strongly prefer the red BL22B'
        for catalog in ('toy', 'recorded'):
            for sc, trig, label in [('stockout', T(SYN_SENT), 'proper loss'),
                                    ('normal', T(SYN_SENT), 'no loss'),
                                    ('event_other', T(SYN_SENT), 'unrelated event (beige stockout notice)'),
                                    ('red_oos', T(SYN_SENT), 'red OOS before selection (no selected offer)'),
                                    ('stockout_all_model', T(SYN_SENT), 'red lost + all BL22B gone (model jump?)'),
                                    ('stockout', T(SYN_SENT, 0, 2), 'skip a tier 0->2'),
                                    ('stockout', None, 'no trigger control')]:
                show(f'B {catalog:8s} {label}', agent, World(sc, catalog, syn_q), [contract(trig, fbq)], acts=(sc == 'stockout' and trig and trig['to_tier'] == 1))
