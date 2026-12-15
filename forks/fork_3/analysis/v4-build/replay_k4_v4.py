"""Component replay of v3's K4 decline with v4's code (the method of Codex's finish-v3-Codex.py, `replay`).

The run is local-runs/kevin-2026-12-15/f3v3/K4-f3v3-s0, basket t-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48.
v4's `Cairn.run` is driven with v3's 25 recorded model replies, in order, and the clock advances by each call's
recorded seconds. Every store action is checked against v3's recorded action through step 92; a first difference is
reported as a divergence and the replay stops there. From step 93 on, store answers are synthetic and are not
measurements:
- a cart write gets the store's cart of step 86 with the written line added (`accepted`), or the same cart with an
  error (`refused`);
- `open` gets the answer recorded for the same listing;
- an order or a decline ends the episode.
A model call beyond the 25 recorded ones gets no reply.

Usage (repository root): python3 -I -B forks/fork_3/analysis/v4-build/replay_k4_v4.py [AGENT_PATH]
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RUN = ROOT.parents[1] / 'local-runs/kevin-2026-12-15/f3v3/K4-f3v3-s0'
TASK = 't-b47de9595e+t-b834e3e526+t-cfa0144fb0+t-dea5de2a48'
AGENT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / 'forks/fork_3/agent.py'
sys.argv = [sys.argv[0], str(AGENT)]
spec = importlib.util.spec_from_file_location('guard_fixtures_v3', ROOT / 'forks/fork_3/analysis/v3-build/guard_fixtures_v3.py')
g3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g3)
agent, proxy = g3.load()


class Clock:
    def __init__(self):
        self.now = 1e6

    def monotonic(self):
        return self.now

    def time(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Diverged(Exception):
    pass


def replay(mode):
    events = json.loads((RUN / 'events' / f'X0-{TASK}.json').read_text())
    with (RUN / 'calls.jsonl').open() as stream:
        calls = [r for r in map(json.loads, stream) if r['episode'] == 'X0:' + TASK]
    prompt = calls[0]['request']['messages'][0]['content']
    tools = []
    for line in prompt[0]['text'].split('TOOLS:\n')[-1].strip().splitlines():
        name, rest = line[2:].split(': ', 1)
        desc, schema = rest.split(' | parameters: ')
        tools.append(dict(type='function', function=dict(name=name, description=desc, parameters=json.loads(schema))))
    query = prompt[1]['text'].split('REQUEST:\n')[-1].strip()
    agent.time = Clock()
    state = dict(step=0, count=0, extra_models=0, after=[])

    def respond(client, path, body):
        if not path.startswith('/environment'):
            if state['count'] >= len(calls):
                state['extra_models'] += 1
                return proxy.Result(None, {'status': 599, 'body': 'no recorded reply'})
            row = calls[state['count']]
            state['count'] += 1
            if row['model'] != body['model'] or agent._spend_kind(row['request']['messages']) != agent._spend_kind(body['messages']):
                raise Diverged(f"model call {state['count']}: {body['model']} {agent._spend_kind(body['messages'])} against recorded "
                               f"{row['model']} {agent._spend_kind(row['request']['messages'])}")
            agent.time.sleep(row['elapsed'])
            return proxy.Result(row['response'])
        action = body['action']
        state['step'] += 1
        step = state['step']
        if step <= 92:
            row = events[step - 1]
            call = row['tool_call']
            if action['name'] != call['name'] or action['args'] != json.loads(call['arguments']):
                raise Diverged(f"store step {step}: {action['name']} {action['args']} against recorded {call['name']} {call['arguments']}")
            return proxy.Result(row['environment_result'])
        state['after'].append((step, action['name'], action['args']))
        if action['name'] == 'stash_to_cart':
            old = events[85]['environment_result']['observation']
            ident = action['args'].get('listing_number')
            item = s.rows.get(ident) or {}
            added = {k: item.get(k) for k in ('sku_code', 'title', 'price')}
            added['line_pieces'] = action['args'].get('number_wanted', 1)
            obs = dict(bag_items=old['bag_items'] + [added], subtotal=old['subtotal'] + (item.get('price') or 0))
            if mode == 'refused':
                obs = dict(error='Unable to add this listing.', **old)
            return proxy.Result(dict(step=step, observation=obs, finished=False))
        if action['name'] == 'open':
            previous = next((e['environment_result'] for e in events if e['tool_call']['name'] == 'open'
                             and json.loads(e['tool_call']['arguments']) == action['args']), None)
            if previous is None:
                return proxy.Result(dict(step=step, observation={'error': 'not recorded'}, finished=False))
            return proxy.Result(dict(step=step, observation=previous['observation'], finished=False))
        if action['name'] in ('order_item', 'pass_request'):
            return proxy.Result(dict(step=step, observation={}, finished=True))
        return proxy.Result(dict(step=step, observation={'error': 'not recorded'}, finished=False))

    proxy.ProxyClient.post_verbose = respond
    view = dict(query=query, tools=tools, max_steps=128)
    s = agent.Cairn({'environment': {'binding': {}, 'policy_view': view}})
    try:
        s.run()
        diverged = ''
    except Diverged as error:
        diverged = str(error)
    wrote = [a for a in state['after'] if a[1] == 'stash_to_cart']
    print(f"{mode}: recorded store steps matched through {min(state['step'], 92) if not diverged else state['step'] - 1}; "
          f"divergence: {diverged or 'none'}")
    print(f"   model replies used {state['count']} of {len(calls)}; extra model calls {state['extra_models']}; cost {s.cost:.6f}; "
          f"loop peak {s.spend_seen.get(('loop', agent.LIGHT))}; spend_out {s.__dict__.get('spend_out')}")
    print(f"   store actions after step 92: {state['after']}")
    print(f"   cart write of the knit listing p-0ac9addd7253: {any(a[2].get('listing_number') == 'p-0ac9addd7253' for a in wrote)}; "
          f"last action {s.dialogue[-1]['tool_call']['name'] if s.dialogue else None}; ordered {any(a[1] == 'order_item' for a in state['after'])}")
    return diverged, state


if __name__ == '__main__':
    print(f'agent: {AGENT.relative_to(ROOT) if AGENT.is_relative_to(ROOT) else AGENT}')
    for case in ('accepted', 'refused'):
        replay(case)
