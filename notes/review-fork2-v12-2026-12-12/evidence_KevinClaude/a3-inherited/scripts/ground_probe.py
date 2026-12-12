"""Offline probe of v12's module-level _need_grounded (pure function; no model or network call).
Shows which reader readings v12's grounding keeps or drops. The source sasu_v8 has no grounding step in hear()
(it returns the reader's dict unchanged), so every reading below would be kept there (by reading the source text)."""
import runpy, sys, types
stub = types.ModuleType('src.agent.proxy_client')
class ProxyClient:  # refuses every call: no model or network access
    def __init__(self, *a, **k): pass
    def post(self, *a, **k): raise RuntimeError('refused offline')
stub.ProxyClient = ProxyClient
for name in ('src', 'src.agent'):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules['src.agent.proxy_client'] = stub
m = runpy.run_path(sys.argv[1], run_name='agent_probe')
G, PW, BV = m['_need_grounded'], m['_plain_words'], m['_bare_value']
cases = [
    ('color: navy blue', 'What colour would you like for the jumper?', 'Navy, please.'),
    ('material: 100% wool', 'What material would you like for the scarf?', 'It has to be wool.'),
    ('size: US 10', 'What size would you like for the shoes?', 'Size 10.'),
    ('gender: men', 'Who is the watch for?', "It's for a man."),
    ('color: black', 'What colour would you like for the hoodie?', 'Black, please.'),
    ('capacity: 64 GB', 'What capacity would you like?', 'At least 64GB.'),
    ('length: 30 cm', 'What length would you like for the shelf?', 'It needs to be 30 cm.'),
    ('length: 30 mm', 'What length would you like for the shelf?', 'It needs to be 30 cm.'),
]
for need, q, a in cases:
    prop, _, value = need.partition(':')
    print(f'{need!r:28} | A: {a!r:28} | v12 grounding keeps: {G(PW(prop), BV(value), q, a)}')
