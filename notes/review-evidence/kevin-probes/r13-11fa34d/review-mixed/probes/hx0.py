"""X0 TF6 runner (adapted from r12 x0probes/exp_tf6.py) with switchable rules/fallback/trigger and forced selection."""
import sys, json, copy, os, importlib.util
from types import SimpleNamespace
sys.dont_write_bytecode = True
X0P = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r12-4ff492d/review-mixed/x0probes'
sys.path.insert(0, X0P)
import common
from r3_tf6_world import RecordedTF6World
SCR = '/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-mixed/'
VERSIONS = {'new': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py', 'old': SCR + 'old/x0_v15.py'}
QUOTE = 'If that exact color/model disappears'
_n = [0]
def load(v='new'):
    _n[0] += 1
    common.AGENT = VERSIONS[v]
    return common.load('x0_r13_%d' % _n[0])

def default_rules(model_field='model'):
    mt = {'id': 'model', 'item': '1', 'field': 'model', 'op': 'eq', 'value': 'BL22B', 'hard': False, 'source_id': 'query', 'quote': 'BL22B'} if model_field == 'model' else \
         {'id': 'model', 'item': '1', 'field': '@title', 'op': 'contains', 'value': 'BL22B', 'hard': False, 'source_id': 'query', 'quote': 'BL22B'}
    return [mt, {'id': 'red', 'item': '1', 'field': 'options', 'op': 'eq', 'value': 'red', 'hard': False, 'source_id': 'query', 'quote': 'red'}]

def run(world, version='new', trigger=True, quote=QUOTE, to_tier=1, model_field='model', coverage_claim=True, real_search=True, sent_only=False,
        select=None, ask_all=True, inspect_before_add=False, patch_hook=None, verbose=True, label='', view_filter=None, pre_action=None):
    agent = load(version)
    base_handle = world.handle
    def handle(name, args):
        out = base_handle(name, args)
        if real_search and name in {'search', 'filter'}:
            out = {'action': name, 'results': out['results']}
        if sent_only and name == 'message':
            out = {'sent': True}
        return out
    world.handle = handle
    seen = {}; asked = set(); inspected = set()
    def record_steps():
        seen.clear(); asked.clear(); inspected.clear()
        for step, call in enumerate(world.calls, 1):
            if call['name'] == 'view': seen[call['args']['product_id']] = step
            if call['name'] == 'inspect_stock': inspected.add((call['args']['sku'], len([c for c in world.calls[:step] if c['name'] in ('add_to_cart','remove_from_cart')])))
            if call['name'] == 'message':
                for product in world.products:
                    if '(' + product['product_id'] + ',' in call['args']['content'] or product['product_id'] + ', SKU' in call['args']['content'] or product['product_id'] in call['args']['content'].split(): asked.add(product['product_id'])
                    elif product['product_id'] in call['args']['content']: asked.add(product['product_id'])
    def tier(p, v):
        return 0 if p['facts']['model'] == 'BL22B' and v['options'] == 'red' else 1 if p['facts']['model'] == 'BL22B' else 2
    def selected():
        if select: 
            r = select(world)
            if r: return r
        eligible = [(p, v) for p in world.products for v in p['variants'] if v['in_stock'] and v['price'] <= 459]
        return min(eligible, key=lambda pair: (tier(*pair), pair[0]['product_id']))
    def next_action():
        record_steps()
        if not world.calls: return 'search', {'query': 'BL22B headphones'}, 'act'
        if pre_action:
            pa = pre_action(world)
            if pa: return pa[0], pa[1], 'act'
        for line in world.cart:
            _, variant = world.variant(line['product_id'], line['sku'])
            if not variant['in_stock']: return 'remove_from_cart', {'product_id': line['product_id'], 'sku': line['sku']}, 'act'
        for product in world.products:
            if view_filter and not view_filter(product): continue
            if product['product_id'] not in seen: return 'view', {'product_id': product['product_id']}, 'act'
        product, variant = selected(); identifier = product['product_id']; sku = variant['sku']
        targets = world.products if ask_all else [product]
        for p in targets:
            if p['product_id'] not in asked: return 'message', {'content': ''}, p['product_id']
        mutations = len([c for c in world.calls if c['name'] in ('add_to_cart','remove_from_cart')])
        if inspect_before_add and not any(line['sku'] == sku for line in world.cart) and (sku, mutations) not in inspected:
            return 'inspect_stock', {'product_id': identifier, 'sku': sku}, 'act'
        if not any(line['sku'] == sku for line in world.cart): return 'add_to_cart', {'product_id': identifier, 'sku': sku}, 'act'
        return 'place_test_order', {'product_id': identifier, 'sku': sku}, 'act'
    tiers = [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]
    def compile_patch(snapshot):
        name, args, kind = next_action()
        fb = {'item': '1', 'source_id': 'query', 'quote': world.query, 'tiers': copy.deepcopy(tiers)}
        if trigger: fb['trigger'] = {'kind': 'selected_offer_loss', 'source_id': 'query', 'quote': quote, 'from_tier': 0, 'to_tier': to_tier}
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': 459, 'money_unit': 'PHP', 'same_seller': False, 'criteria': [], 'pareto': False, 'questions_limit': None,
                 'item_intents': [{'item': '1', 'kind': 'headphones', 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': 'I need headphones'}],
                 'requirements': default_rules(model_field), 'fallbacks': [fb],
                 'procedures': [], 'candidate_items': {p: '1' for p in seen},
                 'roles': [{'tool': 'search', 'role': 'search', 'item': '1', 'rows_path': ['results']}, {'tool': 'filter', 'role': 'search', 'item': '1'}, {'tool': 'view', 'role': 'detail', 'id_path': ['product_id']}, {'tool': 'compare', 'role': 'compare'},
                           {'tool': 'inspect_stock', 'role': 'offer', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'inspect_cart', 'role': 'cart_view'},
                           {'tool': 'add_to_cart', 'role': 'cart_add', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'remove_from_cart', 'role': 'cart_remove', 'id_path': ['product_id'], 'sku_path': ['sku']},
                           {'tool': 'message', 'role': 'message'}, {'tool': 'place_test_order', 'role': 'buy', 'id_path': ['product_id'], 'sku_path': ['sku']}],
                 'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']},
                 'variant_bindings': {'path': ['variants'], 'sku_path': ['sku'], 'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'attributes_path': None}, 'labels': [], 'work': []}
        if world.calls and coverage_claim:
            proof = {'source_id': '1', 'quote': 'search', 'item': '1', 'seen_ids': [p['product_id'] for p in world.products]}
            patch.update(coverage_complete=True, coverage_evidence=proof)
        cart_sources = [step for step, call in enumerate(world.calls, 1) if call['name'] in {'add_to_cart', 'remove_from_cart', 'inspect_cart'}]
        if cart_sources: patch['cart_projection'] = {'source_id': str(cart_sources[-1]), 'path': ['cart'], 'id_path': ['product_id'], 'sku_path': ['sku'], 'item_by_id': {p['product_id']: '1' for p in world.products}}
        if kind != 'act':
            product = next(p for p in world.products if p['product_id'] == kind)
            patch['evidence_questions'] = [{'kind': 'membership', 'id': kind, 'sku': product['variants'][0]['sku'], 'item': '1', 'tool_name': 'message', 'args': {'content': ''}, 'message_path': ['content']}]
        else:
            patch['work'] = [{'tool_name': name, 'args': args, 'required': True, 'benefit': 10}]
        if patch_hook: patch_hook(patch, world)
        return patch
    stats = {'planner': 0, 'actor': 0}
    feedback = []
    class Proxy:
        def __init__(self): self.timeout = 40
        def post_verbose(self, path, json_data=None):
            if path == '/environment/call':
                return SimpleNamespace(data=world.respond(json_data), error=None)
            if json_data.get('tools'):
                stats['actor'] += 1
                name, args, kind = next_action()
                if kind != 'act': name, args = 'search', {'query': ''}
                snap = json.loads(json_data['messages'][-1]['content'])
                feedback.append(snap.get('guard_feedback', [])[-3:])
                return SimpleNamespace(data=common.chat(None, [{'id': 'n', 'type': 'function', 'function': {'name': name, 'arguments': json.dumps(args)}}], model=json_data['model']), error=None)
            stats['planner'] += 1
            snapshot = json.loads(json_data['messages'][-1]['content'])
            return SimpleNamespace(data=common.chat(json.dumps(compile_patch(snapshot)), model=json_data['model']), error=None)
    agent.ProxyClient = lambda **kw: Proxy()
    tele = []
    agent.run_episode(world.episode(), telemetry=tele)
    calls = [(c['name'] + '(' + (c['args'].get('sku') or c['args'].get('product_id') or c['args'].get('content', '')[:28] or c['args'].get('query', '')) + ')') for c in world.calls]
    outcome = [(r.get('outcome'), r.get('step')) for r in tele if r['event'] == 'episode']
    print('%-60s %-3s -> %s steps=%d planner=%d episode=%s' % (label, version, world.outcome, len(world.calls), stats['planner'], outcome))
    if verbose:
        print('      calls:', calls)
        fb = [f for f in feedback if f]
        if fb: print('      last guard:', [x[:160] for x in fb[-1]])
        for m in world.messages[-3:]: print('      msg>', m[:170].replace('\n', ' '))
    return world, tele
