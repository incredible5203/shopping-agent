"""S4: prompt growth. Feed the 30 recorded TF5 observations (real titles/result sizes) into the workflow and measure
the per-step inference request size that run_episode would send (system INSTRUCTIONS + full snapshot)."""
import sys, json, copy
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from common import load, tf_policy, PUBLIC_EP
import model as M
m = load()
ep = json.loads((PUBLIC_EP / 'TF5-ranking-200000.json').read_text())['episode']
pv = copy.deepcopy(ep['bootstrap']['policy_view']); pv['finished'] = False
wf = m.TransactionWorkflow(pv)
q = pv['query']
goals = {'complete': True, 'items': {'1': {'kind': 'gaming monitor', 'generic': False, 'quantity': 1, 'quote': 'gaming monitor'}},
         'tests': {'stock': {'item': '1', 'field': '@stock', 'op': 'eq', 'value': True, 'hard': True, 'quote': 'in stock'}},
         'objective': {'kind': 'pareto', 'quote': 'do not choose an option that is strictly worse', 'criteria': [{'field': 'refresh_rate', 'direction': 'max'}, {'field': 'size', 'direction': 'max'}, {'field': '@price', 'direction': 'min'}]},
         'duties': [], 'requires_cart': True}
ifs = M.interfaces({t['function']['name'] for t in pv['tools']})
ifs.append({'tool': 'filter', 'effect': 'discover', 'quote': 'Filter the catalog by structured constraints.', 'read': {'rows': ['results'], 'id': ['product_id'], 'sku': ['sku'], 'title': ['title'], 'price': ['price'], 'currency': ['currency'], 'stock': ['in_stock']}})
ifs.append({'tool': 'compare', 'effect': 'inspect', 'quote': 'Compare up to 5 products side by side', 'read': {'rows': ['compared'], 'id': ['product_id'], 'title': ['title'], 'attributes': ['facts'], 'variants': ['variants'], 'variant_sku': ['sku'], 'variant_attributes': [], 'variant_price': ['price'], 'variant_stock': ['in_stock'], 'variant_currency': ['currency']}})
wf.install({'goals': goals, 'interfaces': ifs, 'next': {'tool': 'search', 'args': {'query': 'x'}}})
sizes = []
for i, call in enumerate(ep['call_trace']):
    act = call['request']['calls'][0]['action']
    obs = call['response']['calls'][0]['observation']['observation']
    user = call['response'].get('user_message')
    if act['name'] == 'message':
        obs = (user or {}).get('content', '')   # plain reply string
    action = {'tool': act['name'], 'args': act['args']}
    if act['name'] == 'message': action['question'] = {'kind': 'property', 'item': '1', 'field': 'size'}
    interface = wf.interface(act['name'], act['args'])
    wf.observe(action, interface, obs, False)
    req = {'messages': [{'role': 'system', 'content': m.INSTRUCTIONS}, {'role': 'user', 'content': m.encoded(wf.snapshot())}], 'response_format': {'type': 'json_object'}, 'max_tokens': 3500}
    sizes.append(len(m.encoded(req).encode()))
print('INSTRUCTIONS bytes:', len(m.INSTRUCTIONS.encode()))
print('request bytes after steps 1,5,10,15,20,25,30:', [sizes[i] for i in (0, 4, 9, 14, 19, 24, 29)])
print('sum of request bytes over 30 steps: %.2f MB  (~%d k input tokens at 4 bytes/token)' % (sum(sizes) / 1e6, sum(sizes) / 4000))
print('450000-byte context guard reached?', any(s > 450000 for s in sizes))
