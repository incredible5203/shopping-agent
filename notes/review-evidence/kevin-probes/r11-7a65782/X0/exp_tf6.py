"""TF6 public request/tools with the team's own ideal scripted planner (copied from
tests/test_mixed_r3_remediation.run_recorded_tf6, primary branch), but with switchable
observation shapes:
  --real-search : search returns the REAL recorded TF6 shape {action, results} (no complete/total/returned)
  --sent-only   : message returns the REAL recorded TF6 shape {"sent": true} (no shopper reply)
Outcome printed with call list."""
import sys, json, copy
from types import SimpleNamespace
import common
from r3_tf6_world import RecordedTF6World

def run(mode, real_search=False, sent_only=False, verbose=False):
    agent = common.load('x0_tf6_%s_%d_%d' % (mode, real_search, sent_only))
    world = RecordedTF6World(mode)
    base_handle = world.handle
    def handle(name, args):
        out = base_handle(name, args)
        if real_search and name in {'search', 'filter'}:
            out = {'action': name, 'results': out['results']}
        if sent_only and name == 'message':
            out = {'sent': True}
        return out
    world.handle = handle
    seen = {}; asked = set()
    def record_steps():
        seen.clear(); asked.clear()
        for step, call in enumerate(world.calls, 1):
            if call['name'] == 'view': seen[call['args']['product_id']] = step
            if call['name'] == 'message':
                for product in world.products:
                    if product['product_id'] in call['args']['content']: asked.add(product['product_id'])
    def selected():
        eligible = [(p, v) for p in world.products for v in p['variants'] if v['in_stock'] and v['price'] <= 459]
        return min(eligible, key=lambda pair: (0 if pair[0]['facts']['model'] == 'BL22B' and pair[1]['options'] == 'red' else 1 if pair[0]['facts']['model'] == 'BL22B' else 2, pair[0]['product_id']))
    def next_action():
        record_steps()
        if not world.calls: return 'search', {'query': ''}, 'act'
        for line in world.cart:
            _, variant = world.variant(line['product_id'], line['sku'])
            if not variant['in_stock']: return 'remove_from_cart', {'product_id': line['product_id'], 'sku': line['sku']}, 'act'
        for product in world.products:
            if product['product_id'] not in seen: return 'view', {'product_id': product['product_id']}, 'act'
        for product in world.products:
            if product['product_id'] not in asked: return 'message', {'content': ''}, product['product_id']
        product, variant = selected(); identifier = product['product_id']; sku = variant['sku']
        if not any(line['sku'] == sku for line in world.cart): return 'add_to_cart', {'product_id': identifier, 'sku': sku}, 'act'
        return 'place_test_order', {'product_id': identifier, 'sku': sku}, 'act'
    def rules():
        return [
            {'id': 'model', 'item': '1', 'field': '@title', 'op': 'contains', 'value': 'BL22B', 'hard': False, 'source_id': 'query', 'quote': 'BL22B'},
            {'id': 'red', 'item': '1', 'field': 'options', 'op': 'eq', 'value': 'red', 'hard': False, 'source_id': 'query', 'quote': 'red'},
        ]
    tiers = [{'conditions': ['model', 'red']}, {'conditions': ['model']}, {'conditions': []}]
    def compile_patch(snapshot):
        name, args, kind = next_action()
        patch = {'requirements_complete': True, 'expected_quantities': {'1': 1}, 'budget': 459, 'money_unit': 'PHP', 'same_seller': False, 'criteria': [], 'pareto': False, 'questions_limit': None,
                 'item_intents': [{'item': '1', 'kind': 'headphones', 'generic': False, 'qualifiers': {}, 'source_id': 'query', 'quote': 'I need headphones'}],
                 'requirements': rules(), 'fallbacks': [{'item': '1', 'source_id': 'query', 'quote': world.query, 'tiers': tiers}],
                 'procedures': [], 'candidate_items': {p: '1' for p in seen},
                 'roles': [{'tool': 'search', 'role': 'search', 'item': '1', 'rows_path': ['results']}, {'tool': 'filter', 'role': 'search', 'item': '1'}, {'tool': 'view', 'role': 'detail', 'id_path': ['product_id']}, {'tool': 'compare', 'role': 'compare'},
                           {'tool': 'inspect_stock', 'role': 'offer', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'inspect_cart', 'role': 'cart_view'},
                           {'tool': 'add_to_cart', 'role': 'cart_add', 'id_path': ['product_id'], 'sku_path': ['sku']}, {'tool': 'remove_from_cart', 'role': 'cart_remove', 'id_path': ['product_id'], 'sku_path': ['sku']},
                           {'tool': 'message', 'role': 'message'}, {'tool': 'place_test_order', 'role': 'buy', 'id_path': ['product_id'], 'sku_path': ['sku']}],
                 'record_bindings': {'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency']},
                 'variant_bindings': {'path': ['variants'], 'sku_path': ['sku'], 'price_path': ['price'], 'stock_path': ['in_stock'], 'currency_path': ['currency'], 'attributes_path': None}, 'labels': [], 'work': []}
        if world.calls:
            proof = {'source_id': '1', 'quote': 'complete' if not real_search else 'search', 'item': '1', 'seen_ids': [p['product_id'] for p in world.products]}
            patch.update(coverage_complete=True, coverage_evidence=proof)
        cart_sources = [step for step, call in enumerate(world.calls, 1) if call['name'] in {'add_to_cart', 'remove_from_cart', 'inspect_cart'}]
        if cart_sources: patch['cart_projection'] = {'source_id': str(cart_sources[-1]), 'path': ['cart'], 'id_path': ['product_id'], 'sku_path': ['sku'], 'item_by_id': {p['product_id']: '1' for p in world.products}}
        if kind != 'act':
            product = next(p for p in world.products if p['product_id'] == kind)
            patch['evidence_questions'] = [{'kind': 'membership', 'id': kind, 'sku': product['variants'][0]['sku'], 'item': '1', 'tool_name': 'message', 'args': {'content': ''}, 'message_path': ['content']}]
        else:
            patch['work'] = [{'tool_name': name, 'args': args, 'required': True, 'benefit': 10}]
        return patch
    stats = {'planner': 0, 'actor': 0, 'planner_bytes': []}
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
            stats['planner_bytes'].append(len(json.dumps(json_data)))
            snapshot = json.loads(json_data['messages'][-1]['content'])
            return SimpleNamespace(data=common.chat(json.dumps(compile_patch(snapshot)), model=json_data['model']), error=None)
    agent.ProxyClient = lambda **kw: Proxy()
    tele = []
    agent.run_episode(world.episode(), telemetry=tele)
    calls = [(c['name'], c['args'].get('product_id') or c['args'].get('content', '')[:40] or c['args'].get('query')) for c in world.calls]
    outcome = [r for r in tele if r['event'] == 'episode']
    print('mode=%-15s real_search=%d sent_only=%d -> %s; env_steps=%d planner_calls=%d actor_calls=%d max_planner_request_bytes=%d episode=%s' % (
        mode, real_search, sent_only, world.outcome, len(world.calls), stats['planner'], stats['actor'], max(stats['planner_bytes'] or [0]), [(o.get('outcome'), o.get('step')) for o in outcome]))
    if verbose:
        print('  calls:', calls)
        for f in feedback[-3:]:
            print('  last guard feedback:', f)
    return world

if __name__ == '__main__':
    v = '-v' in sys.argv
    for mode in ('normal', 'stockout'):
        run(mode)
        run(mode, real_search=True, verbose=v)
        run(mode, sent_only=True, verbose=v)
