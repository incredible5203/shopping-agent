"""Independent re-measurement of v12's reorder_lane departure on a synthetic interview grid (offline, model refused).

Own harness (not the finding's sched.py). v12's real Interview code runs on a toy store built with the repo's
checks/finish.py library (its loader refuses every model call). Replaced on the episode only:
  plan_lanes -> fixed lanes; widen -> no-op; hear -> a rule reader of my shopper's reply (HEAR contract: needs/crowded/free).
Arms:
  v12   : v12 as frozen; a watcher compares each reorder with my restatement of the source rule on the same state
          (full lane list and live order = labels not used and not told).
  srcro : v12 with reorder_lane replaced by my restatement of the source rule (control/agent_v8.py:7494-7507);
          the source itself is never executed.
Grid (same shape as the finding describes): processes none/approval/choose+approval; 1-4 items; message limits 2-4;
dialects open/pacing/one/all/pacnew x single-question reply nopref/confused (confused only with 2+ items);
point patterns pt@1, pt@2, pt@3, mixed, two@1,3, two@1,2, three@1,2,4.
"""
import itertools
import json
import re
import runpy
import sys
from collections import Counter

REPO = '/work/_tensor/oro/private/oro'
LIB = runpy.run_path(f'{REPO}/forks/fork_2/checks/finish.py', run_name='lib')
AGENT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else f'{REPO}/forks/fork_2/agent_v12.py'
LATE = '--late' in sys.argv
m, client = LIB['load'](AGENT)

SHELVES = [('lamp', 'Lamps', ['style', 'finish', 'bulb type', 'height', 'shade material', 'switch type']),
           ('rug', 'Rugs', ['pattern', 'pile height', 'shape', 'fiber', 'backing', 'color']),
           ('kettle', 'Kettles', ['capacity', 'body material', 'power', 'colour', 'shutoff', 'base type']),
           ('towel', 'Towels', ['weave', 'fabric', 'size', 'tone', 'weight', 'pack size'])]
VALS = ['amber', 'basalt', 'cobalt']
ASK = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example .*)?\?$')


def read_question(text):
    hit = ASK.match(text.strip())
    if not hit:
        return None, []
    body = hit.group(1)
    if ' or ' in body:
        head, last = body.rsplit(' or ', 1)
        labels = [x.strip() for x in head.split(', ')] + [last.strip()]
    else:
        labels = [body.strip()]
    return hit.group(2), labels


class Shopper:
    def __init__(self, names, points, dialect, single):
        self.names, self.points, self.dialect, self.single = names, points, dialect, single
        self.log = []

    def answer(self, text):
        item, labels = read_question(text)
        n = self.names.index(item) + 1 if item in self.names else 0
        pts = self.points.get(n, {})
        many = len(self.names) > 1
        multi = len(labels) >= 2
        with_point = [l for l in labels if l in pts]
        if not labels:
            kind, said = ('confused' if many else 'nopref'), []
        elif self.dialect == 'open':
            kind, said = 'nopref', []
        elif multi and self.dialect == 'pacing':
            kind, said = 'pacing', []
        elif multi and self.dialect == 'pacnew':
            kind, said = ('pacnew', with_point[:1]) if with_point else ('pacing', [])
        elif multi and self.dialect == 'all' and with_point:
            kind, said = 'all', with_point
        elif with_point:
            kind, said = 'reveal', with_point[:1]
        else:
            kind, said = ('confused' if many and self.single == 'confused' else 'nopref'), []
        parts = [f'For the {item}, the {l} must be {pts[l]}.' for l in said]
        reply = {'pacing': 'Please ask me about one thing at a time.', 'nopref': 'Any is fine by me.',
                 'confused': 'I do not follow, could you rephrase?'}.get(kind, ' '.join(parts))
        if kind == 'pacnew':
            reply = 'One thing at a time, please. ' + reply
        self.log.append({'n': n, 'labels': labels, 'kind': kind, 'said': said})
        return reply


