import sys, types
sys.dont_write_bytecode = True
# stub the platform client so the agent module imports offline (no model, no network)
src = types.ModuleType('src'); agent = types.ModuleType('src.agent'); pc = types.ModuleType('src.agent.proxy_client')
class ProxyClient:
    def __init__(self, *a, **k): pass
    def __getattr__(self, name):
        def refuse(*a, **k): raise RuntimeError('model calls refused offline')
        return refuse
pc.ProxyClient = ProxyClient
sys.modules.update({'src': src, 'src.agent': agent, 'src.agent.proxy_client': pc})
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/e2-7/v12copy')
import agent_v12 as A
pairs = [
    ('moccasin', 'mocassins', 'style'),
    ('moccasin', 'moccasin', 'style'),
    ('sodimm', '204-pin so-dimm', 'form factor'),
    ('sodimm', 'sodimm', 'form factor'),
    ('sodimm', 'SO-DIMM', 'form factor'),
    ('showing moccasin', 'moccasin', 'style'),
    ('platinum plated silver', 'platinum-plated sterling silver', 'color'),
    ('ankle', 'ankle length', 'pants length'),
    ('loose', 'loose fit', 'fit'),
]
for want, have, prop in pairs:
    print(f'_near_holds({want!r}, {have!r}) =', A._near_holds(want, have, A._ignored(prop)))
for prop, key in [('form factor', 'form-factor'), ('form factor', 'memory-type'), ('style', 'style'), ('light effects', 'light effect'), ('light effects', 'lighting effects'), ('metal colour', 'color'), ('color', 'metal color'), ('material', 'material'), ('memory form factor','form-factor')]:
    print(f'_names({prop!r}, {key!r}) =', A._names(A._spelled(prop), A._spelled(key)))
