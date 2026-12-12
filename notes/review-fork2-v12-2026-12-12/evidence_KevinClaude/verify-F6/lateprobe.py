"""Own offline probe (verify-F6): interview + late_question for fork_2 v8 / v12 and two v12 mutants.
Model calls are refused by the repo's offline loader (forks/fork_2/checks/finish.py `load`, 503 for every model route).
Only plan_lanes, widen and hear are replaced; everything else is the agent's own code.
The source and the control copy are never executed.
"""
import itertools, json, re, runpy, sys, types
R = '/work/_tensor/oro/private/oro/'
LIB = runpy.run_path(R + 'forks/fork_2/checks/finish.py', run_name='verify_f6_lib')
AGENTS = {'v8': R + 'forks/fork_2/agent_v8.py', 'v12': R + 'forks/fork_2/agent_v12.py'}

GOODS = [('chair', 'Chairs', ['frame', 'seat fabric', 'colour', 'width', 'leg finish', 'arm style']),
         ('mirror', 'Mirrors', ['shape', 'frame tone', 'mount', 'glass type', 'diameter', 'edge']),
         ('blender', 'Blenders', ['wattage', 'jar material', 'speeds', 'blade type', 'body colour', 'capacity']),
         ('pillow', 'Pillows', ['fill', 'cover', 'firmness', 'size', 'shell weave', 'loft'])]
ASK = re.compile(r'^What (.+?) would you like for the (.+?)(?:, for example .*)?\?$')
SAY = {'pacing': 'Please, just one question at a time, I get lost otherwise.',
       'nopref': 'Nothing particular on that, anything goes.',
       'confused': 'Sorry, could you rephrase that? I did not follow.'}


class Buyer:
    def __init__(self, names, wants, dialect, single):
        self.names, self.wants, self.dialect, self.single = names, wants, dialect, single
        self.log = []

    def answer(self, text):
        hit = ASK.match(text.strip())
        item = hit.group(2) if hit else ''
        labels = [p.strip() for p in re.split(r',\s*|\s+or\s+', hit.group(1))] if hit else []
        n = self.names.index(item) + 1 if item in self.names else 0
        want = self.wants.get(n, {})
        many = len(self.names) > 1
        pts = [l for l in labels if l in want]
        if not labels:
            kind, said = 'confused', []
        elif self.dialect == 'open':
            kind, said = 'nopref', []
        elif len(labels) >= 2 and self.dialect == 'pacing':
            kind, said = 'pacing', []
        elif len(labels) >= 2 and self.dialect == 'all' and pts:
            kind, said = 'reveal', pts
        elif pts:
            kind, said = 'reveal', pts[:1]
        else:
            kind, said = ('confused' if many and self.single == 'confused' else 'nopref'), []
        reply = ' '.join(f'The {item} needs {l} {want[l]}.' for l in said) if said else SAY[kind]
        self.log.append({'n': n, 'labels': labels, 'kind': kind, 'said': said})
        return reply


