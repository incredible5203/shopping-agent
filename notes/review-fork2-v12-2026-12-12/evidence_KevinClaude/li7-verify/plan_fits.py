# Offline: evaluate v12's heavy_plan_fits on the six recorded run65 basket plan prompts, at the probe tools'
# hard-coded max_steps 38 (step 0) and at the basket world's limit (30*4+8 = 128) with the step recorded at plan time.
# No model call: the ProxyClient stub refuses every route.
import gzip, json, sys, types, importlib.util
REPO = '/work/_tensor/oro/private/oro/forks/fork_2'
stub = types.ModuleType('src.agent.proxy_client')
class ProxyClient:
    def __init__(self, **kw): pass
    def post_verbose(self, route, body):
        raise RuntimeError('no calls offline: ' + route)
stub.ProxyClient = ProxyClient
for name in ('src', 'src.agent'):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules['src.agent.proxy_client'] = stub
spec = importlib.util.spec_from_file_location('v12', REPO + '/agent_v12.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
m.time.sleep = lambda s: None
print('SPEND_CEILING', round(m.SPEND_CEILING, 5), 'STEP_ROOM', m.STEP_ROOM)
START = 'You choose the questions a shopping agent sends to a shopper.'
prompts = {}
for line in open(REPO + '/eval/run65-f2v12-basket4-subject/calls.jsonl'):
    d = json.loads(line)
    msgs = d['request']['messages']
    txt = msgs[-1]['content'] if isinstance(msgs[-1]['content'], str) else ''
    if txt.startswith(START):
        prompts[d['episode']] = (txt, d['model'])
# plan_light traces (cost, loop_room) from the events files
import glob, os
ev = {}
for f in glob.glob(REPO + '/eval/run65-f2v12-basket4-subject/events/*.json'):
    data = json.load(open(f))
    rows = data if isinstance(data, list) else (data.get('events') or data.get('trace') or [])
    pl = [e for e in rows if isinstance(e, dict) and e.get('kind') == 'plan_light']
    key = 'X0:' + os.path.basename(f)[3:-5]
    ev[key] = pl[0] if pl else None
for ep, (txt, model) in sorted(prompts.items()):
    tr = ev.get(ep) or {}
    cost = tr.get('cost', 0.0)
    out = {}
    for label, max_steps, step in (('probe 38 @0', 38, 0), ('basket 128 @recorded', 128, 128 - round(tr.get('loop_room', 0) / m.STEP_ROOM))):
        loom = m.Loom({'environment': {'policy_view': {'query': 'x', 'tools': [], 'max_steps': max_steps}, 'binding': {}}})
        loom.cost = cost
        loom.env.step = step if hasattr(loom.env, 'step') and not isinstance(type(loom.env).__dict__.get('step'), property) else step
        try:
            loom.env.step = step
        except Exception as exc:
            pass
        fits = loom.heavy_plan_fits(txt)
        out[label] = (fits, loom.left())
    print(ep[3:40], 'chars', len(txt), 'recorded model', model.split('/')[-1], 'cost@plan', cost, out)