def src_reorder_factory(ep):
    # restated from control/agent_v8.py:7494-7507 (not executed from the source)
    def reorder(new, labels, number, used):
        hit = ep.answered_label(labels, new) if new else -1
        if ep.listing:
            ep.quiet_lists.append((number, [x for i, x in enumerate(labels) if i != hit]))
        ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
        used.update(m._words(x) for x in labels[:max(hit, 0) + 1])
        rest = [x for x in ep.lanes.get(number) or [] if x not in labels]
        ep.lane_misses[number] = 0 if hit >= 0 else ep.lane_misses.get(number, 0) + 1
        if ep.lane_misses[number] and ep.lane_misses[number] % 2 == 0:
            ahead = [x for _, _, x in sorted((abs(i - (len(ahead) - 1) / 2), i, x) for i, x in enumerate(ahead))]
            ep.lanes[number] = rest + ahead
        else:
            ep.lanes[number] = ahead + rest
        ep.trace.append({'kind': 'list_settled', 'item': number, 'done': labels[:hit + 1], 'next': ahead[:4]})
    return reorder


def one_run(n_items, limit, dialect, single, pattern, process, arm):
    shelves = SHELVES[:n_items]
    listings = [LIB['listing'](f'q-{s}{v}', shelf, 800 + 50 * v, {k: f'{VALS[v]} {k}' for k in keys})
                for s, (name, shelf, keys) in enumerate(shelves) for v in range(3)]
    items = [(name, shelf, 1, []) for name, shelf, _ in shelves]
    ep, store = LIB['episode'](m, client, listings=listings, items=items, budget=10000, steps=60)
    lanes = {i + 1: list(keys) for i, (_, _, keys) in enumerate(shelves)}
    points = {i: {lanes[i][p - 1]: f'{VALS[(p + i) % 3]} {lanes[i][p - 1]}' for p in pattern(i)} for i in lanes}
    shop = Shopper([s[0] for s in shelves], points, dialect, single)
    base = store.respond

    def respond(body):
        act = body.get('action') or {}
        if act.get('name') == 'message_customer':
            text = str((act.get('args') or {}).get('text') or '')
            store.step += 1
            return {'observation': {'value': shop.answer(text)}, 'finished': False, 'step': store.step}
        return base(body)
    client.handler = respond

    def hear(batch, models=None, sizes=None):
        last = shop.log[-1] if shop.log else None
        if not last:
            return {}
        n, kind = last['n'], last['kind']
        out = {}
        if kind in ('pacing', 'pacnew'):
            out['crowded'] = [1]
        if last['said']:
            out['needs'] = [{'item': n, 'need': f'{l}: {points[n][l]}', 'points': False} for l in last['said']]
        if kind == 'nopref':
            out['free'] = [{'item': n or 1, 'property': l} for l in last['labels']]
        return out
    ep.hear = hear
    ep.widen = lambda: None
    ep.plan_lanes = lambda count: {k: list(v) for k, v in lanes.items()}
    ep.msg_limit, ep.msg_used = limit, 0
    ep.process = []
    if process in ('approval', 'choose+approval'):
        if process == 'choose+approval':
            ep.process.append({'step': 'Tell the shopper which listing you chose for each item', 'when': 'choose', 'messages': 1, 'reply': True})
        ep.process.append({'step': 'Ask the shopper to approve the order before checkout', 'when': 'order', 'messages': 1, 'reply': True})
    ep.reserve, ep.held = 0, 0
    ep.keep_messages()
    events = []
    if arm == 'srcro':
        ep.reorder_lane = src_reorder_factory(ep)
    else:
        inner = ep.reorder_lane

        def watch(new, labels, number, used):
            hit = ep.answered_label(labels, new) if new else -1
            ahead = labels[hit + 1:] if hit >= 0 else labels[:0:-1]
            rest = [x for x in ep.lanes.get(number) or [] if x not in labels]
            misses = 0 if hit >= 0 else ep.lane_misses.get(number, 0) + 1
            if misses and misses % 2 == 0:
                src = rest + [x for _, _, x in sorted((abs(i - (len(ahead) - 1) / 2), i, x) for i, x in enumerate(ahead))]
            else:
                src = ahead + rest
            inner(new, labels, number, used)
            mine = list(ep.lanes[number])
            done = ep.lane_used.get(number, set())

            def live(seq):
                return [x for x in seq if m._words(x) not in done and not ep.told_about(number, x)]
            events.append({'item': number, 'labels': list(labels), 'hit': hit, 'misses': misses,
                           'full_diff': mine != src, 'live_diff': live(mine) != live(src),
                           'v12_live': live(mine), 'src_live': live(src), 'msg': len(shop.log),
                           'kind': shop.log[-1]['kind'] if shop.log else None})
        ep.reorder_lane = watch
    err = None
    try:
        ep.interview()
        if LATE:
            ep.late_question()
    except Exception as exc:
        err = f'{type(exc).__name__}: {exc}'[:200]
    return {'sched': [(e['n'], e['labels'], e['kind']) for e in shop.log], 'events': events, 'err': err,
            'mode': ep.ask_mode, 'revealed': sorted({(e['n'], l) for e in shop.log for l in e['said']})}