def run(m, client, nitems, limit, dialect, single, pattern, process, mutant=None, donor=None):
    goods = GOODS[:nitems]
    listings = [LIB['listing'](f'q-{i}{v}', shelf, 500 + 50 * v, {k: f'v{v} {k}' for k in keys}) for i, (_, shelf, keys) in enumerate(goods) for v in range(3)]
    ep, store = LIB['episode'](m, client, listings=listings, items=[(n, s, 1, []) for n, s, _ in goods], budget=99999, steps=60)
    lanes = {i + 1: list(keys) for i, (_, _, keys) in enumerate(goods)}
    wants = {i: {lanes[i][p]: f'w{(p + i) % 3}' for p in pattern(i)} for i in lanes}
    buyer = Buyer([n for n, _, _ in goods], wants, dialect, single)
    base = store.respond

    def respond(body):
        a = body.get('action') or {}
        if a.get('name') == 'message_customer':
            store.step += 1
            return {'observation': {'value': buyer.answer(str((a.get('args') or {}).get('text') or ''))}, 'finished': False, 'step': store.step}
        return base(body)
    client.handler = respond

    def hear(batch, models=None, sizes=None):
        last = buyer.log[-1] if buyer.log else None
        if not last:
            return {}
        if last['kind'] == 'pacing':
            return {'crowded': [1]}
        if last['kind'] == 'reveal':
            return {'needs': [{'item': last['n'], 'need': f"{l}: {wants[last['n']][l]}", 'points': False} for l in last['said']]}
        if last['kind'] == 'nopref':
            return {'free': [{'item': last['n'] or 1, 'property': l} for l in last['labels']]}
        return {}
    ep.hear = hear
    ep.widen = lambda: None
    ep.plan_lanes = lambda count: {k: list(v) for k, v in lanes.items()}
    ep.msg_limit, ep.msg_used = limit, 0
    steps = {'approval': [('order', 1)], 'choose+approval': [('choose', 1), ('order', 1)], 'approval2': [('order', 2)]}[process]
    ep.process = [{'step': f'{w} step', 'when': w, 'messages': k, 'reply': True} for w, k in steps]
    ep.keep_messages()
    if mutant:  # bind v8 methods onto a v12 episode
        for name in ('uncovered', 'coverage_short'):
            setattr(ep, name, types.MethodType(getattr(donor.Loom, name), ep))
        for name in mutant:
            setattr(ep, name, types.MethodType(getattr(donor.Loom, name), ep))
    reserve, held0, free0 = ep.reserve, ep.held, ep.msgs_free()
    ep.interview()
    n_interview = len(buyer.log)
    follow_left = [(f[0], list(f[1])) for f in ep.follow_up if not ep.told_about(f[0], f[1][0])]
    used_at_end = {n: sorted(v) for n, v in ep.lane_used.items()}
    spent_at_end = dict(ep.lane_spent)
    late_item_pred = ep.late_item() if held0 else None
    out = ep.late_question()
    late_msgs = buyer.log[n_interview:]
    kinds = [t['kind'] for t in ep.trace if t.get('kind') in ('held_kept', 'late_ask', 'held_unspent', 'lists_off', 'wide_on', 'spare_kept')]
    asked_items = {e['n'] for e in buyer.log[:n_interview]}
    return {'agent': None, 'process': process, 'items': nitems, 'limit': limit, 'dialect': dialect, 'single': single,
            'reserve': reserve, 'held0': held0, 'free0': free0, 'interview': [(e['n'], len(e['labels']), e['kind']) for e in buyer.log[:n_interview]],
            'late': [(e['n'], len(e['labels']), e['kind'], e['n'] in asked_items) for e in late_msgs],
            'decision': 'late_ask' if 'late_ask' in kinds else ('held_kept' if 'held_kept' in kinds else ('held_unspent' if 'held_unspent' in kinds else 'none')),
            'late_item_pred': late_item_pred, 'follow_left': follow_left, 'used_at_end': used_at_end, 'spent_at_end': spent_at_end,
            'msg_used': ep.msg_used, 'left_for_gate': limit - ep.msg_used, 'reserve_ok': limit - ep.msg_used >= reserve,
            'over': ep.msg_used > limit, 'unasked_items': sorted(set(range(1, nitems + 1)) - {e['n'] for e in buyer.log}),
            'kinds': kinds, 'mode': ep.ask_mode, 'wide': ep.wide_ok}


PATTERNS = {'p0': lambda i: [0], 'p1': lambda i: [1], 'p2': lambda i: [2], 'rot': lambda i: [(i - 1) % 3], 'p0p2': lambda i: [0, 2], 'p0p1': lambda i: [0, 1], 'none': lambda i: []}
DIALECTS = [('open', 'nopref'), ('pacing', 'nopref'), ('pacing', 'confused'), ('one', 'nopref'), ('one', 'confused'), ('all', 'nopref'), ('all', 'confused')]


def main():
    which = sys.argv[1]
    outpath = sys.argv[2]
    limits = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else [4, 5, 6]
    if which in AGENTS:
        m, client = LIB['load'](AGENTS[which]); donor, mutant = None, None
    else:
        m, client = LIB['load'](AGENTS['v12'])
        donor, _ = LIB['load'](AGENTS['v8'])
        mutant = {'v12+LN': ['list_now'], 'v12+AN': ['ask_next']}[which]
    rows = []
    for process in ('approval', 'choose+approval', 'approval2'):
        for nitems, limit in itertools.product((1, 2, 3, 4), limits):
            for dialect, single in DIALECTS:
                if nitems == 1 and single == 'confused':
                    continue
                for pname, pat in PATTERNS.items():
                    r = run(m, client, nitems, limit, dialect, single, pat, process, mutant, donor)
                    r['agent'], r['pattern'] = which, pname
                    rows.append(r)
    json.dump(rows, open(outpath, 'w'))
    print(which, 'runs', len(rows), 'over', sum(r['over'] for r in rows), 'reserve broken', sum(not r['reserve_ok'] for r in rows))


if __name__ == '__main__':
    main()
