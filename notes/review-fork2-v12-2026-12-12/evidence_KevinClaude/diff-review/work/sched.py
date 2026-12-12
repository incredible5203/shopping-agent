"""Offline interviewer schedules for fork_2 agents (v8, v12, v11), model stubbed.

Our own harness (review scratch). The agent's own Interview code runs on a toy store; only these are replaced:
- plan_lanes -> fixed lanes (so every arm sees the same lane state);
- widen -> no-op (no store searching before the interview);
- hear -> a rule reader that follows the HEAR JSON contract (needs / crowded / free).
The source (sasu_v8) and the control copy are NOT executed. A 'srcequiv' arm is v12 with
(a) reorder_lane replaced by our own re-statement of the source's ordering branch and
(b) the source's reserve formula (max of order-stage messages); it is a reading-based reference, not the source.

Usage: python3 -I -B sched.py AGENT_PATH [--arm NAME] [--json OUT]
"""
import argparse
import itertools
import json
import re
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
LIB = runpy.run_path(str(HERE.parent / 'checks' / 'finish.py'), run_name='lib')

SHELVES = [
    ('lamp', 'Lamps', ['style', 'finish', 'bulb type', 'height', 'shade material', 'switch type']),
    ('rug', 'Rugs', ['pattern', 'pile height', 'shape', 'fiber', 'backing', 'color']),
    ('kettle', 'Kettles', ['capacity', 'body material', 'power', 'colour', 'shutoff', 'base type']),
    ('towel', 'Towels', ['weave', 'fabric', 'size', 'tone', 'weight', 'pack size']),
]
VALUES = ['alpha', 'bravo', 'charlie']
PACING = 'Kindly ask only one thing at a go; my mind is already juggling the practice roster.'
OPEN = 'No special demand on that matter, so carry on.'
CONFUSED = "Sorry, I am not sure what you are asking me there - could you put it another way?"
QUESTION = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example .*)?\?$')


def parse(text):
    hit = QUESTION.match(text.strip())
    if not hit:
        return None, []
    return hit.group(2), [p.strip() for p in re.split(r',\s*|\s+or\s+', hit.group(1)) if p.strip()]


class Shopper:
    """dialect: open | pacing | one ; single: nopref | confused (reply to a single non-point question in several-item tasks)."""

    def __init__(self, names, points, dialect, single):
        self.names, self.points, self.dialect, self.single = names, points, dialect, single
        self.log = []
        self.revealed = set()

    def reply(self, text):
        item, labels = parse(text)
        number = self.names.index(item) + 1 if item in self.names else 0
        many = len(self.names) > 1
        pts = self.points.get(number, {})
        if not labels:
            cls, said = 'confused' if many else 'nopref', None
        elif self.dialect == 'open':
            cls, said = 'nopref', None
        elif len(labels) >= 2 and self.dialect == 'pacing':
            cls, said = 'pacing', None
        elif len(labels) >= 2 and self.dialect == 'pacnew':
            said = next((l for l in labels if l in pts), None)
            cls = 'pacnew' if said is not None else 'pacing'
        elif len(labels) >= 2 and self.dialect == 'all' and any(l in pts for l in labels):
            said = [l for l in labels if l in pts]
            cls = 'all'
        else:
            said = next((l for l in labels if l in pts), None)
            if said is not None:
                cls = 'reveal'
            else:
                cls = 'confused' if (many and self.single == 'confused') else 'nopref'
        if cls in ('reveal', 'pacnew'):
            self.revealed.add((number, said))
            answer = ('One at a time, please. ' if cls == 'pacnew' else '') + f'For the {item}, the {said} must be {pts[said]}.'
        elif cls == 'all':
            for l in said:
                self.revealed.add((number, l))
            answer = ' '.join(f'For the {item}, the {l} must be {pts[l]}.' for l in said)
        else:
            answer = {'pacing': PACING, 'nopref': OPEN, 'confused': CONFUSED}[cls]
        self.log.append({'n': number, 'labels': labels, 'cls': cls, 'said': said, 'text': text})
        return answer, cls, number, labels, said


