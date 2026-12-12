"""Offline driver: runs the fork_2 agent's own interviewer (interview() and ask_late()) over a small in-process
store with scripted shoppers; no model (hear() is replaced by a rule), no network.

Usage: python3 -I dyn_run.py AGENT_PATH MODE OUT_JSON
MODE: plain | trap   (trap replaces self.lane_asked with an object that logs every access, and logs every
load of the attribute 'lane_asked' on the episode object)
"""
import json
import re
import runpy
import sys
import traceback

FINISH = '/work/_tensor/oro/private/oro/forks/fork_2/checks/finish.py'
agent_path, mode, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
lib = runpy.run_path(FINISH, run_name='lib')
m, client = lib['load'](agent_path)

SHELVES = {
    'Cardigans': {'color': ['blue', 'brown', 'grey'], 'material': ['wool', 'cotton', 'acrylic'], 'fit': ['regular', 'loose', 'slim'], 'size': ['small', 'medium', 'large']},
    'Hoodies': {'color': ['black', 'red', 'grey'], 'material': ['cotton', 'fleece', 'polyester'], 'closure': ['zip', 'pullover', 'button'], 'pocket': ['kangaroo', 'side', 'none']},
    'Scarves': {'color': ['red', 'green', 'navy'], 'material': ['silk', 'wool', 'cashmere'], 'length': ['long', 'short', 'medium'], 'pattern': ['plain', 'striped', 'checked']},
    'Beanies': {'color': ['black', 'white', 'grey'], 'material': ['wool', 'acrylic', 'cotton'], 'style': ['cuffed', 'slouchy', 'fitted'], 'lining': ['fleece', 'none', 'satin']},
}
PACING = 'Kindly ask only one thing at a go; my mind is already juggling the practice roster.'
OPEN = 'No special demand on that matter, so carry on.'

ACCESS_LOG = []

if mode == 'trap':
    class Trap:
        def __init__(self):
            object.__setattr__(self, '_d', {})

        def _note(self, what):
            f = sys._getframe(2)
            ACCESS_LOG.append((what, f.f_code.co_name, f.f_lineno))

        def __getattribute__(self, name):
            if name in ('_d', '_note', '__class__'):
                return object.__getattribute__(self, name)
            object.__getattribute__(self, '_note')('attr:' + name)
            return getattr(object.__getattribute__(self, '_d'), name)

        def __getitem__(self, k):
            self._note('getitem'); return self._d[k]

        def __setitem__(self, k, v):
            self._note('setitem'); self._d[k] = v

        def __contains__(self, k):
            self._note('contains'); return k in self._d

        def __iter__(self):
            self._note('iter'); return iter(self._d)

        def __len__(self):
            self._note('len'); return len(self._d)

        def __bool__(self):
            self._note('bool'); return bool(self._d)

        def __eq__(self, other):
            self._note('eq'); return self._d == other

        def __hash__(self):
            self._note('hash'); return id(self)

        def __repr__(self):
            self._note('repr'); return repr(self._d)

        def __str__(self):
            self._note('str'); return str(self._d)

        def __reduce_ex__(self, p):
            self._note('reduce'); return object.__reduce_ex__(self, p)

    orig_state = m.Interview._state

    def trapped_state(self):
        orig_state(self)
        self.__dict__['lane_asked'] = Trap()
    m.Interview._state = trapped_state

    base_loom = m.Loom

    class WatchedLoom(base_loom):
        def __getattribute__(self, name):
            if name == 'lane_asked':
                f = sys._getframe(1)
                ACCESS_LOG.append(('episode-load:lane_asked', f.f_code.co_name, f.f_lineno))
            return base_loom.__getattribute__(self, name)
    m.Loom = WatchedLoom


def canon(x):
    if isinstance(x, float):
        return 'FLOAT'
    if isinstance(x, dict):
        return {str(k): canon(v) for k, v in sorted(x.items(), key=lambda kv: str(kv[0]))}
    if isinstance(x, (list, tuple)):
        return [canon(v) for v in x]
    if isinstance(x, set):
        return sorted(canon(v) for v in x)
    return x


def props_in(text, shelf):
    low = text.lower()
    return [p for p in SHELVES[shelf] if p in low]


