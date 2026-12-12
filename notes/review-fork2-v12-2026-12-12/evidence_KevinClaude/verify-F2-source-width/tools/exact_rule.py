"""Our own exact-rule oracle for the source's interviewer decisions (restated from reading control/agent_v8.py
list_now 7364-7368, next_ask 7412-7418, ask_next 7437-7461, settle 7463-7482; the source is NOT executed).

The fork_2 agent under test runs offline (finish.py's stubbed client: no model, no network). Before each ask_next
call we predict the source's (item, labels) from the agent's state (lanes, used, found, spent, plan order, mode,
wide flag, free messages); the width constants are the source's (2 / 3 last / 4 wide), not read from the agent; the
follow-up after a pacing reply is tracked by us from the pre-question state (first label of the paced question not yet
used, after the source's quiet-list clearing), not read from the agent's follow_up list.
Usage: python3 -I -B exact_rule.py AGENT_PATH OUT.json
"""
import itertools, json, re, runpy, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
LIB = runpy.run_path(str(HERE / 'checks' / 'finish.py'), run_name='lib')
PROPS = {
    'lamp': ('Lamps', ['style', 'finish', 'bulb type', 'height', 'shade material', 'switch type']),
    'rug': ('Rugs', ['pattern', 'pile height', 'shape', 'fiber', 'backing', 'color']),
    'kettle': ('Kettles', ['capacity', 'body material', 'power', 'colour', 'shutoff', 'base type']),
    'towel': ('Towels', ['weave', 'fabric', 'size', 'tone', 'weight', 'pack size']),
}
VALUES = ['alpha', 'bravo', 'charlie']
PACING = 'Kindly ask only one thing at a go; my mind is already juggling the practice roster.'
OPEN = 'No special demand on that matter, so carry on.'
CONFUSED = 'Sorry, I am not sure what you are asking me there - could you put it another way?'
QUESTION = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example .*)?\?$')
PATTERNS = {'none': lambda i: [], 'p1': lambda i: [1], 'p2': lambda i: [2], 'p3': lambda i: [3],
            'p1p3': lambda i: [1, 3], 'mixed': lambda i: [((i - 1) % 3) + 1]}


def parse(text):
    hit = QUESTION.match(text.strip())
    if not hit:
        return None, []
    return hit.group(2), [p.strip() for p in re.split(r',\s*|\s+or\s+', hit.group(1)) if p.strip()]


