"""v8's interviewer on qualifying-like plans, with the qualifying shopper's rule applied to every reply.

The shopper rule (measured in `position_law.py`): each message is classified to one subject, the first listed property
the shopper holds as a subject (a held-back property or a decoy). A held-back property gets its reveal, a decoy gets a
no-preference reply, and properties not held as subjects are passed over.

The interviewer runs offline. Its plan model is replaced by a fixed plan, which is the order v8's own questions show
for the task. The shopper replies by the rule from a stated subject list. Each case prints:
- the questions sent and the replies;
- the `list_settled` traces, which show what the interviewer counts as asked;
- whether the held-back property was revealed.

Cases (subjects: points and decoys, as the qualifying record and `position_law.py` part 3 show them):
- dining set (`t-20fcb00ff0`): plan style, material, shape, set pieces, table base, table height, pack size. Point:
  table base; decoys: style, material, set pieces.
- router (`t-0040fbe66b`, run 1): plan maximum download speed, max upload speed, power consumption, ports, network,
  plug type, wifi standard. Points: maximum download speed, network; decoys: max upload speed, plug type.

With `--law`, the short-list branch of `settle` is switched off (`limits.list_short = 0`), so every reply is settled by
`reorder_lane`, the rule v8 already applies to long lists: on a no-preference reply only the first listed property is
settled; on a reveal, the properties listed after the answered one stay open. This is the countermeasure of the
document's section 3, replayed without changing the agent's file.

With `--law --tested`, a property also counts as asked (`lane_asked`, which `lead_first` puts last when it fills a
question) only once it has been tested under the law: it led a message, or it was answered. A property that followed a
no-preference lead is untested and fills the next question like a new one.

Usage: python3 -I settle_replay.py AGENT_PATH [--law [--tested]]
"""
import os
import re
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'review-fork2-v5-2026-12-11', 'scripts', 'code'))
from common import *  # noqa: E402,F403

CASES = [
    ('dining set', 'Dining Room Sets', ['style', 'material', 'shape', 'set pieces', 'table base', 'table height', 'pack size'],
     {'table base': 'Stick to trestle when it comes to table base; that is settled on my side.'}, ['style', 'material', 'set pieces']),
    ('router', 'Routers', ['maximum download speed', 'max upload speed', 'power consumption', 'ports', 'network', 'plug type', 'wifi standard'],
     {'maximum download speed': 'Stick to 100-499 mbps when it comes to maximum download speed.', 'network': 'Stick to wireless n when it comes to network.'},
     ['max upload speed', 'plug type']),
]
GENERIC = "I've no real opinion there, so choose for the both of us."
m, client = load(sys.argv[1])


def listed(text):
    q = text.lower()
    found = re.search(r'\bwhat\s+(.*?)\s+would\b', q) or re.search(r'particular\s+(.*?)(?:\?|$| for )', q)
    body = found.group(1) if found else q
    return [p.strip(' ,.?') for p in re.split(r',|\bor\b', body) if p.strip(' ,.?')]


for name, shelf, plan, points, decoys in CASES:
    keys = {label: str(i) for i, label in enumerate(plan)}
    shelf_rows = [L(f'p-{name[:3]}{i}', shelf, 100 + i, {label: f'v{(i + j) % 3}' for j, label in enumerate(plan)}) for i in range(6)]
    ep, shop = episode(m, client, shelf_rows, [(name, shelf, 1, [])], budget=10000, steps=38)
    ep.msg_limit = 3
    if '--law' in sys.argv[2:]:
        ep.limits.list_short = 0
    if '--tested' in sys.argv[2:]:
        base_settle = ep.settle

        def settle(number, labels, shown, new, crowded, base_settle=base_settle, ep=ep):
            base_settle(number, labels, shown, new, crowded)
            used = ep.lane_used.get(number, set())
            ep.lane_asked[number] = {w for w in ep.lane_asked.get(number, set()) if w in used}
        ep.settle = settle
    subjects = set(points) | set(decoys)

    def reply(text):
        for prop in listed(text):
            for subject in subjects:
                if prop == subject:
                    return points.get(subject, GENERIC)
        return GENERIC
    log = []

    def respond(body, base=shop.respond):
        action = body.get('action') or {}
        if action.get('name') == 'message_customer':
            text = str((action.get('args') or {}).get('text') or '')
            shop.replies = [reply(text)]
            shop.nmsg = 0
            log.append((text, shop.replies[0]))
        return base(body)
    client.handler = respond
    plain = ep.ask

    def planner(kind, prompt, *a, plan=plan, plain=plain, **k):
        if kind == 'plan':
            return {'ask': [{'item': 1, 'label': label, 'hint': ''} for label in plan]}
        return plain(kind, prompt, *a, **k)
    ep.ask = planner
    ep.interview()
    print(f'== {name}: plan {plan}; points {sorted(points)}; decoys {decoys}')
    for q, a in log:
        print(f'   Q {q!r}\n     A {a!r}')
    for e in kinds(ep, 'list_settled'):
        print('   list_settled done', e.get('done'), '| next', e.get('next'), '| short', e.get('short', False))
    revealed = [p for p in points if any(points[p] == a for _, a in log)]
    print('   revealed:', revealed, '| lost:', [p for p in points if p not in revealed])
