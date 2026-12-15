"""Codex's finish probe (notes/fork-diagnostics-2026-12-15/scripts/finish-v19-Codex.py), run on any agent file.

The cases, listings, requests and the scripted approval reply are Codex's, unchanged. Two things differ:
- the agent file is an argument (Codex's script asserts v19's SHA-256);
- each case prints its outcome instead of asserting it, so that a version on which an outcome differs is shown, not
  stopped. `starved` is read with getattr, because builds before v19 have no such attribute.

The question it answers for the v19 review assessment: is each defect Codex reproduced on v19 also in v18 and
earlier, or did v19 bring it?

Usage (repository root):  python3 -I -B .../codex_probe_by_version.py AGENT_PATH [AGENT_PATH ...]
Each path runs in its own process (the agent module patches time.sleep globally).
"""
import json
import runpy
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FORK = ROOT / 'forks' / 'fork_2'


def one(artifact):
    sys.argv = [str(FORK / 'checks/review_unread.py'), artifact]
    review = runpy.run_path(sys.argv[0], run_name='library')
    lib = review['LIB']
    agent, proxy = lib['load'](artifact)
    for name, text in [('unread', review['UNREADABLE']), ('empty', '{}'), ('read', review['NOT_RIGHT'])]:
        try:
            r = review['run'](agent, proxy, text)
        except AttributeError as exc:
            print(f'  verdict {name:7} not applicable ({exc}; the heavy review\'s rights came with v18)')
            continue
        print(f'  verdict {name:7} stands={r["stands"]} kept={r["kept"]} judged_again={r["judged_again"]}')

    def finish(label, listings, items, cap, held, request, approval=False):
        module, client = lib['load'](artifact)
        ep, store = lib['episode'](module, client, listings=listings, items=items, budget=cap, cart=list(held.items()))
        ep.no_credit = False
        ep.request = request
        if approval:
            task = 'Ask me to approve the order before buying.'
            ep.request += ' ' + task
            ep.process = [dict(when='order', step=task, messages=1, reply=True, conditional=False)]
            ep.msg_limit = 2

            def post(self, route, body):
                if route == '/environment/call':
                    return lib['Reply'](client.handler(body))
                verdict = {'steps': [{'step': task, 'done': False, 'lines': []}], 'call': None}
                return lib['Reply'](review['answer'](json.dumps(verdict)))
            client.post_verbose = post
        else:
            ep.in_rate[module.LIGHT] = 1e-3
            ep.cost = ep.limits.spend_hard - 0.006
            ep.chat = [{'role': 'system', 'content': 'guide'}, {'role': 'user', 'content': ep.request}]
            ep.turns(ep.limits.loop_calls, ep.limits.spend_hard)
        ep.end_episode()
        events = [row['kind'] for row in ep.trace if row['kind'] in {
            'starved', 'code_pass', 'gate_unproven', 'gate', 'forced_buy', 'short_cart_refused', 'forced_refuse'}]
        refused = sum(1 for row in ep.trace if row['kind'] == 'spend_skip' and row.get('model') == module.LIGHT)
        print(f'  {label:22} ended={store.ended} store_calls={store.calls} events={events} '
              f'model_calls={ep.calls} state={getattr(ep, "starved", "absent")} light_refusals={refused}')

    blue, brown, cheap = 'p-c00001', 'p-c00002', 'p-c00009'
    cards = lib['CARDS']
    for name, qty, cap, start in [('correct', 1, 2000, blue), ('wrong color', 1, 2000, brown), ('over budget', 1, 1200, blue),
                                  ('short', 2, 3500, blue), ('empty', 1, 2000, None), ('approval', 1, 2000, blue)]:
        finish(name, cards, [('cardigan', 'Cardigans', qty, ['color: blue'])], cap, {start: 1} if start else {},
               f'Buy {qty} blue cardigan(s) for at most {cap} in total.', approval=name == 'approval')
    both = cards + [lib['listing']('p-h00002', 'Hoodies', 900, {'color': 'black', 'material': 'cotton'}),
                    lib['listing'](cheap, 'Cardigans', 1000, {'color': 'blue', 'material': 'cotton'})]
    for start in (None, blue, cheap):
        finish(f'joint held {start}', both, lib['TWO'], 2000, {start: 1} if start else {},
               'Buy one blue cardigan and one black hoodie for at most 2000 in total.')


if __name__ == '__main__':
    if len(sys.argv) == 2 and sys.argv[1].startswith('--one='):
        one(sys.argv[1][6:])
    else:
        for path in sys.argv[1:]:
            print(f'== {path}', flush=True)
            subprocess.run([sys.executable, '-I', '-B', __file__, f'--one={path}'], check=False)