def run(m, client, n_items, limit, dialect, single, pattern, process, arm, late=False):
    shelves = SHELVES[:n_items]
    listings = []
    for s, (name, shelf, keys) in enumerate(shelves):
        for v in range(3):
            listings.append(LIB['listing'](f'p-{s}{v}0000', shelf, 900 + 100 * v, {k: f'{VALUES[v]} {k}' for k in keys}))
    items = [(name, shelf, 1, []) for name, shelf, _ in shelves]
    ep, store = LIB['episode'](m, client, listings=listings, items=items, budget=10000, steps=60)
    lanes = {i + 1: list(keys) for i, (_, _, keys) in enumerate(shelves)}
    points = {}
    for i in range(1, n_items + 1):
        pos = pattern(i)
        points[i] = {lanes[i][p - 1]: f'{VALUES[(p + i) % 3]} {lanes[i][p - 1]}' for p in pos}
    shopper = Shopper([name for name, _, _ in shelves], points, dialect, single)
    original = store.respond
    last = {}

    def respond(body, store=store, original=original):
        action = body.get('action') or {}
        if action.get('name') == 'message_customer':
            text = str((action.get('args') or {}).get('text') or '')
            answer, cls, number, labels, said = shopper.reply(text)
            last.update(cls=cls, number=number, labels=labels, said=said)
            store.step += 1
            return {'observation': {'value': answer}, 'finished': False, 'step': store.step}
        return original(body)
    client.handler = respond

    def hear(batch, models=None, sizes=None):
        cls = last.get('cls')
        if cls == 'pacing':
            return {'crowded': [1]}
        if cls in ('reveal', 'pacnew'):
            n, said = last['number'], last['said']
            out = {'needs': [{'item': n, 'need': f'{said}: {points[n][said]}', 'points': False}]}
            if cls == 'pacnew':
                out['crowded'] = [1]
            return out
        if cls == 'all':
            n = last['number']
            return {'needs': [{'item': n, 'need': f'{l}: {points[n][l]}', 'points': False} for l in last['said']]}
        if cls == 'nopref':
            return {'free': [{'item': last.get('number') or 1, 'property': l} for l in last.get('labels') or []]}
        return {}
    ep.hear = hear
    ep.widen = lambda: None
    ep.plan_lanes = lambda count: {k: list(v) for k, v in lanes.items()}
    ep.msg_limit = limit
    ep.msg_used = 0
    ep.process = []
    if process == 'approval':
        ep.process = [{'step': 'Ask the shopper to approve the order before checkout', 'when': 'order', 'messages': 1, 'reply': True}]
    elif process == 'choose+approval':
        ep.process = [{'step': 'Tell the shopper which listing you chose for each item', 'when': 'choose', 'messages': 1, 'reply': True},
                      {'step': 'Ask the shopper to approve the order before checkout', 'when': 'order', 'messages': 1, 'reply': True}]
    ep.reserve, ep.held = 0, 0
    ep.keep_messages()
    diverged = []
    if arm == 'srcequiv':
        talk = [p['messages'] for p in ep.process if p['when'] == 'order' and p['messages']]
        ep.reserve = min(max(talk), ep.msg_limit) if talk else 0
        again = any((p['when'] == 'order' and p['messages'] and p.get('reply', True) for p in ep.process))
        room = ep.msg_limit - ep.reserve - ep.limits.held_questions
        ep.held = ep.limits.held_questions if again and room >= ep.limits.held_min_questions else 0

        def reorder_src(new, labels, number, used, ep=ep):
            hit = ep.answered_label(labels, new) if new else -1
            if ep.listing:
                ep.quiet_lists.append((number, [label for i, label in enumerate(labels) if i != hit]))
            ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
            used.update((m._words(label) for label in labels[:max(hit, 0) + 1]))
            rest = [label for label in ep.lanes.get(number) or [] if label not in labels]
            ep.lane_misses[number] = 0 if hit >= 0 else ep.lane_misses.get(number, 0) + 1
            if ep.lane_misses[number] and ep.lane_misses[number] % 2 == 0:
                ahead = [label for _, _, label in sorted(((abs(i - (len(ahead) - 1) / 2), i, label) for i, label in enumerate(ahead)))]
                ep.lanes[number] = rest + ahead
            else:
                ep.lanes[number] = ahead + rest
        ep.reorder_lane = reorder_src
    else:
        if hasattr(ep, 'reorder_lane'):
            inner = ep.reorder_lane

            def reorder_watch(new, labels, number, used, ep=ep, inner=inner):
                hit = ep.answered_label(labels, new) if new else -1
                ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
                rest = [label for label in ep.lanes.get(number) or [] if label not in labels]
                misses = 0 if hit >= 0 else ep.lane_misses.get(number, 0) + 1
                if misses and misses % 2 == 0:
                    cen = [label for _, _, label in sorted(((abs(i - (len(ahead) - 1) / 2), i, label) for i, label in enumerate(ahead)))]
                    src = rest + cen
                else:
                    src = ahead + rest
                inner(new, labels, number, used)
                if list(ep.lanes[number]) != src:
                    diverged.append({'item': number, 'labels': list(labels), 'v': list(ep.lanes[number]), 'src': src})
            ep.reorder_lane = reorder_watch
    free0 = ep.msgs_free()
    oracle = []
    if ORACLE:
        real_ask_next = ep.ask_next

        def ask_next_checked(told, floor=6, ep=ep, real=real_ask_next):
            # the source rule, restated from reading control/agent_v8.py (list_now 7364-7368, next_ask 7412-7418,
            # ask_next 7437-7461); our own statement, not the source executed
            follow = [f for f in ep.follow_up if not ep.told_about(f[0], f[1][0])]
            prev = shopper.log[-1] if shopper.log else None
            if prev and prev['cls'] == 'pacing' and len(prev['labels']) >= 2:
                # settle (source 7476-7481): a pacing reply with nothing new to a multi-label question turns lists off and
                # re-asks the question's first label not yet settled, about the same item, before anything else
                want = (prev['n'], [next((l for l in prev['labels'] if m._words(l) not in ep.lane_used.get(prev['n'], set())), prev['labels'][0])])
            elif follow:
                want = (follow[0][0], list(follow[0][1]))
            else:
                wide = ep.wide_ok
                free = ep.msgs_free()
                width = (max(3, 4 if wide else 0) if free <= 1 else (4 if wide else 2)) if ep.listing else 1
                first = {n: i for i, n in enumerate(ep.plan_order)}
                want = (0, [])
                for n in sorted(ep.lanes, key=lambda n: (ep.lane_found.get(n, 0) > 0, ep.lane_spent.get(n, 0), first.get(n, len(first) + n))):
                    left = [l for l in ep.lanes[n] if m._words(l) not in ep.lane_used[n] and not ep.told_about(n, l)]
                    if left:
                        want = (n, left[:width])
                        break
            before = len(shopper.log)
            batch = real(told, floor)
            if len(shopper.log) > before:
                got = (shopper.log[before]['n'], shopper.log[before]['labels'])
                if got != want:
                    oracle.append({'want': want, 'got': got, 'free': ep.msgs_free(), 'msg': before + 1})
            return batch
        ep.ask_next = ask_next_checked
    error = None
    try:
        ep.interview()
        if late:
            ep.late_question()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:200]
    sched = [(e['n'], e['labels'], e['cls']) for e in shopper.log]
    kinds = [t.get('kind') for t in ep.trace if t.get('kind') in ('lists_off', 'one_product', 'quiet_cleared', 'ask_too_long', 'wide_on', 'late_ask', 'held_kept', 'held_unspent')]
    return {'items': n_items, 'limit': limit, 'dialect': dialect, 'single': single, 'process': process,
            'reserve': ep.reserve, 'held0': None, 'free0': free0, 'sched': sched, 'sent': len(sched),
            'revealed': sorted(shopper.revealed), 'points': sum(len(v) for v in points.values()),
            'touched': sorted({n for n, _, _ in sched}), 'distinct': len({(n, l) for n, ls, _ in sched for l in ls}),
            'mode': ep.ask_mode, 'error': error, 'trace': kinds, 'diverged': diverged, 'oracle': oracle}