def run(m, client, width_store, n_items, limit, dialect, single, pattern):
    names = list(PROPS)[:n_items]
    listings = []
    for s, name in enumerate(names):
        shelf, keys = PROPS[name]
        for v in range(3):
            listings.append(LIB['listing'](f'p-{s}{v}0000', shelf, 900 + 100 * v, {k: f'{VALUES[v]} {k}' for k in keys[:width_store]}))
    items = [(name, PROPS[name][0], 1, []) for name in names]
    ep, store = LIB['episode'](m, client, listings=listings, items=items, budget=10000, steps=60)
    lanes = {i + 1: list(PROPS[name][1][:width_store]) for i, name in enumerate(names)}
    points = {i: {lanes[i][p - 1]: f'{VALUES[(p + i) % 3]} {lanes[i][p - 1]}' for p in PATTERNS[pattern](i) if p <= width_store}
              for i in lanes}
    said = {ep.item_said(n): n for n in lanes}
    log = []

    def reply(text):
        item, labels = parse(text)
        n = said.get(item, 0)
        pts = points.get(n, {})
        many = n_items > 1
        hits = [l for l in labels if l in pts]
        if not labels:
            cls, rev = ('confused' if many else 'open'), []
        elif dialect == 'open':
            cls, rev = 'open', []
        elif len(labels) >= 2 and dialect == 'pacing':
            cls, rev = 'pacing', []
        elif len(labels) >= 2 and dialect == 'all' and hits:
            cls, rev = 'reveal', hits
        elif hits:
            cls, rev = 'reveal', hits[:1]
        else:
            cls, rev = ('confused' if many and single == 'confused' else 'open'), []
        log.append({'n': n, 'labels': labels, 'cls': cls, 'rev': rev})
        if cls == 'reveal':
            return ' '.join(f'For the {item}, the {l} must be {pts[l]}.' for l in rev)
        return {'pacing': PACING, 'open': OPEN, 'confused': CONFUSED}[cls]

    original = store.respond

    def respond(body):
        action = body.get('action') or {}
        if action.get('name') == 'message_customer':
            text = str((action.get('args') or {}).get('text') or '')
            store.step += 1
            return {'observation': {'value': reply(text)}, 'finished': False, 'step': store.step}
        return original(body)
    client.handler = respond

    def hear(batch, models=None, sizes=None):
        last = log[-1] if log else None
        if not last:
            return {}
        if last['cls'] == 'pacing':
            return {'crowded': [1]}
        if last['cls'] == 'reveal':
            n = last['n']
            return {'needs': [{'item': n, 'need': f'{l}: {points[n][l]}', 'points': False} for l in last['rev']]}
        if last['cls'] == 'open':
            return {'needs': [], 'free': []}
        return {}
    ep.hear = hear
    ep.widen = lambda: None
    ep.plan_lanes = lambda count: {k: list(v) for k, v in lanes.items()}
    ep.msg_limit = limit
    ep.msg_used = 0
    W_ = m._words
    follow = []          # our model of the source's follow_up list
    bad = []
    asked = [0]
    real = ep.ask_next

    def checked(told, floor=6):
        follow[:] = [f for f in follow if not ep.told_about(f[0], f[1][0])]
        used_before = {n: set(s) for n, s in ep.lane_used.items()}
        quiet_before = [(n, list(ls)) for n, ls in ep.quiet_lists]
        if follow:
            want = (follow[0][0], list(follow[0][1]))
            follow.pop(0)
        else:
            listing = ep.ask_mode != 'single'
            free = ep.msgs_free()
            wide = bool(ep.wide_ok)
            width = (max(3, 4 if wide else 0) if free <= 1 else (4 if wide else 2)) if listing else 1
            first = {n: i for i, n in enumerate(ep.plan_order)}
            want = (0, [])
            for n in sorted(ep.lanes, key=lambda n: (ep.lane_found.get(n, 0) > 0, ep.lane_spent.get(n, 0), first.get(n, len(first) + n))):
                left = [l for l in ep.lanes[n] if W_(l) not in ep.lane_used.get(n, set()) and not ep.told_about(n, l)]
                if left:
                    want = (n, left[:width])
                    break
        before = len(log)
        batch = real(told, floor)
        got = (log[before]['n'], log[before]['labels']) if len(log) > before else (0, [])
        if len(log) > before:
            asked[0] += 1
            e = log[before]
            if len(e['labels']) >= 2 and e['cls'] == 'pacing':
                n = e['n']
                used = {k: set(v) for k, v in used_before.items()}
                for qn, qls in quiet_before:
                    used.setdefault(qn, set()).update(W_(l) for l in qls)
                follow[:] = [f for f in follow if W_(f[1][0]) not in used.get(f[0], set())]
                lab = next((l for l in e['labels'] if W_(l) not in used.get(n, set())), None)
                if lab is not None:
                    follow.insert(0, (n, [lab]))
        if got != want:
            bad.append({'want': [want[0], want[1]], 'got': [got[0], got[1]], 'q': len(log)})
        return batch
    ep.ask_next = checked
    error = None
    try:
        ep.interview()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'[:200]
    return {'store': width_store, 'items': n_items, 'limit': limit, 'dialect': dialect, 'single': single, 'pattern': pattern,
            'sent': len(log), 'asked_checked': asked[0], 'bad': bad, 'error': error,
            'sched': [(e['n'], e['labels'], e['cls']) for e in log]}


def main():
    m, client = LIB['load'](sys.argv[1])
    rows = []
    for width_store, n_items, limit in itertools.product((3, 6), (1, 2, 3, 4), (2, 3, 4)):
        for dialect in ('open', 'pacing', 'one', 'all'):
            for single in ('nopref', 'confused'):
                if n_items == 1 and single == 'confused':
                    continue
                for pattern in PATTERNS:
                    if dialect == 'open' and pattern != 'none':
                        continue
                    rows.append(run(m, client, width_store, n_items, limit, dialect, single, pattern))
    Path(sys.argv[2]).write_text(json.dumps(rows))
    q = sum(r['sent'] for r in rows)
    badq = sum(len(r['bad']) for r in rows)
    badruns = sum(1 for r in rows if r['bad'])
    errs = sum(1 for r in rows if r['error'])
    over = sum(1 for r in rows if r['sent'] > r['limit'])
    def part(f):
        rs = [r for r in rows if f(r)]
        return f"{sum(1 for r in rs if r['bad'])}/{len(rs)} runs, {sum(len(r['bad']) for r in rs)}/{sum(r['sent'] for r in rs)} q"
    print(f"{Path(sys.argv[1]).stem}: runs {len(rows)}, errors {errs}, over-limit {over}, mismatched questions {badq}/{q}, runs with a mismatch {badruns}"
          f" | one-item: {part(lambda r: r['items'] == 1)} | several: {part(lambda r: r['items'] > 1)}"
          f" | 3-prop store: {part(lambda r: r['store'] == 3)} | 6-prop store: {part(lambda r: r['store'] == 6)}")


if __name__ == '__main__':
    main()