PATTERNS = {'pt@1': lambda i: [1], 'pt@2': lambda i: [2], 'pt@3': lambda i: [3], 'mixed': lambda i: [((i - 1) % 3) + 1],
            'two@1,3': lambda i: [1, 3], 'two@1,2': lambda i: [1, 2], 'three@1,2,4': lambda i: [1, 2, 4]}
DIALECTS = [('open', 'nopref'), ('pacing', 'nopref'), ('pacing', 'confused'), ('one', 'nopref'), ('one', 'confused'),
            ('all', 'nopref'), ('all', 'confused'), ('pacnew', 'nopref'), ('pacnew', 'confused')]


def main():
    names = [s[0] for s in SHELVES]
    c = Counter()
    rows = []
    for process in ('none', 'approval', 'choose+approval'):
        for n_items, limit in itertools.product((1, 2, 3, 4), (2, 3, 4)):
            for dialect, single in DIALECTS:
                if n_items == 1 and single == 'confused':
                    continue
                for pname, pat in PATTERNS.items():
                    a = one_run(n_items, limit, dialect, single, pat, process, 'v12')
                    b = one_run(n_items, limit, dialect, single, pat, process, 'srcro')
                    c['runs'] += 1
                    c['errors'] += bool(a['err'] or b['err'])
                    c['runs with a reorder call'] += bool(a['events'])
                    c['reorder calls'] += len(a['events'])
                    full = any(e['full_diff'] for e in a['events'])
                    live = any(e['live_diff'] for e in a['events'])
                    c['runs: full-list diff'] += full
                    c['runs: live-order diff'] += live
                    c['runs: full-list diff only (no live diff)'] += full and not live
                    sched_diff = a['sched'] != b['sched']
                    c['runs: schedule differs (v12 vs srcro arm)'] += sched_diff
                    set_diff = [set(x[1]) for x in a['sched']] != [set(x[1]) for x in b['sched']]
                    c['runs: question property sets differ'] += set_diff
                    c['runs: revealed points differ'] += a['revealed'] != b['revealed']
                    row = {'process': process, 'items': n_items, 'limit': limit, 'dialect': dialect, 'single': single,
                           'pattern': pname, 'full': full, 'live': live, 'sched_diff': sched_diff, 'set_diff': set_diff,
                           'v12': ' | '.join(f"{names[n - 1] if n else '?'}[{'+'.join(l)}]->{k}" for n, l, k in a['sched']),
                           'src': ' | '.join(f"{names[n - 1] if n else '?'}[{'+'.join(l)}]->{k}" for n, l, k in b['sched']),
                           'events': [e for e in a['events'] if e['full_diff']], 'err': a['err'] or b['err']}
                    rows.append(row)
    print(json.dumps(c, indent=1))
    dial = Counter((r['dialect'], r['single']) for r in rows if r['full'])
    print('full-list diff by dialect', dict(dial))
    print('live diff by dialect', dict(Counter((r['dialect'], r['single']) for r in rows if r['live'])))
    print('live diff by pattern', dict(Counter(r['pattern'] for r in rows if r['live'])))
    print('full-only by pattern', dict(Counter(r['pattern'] for r in rows if r['full'] and not r['live'])))
    for r in rows:
        if r['sched_diff']:
            print('\nSCHED DIFF', r['process'], r['items'], r['limit'], r['dialect'], r['single'], r['pattern'], 'set_diff', r['set_diff'])
            print('  v12  :', r['v12'])
            print('  srcro:', r['src'])
    for r in rows:
        if r['err']:
            print('ERR', r)
    out = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/f4-a2-residue/grid_rows' + ('_late' if LATE else '') + '.json'
    json.dump(rows, open(out, 'w'), indent=0)


if __name__ == '__main__':
    main()
