"""Direct calls of fork_3 v5's `_shuns_ok` and `Cairn.cart_took` with minimal inputs, independent of the v5 reviews'
scripts. The proxy client is stubbed; no model, no store.

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v6-prep/scripts/direct_calls_v5.py forks/fork_3/agent_v5.py
"""
import sys, types, importlib.util
for n in ['src','src.agent']:
    sys.modules[n]=types.ModuleType(n)
pc=types.ModuleType('src.agent.proxy_client'); pc.ProxyClient=type('P',(),{'__init__':lambda self,*a,**k:None}); sys.modules['src.agent.proxy_client']=pc
spec = importlib.util.spec_from_file_location('a5', sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
S = m._shuns_ok
for blk, need in [({'pack_type': 'multipack'}, 'pack type: excluding multipacks'),
                  ({'pack_type': 'multipack'}, 'pack type: excluding multi-packs'),
                  ({'pack_type': 'multi-pack'}, 'pack type: excluding multipacks'),
                  ({'pack_type': 'single'}, 'pack type: excluding multi-packs'),
                  ({'sleeve': 'short sleeve'}, 'sleeve: not short'),
                  ({'sleeve': 'short sleeve'}, 'sleeve: excluding short sleeved'),
                  ({'sleeve length': 'short'}, 'sleeve length: excluding short sleeved'),
                  ({'bag closure': 'none'}, 'bag closure: not zipper')]:
    print(f'{need!r:45} {blk!r:35} -> {S(blk, need)}')
# V1/V2/V4 directly on cart_took with a minimal object
C = m.Cairn
o = C.__new__(C)
o.schemas = {'set_cart': {'properties': {}}}
o.rows = {'B100': {}, 'C200': {}}
o.roles = {}
o.left = lambda: 0; o.tail = lambda: 0
def took(args, seen): return C.cart_took(o, 'set_cart', args, seen, False)
lines_ok = {'cart': [{'id': 'B100', 'qty': 2}, {'id': 'C200', 'qty': 1}]}
print('V1 2 bowls then 1 cup, exact receipt         ->', took({'items': [{'id': 'B100', 'qty': 2}, {'id': 'C200', 'qty': 1}]}, lines_ok))
print('V1 1 cup then 2 bowls, same receipt          ->', took({'items': [{'id': 'C200', 'qty': 1}, {'id': 'B100', 'qty': 2}]}, lines_ok))
short = {'cart': [{'id': 'B100', 'qty': 1}, {'id': 'C200', 'qty': 1}]}
print('V1 1 bowl then 2 cups, short receipt (1 cup) ->', took({'items': [{'id': 'B100', 'qty': 1}, {'id': 'C200', 'qty': 2}]}, short))
print('V2 unknown id, refusal text                  ->', took({'items': [{'id': 'X999', 'qty': 1}]}, {'issue_text': 'not found'}))
print('V4 amount=price 12, qty 1, want 3            ->', took({'id': 'B100', 'qty': 3}, {'line': {'id': 'B100', 'qty': 1, 'amount': 12}}))
print('V4 amount only, want 3 (price 12)           ->', took({'id': 'B100', 'qty': 3}, {'line': {'id': 'B100', 'amount': 12}}))
print('remove 1, no schema (read as an addition), line at 2 ->', took({'id': 'B100', 'qty': 1, 'change': 'remove'}, {'line': {'id': 'B100', 'qty': 2}}))
o.schemas = {'set_cart': {'properties': {'change': {'enum': ['add', 'remove']}}}}
print('partial removal 3->2 with enum schema        ->', took({'id': 'B100', 'qty': 1, 'change': 'remove'}, {'line': {'id': 'B100', 'qty': 2}}))
print('full removal, line gone, enum schema         ->', took({'id': 'B100', 'qty': 3, 'change': 'remove'}, {'cart': []}))