ORACLE = '--oracle' in sys.argv
DIALECTS = [('open', 'nopref'), ('pacing', 'nopref'), ('pacing', 'confused'), ('one', 'nopref'), ('one', 'confused')]
if '--more' in sys.argv:
    DIALECTS += [('all', 'nopref'), ('all', 'confused'), ('pacnew', 'nopref'), ('pacnew', 'confused')]
PATTERNS = {
    'pt@1': lambda i: [1],
    'pt@2': lambda i: [2],
    'pt@3': lambda i: [3],
    'mixed': lambda i: [((i - 1) % 3) + 1],
    'two@1,3': lambda i: [1, 3],
    'two@1,2': lambda i: [1, 2],
    'three@1,2,4': lambda i: [1, 2, 4],
}


def fmt(r, names):
    out = []
    for n, labels, cls in r['sched']:
        out.append(f"{names[n - 1] if n else '?'}[{'+'.join(labels)}]->{cls}")
    return ' | '.join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('agent')
    ap.add_argument('--arm', default='own')
    ap.add_argument('--json')
    ap.add_argument('--late', action='store_true')
    ap.add_argument('--oracle', action='store_true')
    ap.add_argument('--more', action='store_true')
    a = ap.parse_args()
    m, client = LIB['load'](a.agent)
    rows = []
    names = [s[0] for s in SHELVES]
    for process in ('none', 'approval', 'choose+approval'):
        for n_items, limit in itertools.product((1, 2, 3, 4), (2, 3, 4)):
            for dialect, single in DIALECTS:
                if n_items == 1 and single == 'confused':
                    continue
                for pname, pat in PATTERNS.items():
                    r = run(m, client, n_items, limit, dialect, single, pat, process, a.arm, late=a.late)
                    r['pattern'] = pname
                    r['text'] = fmt(r, names)
                    rows.append(r)
    if a.json:
        Path(a.json).write_text(json.dumps(rows, indent=0))
    errs = [r for r in rows if r['error']]
    over = [r for r in rows if r['sent'] > r['limit']]
    div = [r for r in rows if r['diverged']]
    orc = [r for r in rows if r['oracle']]
    print('runs', len(rows), 'errors', len(errs), 'over-limit', len(over), 'reorder divergences', len(div), 'oracle mismatches (runs)', len(orc), 'questions', sum(len(r['oracle']) for r in rows), 'of', sum(r['sent'] for r in rows))
    for r in errs[:5]:
        print('ERR', r['items'], r['limit'], r['dialect'], r['single'], r['pattern'], r['process'], r['error'])


if __name__ == '__main__':
    main()