def run_case(count, messages, behaviour, late):
    shelves = list(SHELVES)[:count]
    listings = []
    for s, shelf in enumerate(shelves):
        values = SHELVES[shelf]
        for n in range(3):
            listings.append(lib['listing'](f'p-{s}{n}0000', shelf, 900 + 100 * n, {k: v[n] for k, v in values.items()}))
    items = [(shelf.lower().rstrip('s'), shelf, 1, []) for shelf in shelves]
    ep, store = lib['episode'](m, client, listings=listings, items=items, budget=10000, steps=60)
    sent = []
    actions = []
    original = store.respond
    state = {'n': 0, 'last': None}

    def asked_in(text):
        found = []
        head = text.split(' would you like')[0].lower()
        for i, shelf in enumerate(shelves, 1):
            said = ep.item_said(i)
            if f'for the {said}' in text:
                hits = [(head.find(p), p) for p in SHELVES[shelf] if re.search(r'\b' + p + r'\b', head)]
                found.append((i, shelf, [p for _, p in sorted(hits)]))
        return found

    def respond(body):
        action = body.get('action') or {}
        actions.append([action.get('name'), action.get('args')])
        if action.get('name') == 'message_customer':
            text = str((action.get('args') or {}).get('text') or '')
            state['n'] += 1
            asked = asked_in(text)
            k = state['n']
            b = behaviour
            if b == 'alt':
                b = 'pacing' if k % 2 == 1 else 'two'
            if '>' in b:
                b = b.split('>')[0] if k == 1 else b.split('>')[1]
            props = [p for _, _, ps in asked for p in ps]
            several = len(props) > 1
            heard = {'needs': [], 'free': []}
            if b == 'pacing':
                reply = PACING if several else OPEN
                if several:
                    heard = {'crowded': [1]}
            elif b == 'silent':
                reply = OPEN
                heard = {}
            elif b in ('other', 'crowdother'):
                needs = []
                for number, shelf, ps in asked:
                    unasked = [p for p in SHELVES[shelf] if p not in ps]
                    needs += [{'item': number, 'need': f'{p}: {SHELVES[shelf][p][k % 3]}', 'points': False} for p in unasked[:1]]
                reply = (PACING + ' ' if b == 'crowdother' else '') + ('; '.join(n['need'] for n in needs) or OPEN)
                heard = {'needs': needs, 'free': []}
                if b == 'crowdother':
                    heard['crowded'] = [1]
            elif b in ('first', 'second', 'two', 'free', 'last'):
                needs, free = [], []
                for number, shelf, ps in asked:
                    if not ps:
                        continue
                    if b == 'first':
                        pick = ps[:1]
                    elif b == 'second':
                        pick = ps[1:2] if len(ps) > 1 else ps[:1]
                    elif b == 'last':
                        pick = ps[-1:]
                    elif b == 'two':
                        pick = ps[:2]
                        free += [{'item': number, 'property': p} for p in ps[2:3]]
                    else:
                        pick = []
                        free += [{'item': number, 'property': p} for p in ps]
                    needs += [{'item': number, 'need': f'{p}: {SHELVES[shelf][p][(k + j) % 3]}', 'points': False} for j, p in enumerate(pick)]
                reply = '; '.join(n['need'] for n in needs) or ("I don't mind about " + ', '.join(f['property'] for f in free) if free else OPEN)
                heard = {'needs': needs, 'free': free}
            else:
                raise ValueError(b)
            state['last'] = heard
            sent.append([text, reply])
            store.step += 1
            return {'observation': {'value': reply}, 'finished': False, 'step': store.step}
        return original(body)
    client.handler = respond

    def hear(batch, models=None, sizes=None):
        h = state['last'] or {}
        return json.loads(json.dumps(h))
    ep.hear = hear
    ep.msg_limit = messages + (1 if late else 0)
    ep.msg_used = 0
    out = {'case': [count, messages, behaviour, late]}
    try:
        out['interview'] = ep.interview()
        out['error'] = None
    except Exception as exc:
        out['error'] = f'{type(exc).__name__}: {exc}'[:300]
        out['tb'] = traceback.format_exc()[-800:]
    if late and out['error'] is None:
        try:
            ep.late_asked = False
            out['late'] = ep.ask_late()
        except Exception as exc:
            out['late_error'] = f'{type(exc).__name__}: {exc}'[:300]
    out['sent'] = sent
    out['actions'] = actions
    out['trace'] = [canon(t) for t in ep.trace]
    out['state'] = canon({'lanes': ep.lanes, 'lane_used': ep.lane_used, 'lane_found': ep.lane_found, 'lane_spent': ep.lane_spent,
                          'lane_rank': ep.lane_rank, 'lane_misses': ep.lane_misses, 'follow_up': ep.follow_up, 'ask_mode': ep.ask_mode,
                          'wide_ok': ep.wide_ok, 'quiet_lists': ep.quiet_lists, 'one_product': ep.one_product,
                          'told': [it.told for it in ep.items], 'free': [it.free for it in ep.items], 'msg_used': ep.msg_used,
                          'list_asks': ep.list_asks, 'late_asked': ep.late_asked})
    if mode == 'trap':
        la = ep.__dict__.get('lane_asked')
        out['lane_asked_content'] = canon(object.__getattribute__(la, '_d')) if la is not None else None
    return out


results = []
for count in (1, 2, 3, 4):
    for messages in (1, 2, 3, 4, 6):
        for behaviour in ('pacing', 'silent', 'first', 'second', 'two', 'free', 'last', 'alt', 'other', 'crowdother',
                          'two>silent', 'two>other', 'two>crowdother', 'two>free', 'two>last', 'two>second', 'second>silent', 'last>two'):
            for late in (False, True):
                ACCESS_LOG.clear()
                r = run_case(count, messages, behaviour, late)
                if mode == 'trap':
                    r['access_log'] = list(ACCESS_LOG)
                results.append(r)
json.dump(results, open(out_path, 'w'), indent=0, default=str)
print('cases', len(results), 'errors', sum(1 for r in results if r.get('error')), 'late_errors', sum(1 for r in results if r.get('late_error')))
