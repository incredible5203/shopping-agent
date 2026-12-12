"""Own toy: fork_2 v8 vs v12 interviewer, model stubbed, offline. The shopper paces a stacked question (2+ labels)
at message index i with probability H[i] (common random numbers across agents); otherwise the first listed point
among the labels is answered ('one'), else confused (several-item, single='confused') or no preference.
Usage: python3 -I -B hazard_sim.py AGENT OUT.json"""
import json, sys, random, re, itertools, runpy
from pathlib import Path
LIB = runpy.run_path(str(Path(__file__).resolve().parent / 'finish_lib.py'), run_name='lib')
SHELVES = [
    ('lamp', 'Lamps', ['style', 'finish', 'bulb type', 'height', 'shade material', 'switch type']),
    ('rug', 'Rugs', ['pattern', 'pile height', 'shape', 'fiber', 'backing', 'color']),
    ('kettle', 'Kettles', ['capacity', 'body material', 'power', 'colour', 'shutoff', 'base type']),
    ('towel', 'Towels', ['weave', 'fabric', 'size', 'tone', 'weight', 'pack size']),
]
VALUES = ['alpha', 'bravo', 'charlie']
Q = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example .*)?\?$')
PATTERNS = {'pt@1': lambda i: [1], 'pt@2': lambda i: [2], 'pt@3': lambda i: [3], 'mixed': lambda i: [((i - 1) % 3) + 1],
            'two@1,3': lambda i: [1, 3], 'two@1,2': lambda i: [1, 2], 'three@1,2,4': lambda i: [1, 2, 4]}
HAZARDS = {'h0': (0, 0, 0, 0), 'r50': (0.17, 0.06, 0.03, 0.03), 'r51': (0.21, 0.14, 0.0, 0.0), 'r49': (0.27, 0.31, 0.09, 0.09),
           'c10': (.1,) * 4, 'c20': (.2,) * 4, 'c30': (.3,) * 4, 'c40': (.4,) * 4, 'c50': (.5,) * 4, 'c70': (.7,) * 4, 'c100': (1.,) * 4}

def parse(text):
    hit = Q.match(text.strip())
    if not hit: return None, []
    return hit.group(2), [p.strip() for p in re.split(r',\s*|\s+or\s+', hit.group(1)) if p.strip()]

def run(m, client, n_items, limit, single, pattern, hz, seed):
    shelves = SHELVES[:n_items]
    listings = [LIB['listing'](f'p-{s}{v}0000', shelf, 900 + 100 * v, {k: f'{VALUES[v]} {k}' for k in keys})
                for s, (name, shelf, keys) in enumerate(shelves) for v in range(3)]
    items = [(name, shelf, 1, []) for name, shelf, _ in shelves]
    ep, store = LIB['episode'](m, client, listings=listings, items=items, budget=10000, steps=60)
    lanes = {i + 1: list(keys) for i, (_, _, keys) in enumerate(shelves)}
    points = {i: {lanes[i][p - 1]: f'{VALUES[(p + i) % 3]} {lanes[i][p - 1]}' for p in pattern(i)} for i in range(1, n_items + 1)}
    names = [s[0] for s in shelves]
    log, revealed, last = [], set(), {}
    original = store.respond
    def respond(body):
        action = body.get('action') or {}
        if action.get('name') != 'message_customer':
            return original(body)
        text = str((action.get('args') or {}).get('text') or '')
        item, labels = parse(text)
        number = names.index(item) + 1 if item in names else 0
        pts = points.get(number, {})
        idx = len(log)
        draw = random.Random(f'{seed}|{n_items}|{limit}|{single}|{idx}').random()
        if not labels:
            cls, said = 'confused', None
        elif len(labels) >= 2 and draw < hz[min(idx, 3)]:
            cls, said = 'pacing', None
        else:
            said = next((l for l in labels if l in pts), None)
            cls = 'reveal' if said else ('confused' if single == 'confused' else 'nopref')
        if cls == 'reveal':
            revealed.add((number, said)); answer = f'For the {item}, the {said} must be {pts[said]}.'
        else:
            answer = {'pacing': 'Kindly ask only one thing at a go.', 'nopref': 'No special demand on that, carry on.',
                      'confused': 'Sorry, I am not sure what you are asking me there.'}[cls]
        log.append((number, tuple(labels), cls))
        last.update(cls=cls, number=number, labels=labels, said=said)
        store.step += 1
        return {'observation': {'value': answer}, 'finished': False, 'step': store.step}
    client.handler = respond
    def hear(batch, models=None, sizes=None):
        cls = last.get('cls')
        if cls == 'pacing': return {'crowded': [1]}
        if cls == 'reveal':
            n, s = last['number'], last['said']
            return {'needs': [{'item': n, 'need': f'{s}: {points[n][s]}', 'points': False}]}
        if cls == 'nopref':
            return {'free': [{'item': last.get('number') or 1, 'property': l} for l in last.get('labels') or []]}
        return {}
    ep.hear = hear
    ep.widen = lambda: None
    ep.plan_lanes = lambda count: {k: list(v) for k, v in lanes.items()}
    ep.msg_limit, ep.msg_used, ep.process = limit, 0, []
    ep.reserve, ep.held = 0, 0
    ep.keep_messages()
    err = None
    try:
        ep.interview(); ep.late_question()
    except Exception as exc:
        err = f'{type(exc).__name__}: {exc}'[:160]
    return {'rev': len(revealed), 'pts': sum(len(v) for v in points.values()), 'sent': len(log),
            'paced': any(c == 'pacing' for _, _, c in log), 'log': log, 'err': err}

def main():
    agent, out = sys.argv[1], sys.argv[2]
    seeds = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    m, client = LIB['load'](agent)
    res = {}
    for hname, hz in HAZARDS.items():
        rows = []
        for seed in range(seeds if hname != 'h0' else 1):
            for n_items, limit, single, (pn, pat) in itertools.product((2, 3, 4), (2, 3, 4), ('nopref', 'confused'), PATTERNS.items()):
                r = run(m, client, n_items, limit, single, pat, hz, seed)
                r.update(items=n_items, limit=limit, single=single, pattern=pn, seed=seed)
                rows.append(r)
        res[hname] = rows
        print(hname, 'runs', len(rows), 'rev', sum(r['rev'] for r in rows), 'pts', sum(r['pts'] for r in rows),
              'paced runs', sum(r['paced'] for r in rows), 'errors', sum(bool(r['err']) for r in rows), 'over', sum(r['sent'] > r['limit'] for r in rows), flush=True)
    Path(out).write_text(json.dumps(res))

if __name__ == '__main__':
    main()
