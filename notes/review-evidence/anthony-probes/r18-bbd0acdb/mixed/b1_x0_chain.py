"""B1: X0 v21 next-blocker chain. Recorded real responses are TRANSFORMED IN THE REPLAY LAYER (the engine is never
edited) with cumulative minimal normalisations; once a real plan is accepted, later calls that the recording does not
cover are answered by the honest r16 scripted responder (tests/r16_mixed_live_responders.x0).
Continuation modes: sticky = scripted planner patches omit request-interpretation keys, so the REAL model's accepted
interpretation stays committed; replace = the scripted honest patch replaces it (control).
Usage: b1_x0_chain.py [level ...]"""
import collections, copy, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common18 as C


def n_steps(d, naive=False):
    out = []
    for i, p in enumerate(d.get('procedures') or []):
        if isinstance(p, dict):
            s = p.get('steps', 1)
            if isinstance(s, bool) or not isinstance(s, int) or s < 1:
                if naive:
                    m = re.search(r'\d+', json.dumps(s))
                    new = max(1, int(m.group())) if m else 1
                else:
                    new = 1
                p['steps'] = new
                out.append(f'procedures[{i}].steps {json.dumps(s)[:40]}->{new}')
    return out


def n_questions(d):
    out = []
    for i, p in enumerate(d.get('procedures') or []):
        if isinstance(p, dict) and p.get('questions') == []:
            p['questions'] = 0
            out.append(f'procedures[{i}].questions []->0')
    return out


def n_contains(d):
    out = []
    for i, r in enumerate(d.get('requirements') or []):
        if isinstance(r, dict) and r.get('op') == 'contains' and r.get('field') != '@title':
            r['op'] = 'eq'
            out.append(f"requirements[{i}] {r.get('field')} contains->eq")
    return out


LEVELS = {
    'L0': [],
    'L1': ['steps'],
    'L1naive': ['steps_naive'],
    'L2': ['steps', 'questions'],
    'L3': ['steps', 'questions', 'contains'],
    'L3naive': ['steps_naive', 'questions', 'contains'],
    'L3len': ['steps', 'questions', 'contains', 'accept_length'],
    'L3diag': ['steps', 'questions', 'contains', 'drop_limit_procs'],   # DIAGNOSTIC ONLY, not a benign normalisation
    'CTRL': [],   # matched control: no recorded response, fully honest scripted (r16 responder) from call 1
}


def make_transform(names):
    def transform(rec, body, payload):
        if payload.get('tools'):
            return body, None
        notes = []
        if 'accept_length' in names and body['choices'][0].get('finish_reason') == 'length':
            body['choices'][0]['finish_reason'] = 'stop'
            notes.append('finish length->stop (healed JSON accepted)')
        try:
            d = C.decode(C.content_of(body))
        except (ValueError, TypeError):
            return body, (notes or None)
        before = json.dumps(d, sort_keys=True)
        if 'steps' in names:
            notes += n_steps(d)
        if 'steps_naive' in names:
            notes += n_steps(d, naive=True)
        if 'questions' in names:
            notes += n_questions(d)
        if 'contains' in names:
            notes += n_contains(d)
        if 'drop_limit_procs' in names and d.get('procedures'):
            notes.append('DIAG dropped %d procedures' % len(d['procedures']))
            d['procedures'] = []
        if json.dumps(d, sort_keys=True) != before:
            body = C.with_content(body, json.dumps(d, ensure_ascii=False))
        return body, (notes or None)
    return transform


def accepted(payload):
    if payload.get('tools'):
        return True
    try:
        snap = json.loads(payload['messages'][-1]['content'])
    except (ValueError, KeyError, IndexError, TypeError):
        return False
    prev = snap.get('previous_plan') or {}
    return bool(isinstance(prev, dict) and prev.get('requirements'))


class GatedFallback:
    """Scripted responder only after a real plan has been accepted; otherwise a network error (pure replay)."""

    def __init__(self, world, mode, open_=False):
        self.ok = open_
        self.inner = C.x0_fallback(world, sticky=lambda: mode.startswith('sticky'),
                                   allow=('item_intents',) if mode == 'sticky+intents' else ())

    def __call__(self, payload, proxy):
        if not self.ok and accepted(payload):
            self.ok = True
        if not self.ok:
            return C.r16.NetworkTimeout()
        return self.inner(payload, proxy)


def snap_of(payload):
    try:
        return json.loads(payload['messages'][-1]['content'])
    except (ValueError, KeyError, IndexError, TypeError):
        return {}


def one(level, task, mode, show_calls=True):
    rows = [] if level == 'CTRL' else C.recorded('X0', task)
    tr = make_transform(LEVELS[level])
    if level == 'CTRL':
        mode = 'replace'
    res = C.run(C.X0, task, lambda w: C.Hybrid(w, rows, transform=tr, fallback=GatedFallback(w, mode, open_=level == 'CTRL')))
    per = C.first_exc_per_call(res, limit=2)
    print('=' * 10, 'X0', level, LEVELS[level], C.GNAME[task], 'continuation=' + mode)
    if show_calls:
        for e in res.proxy.log:
            sc = ''
            if e['src'] == 'scripted':
                m = e.get('scripted_content') or {}
                if isinstance(m, dict) and m.get('tool_calls'):
                    sc = ' -> ' + ','.join(c['function']['name'] for c in m['tool_calls'])
                elif isinstance(m, dict) and isinstance(m.get('content'), str):
                    try:
                        dd = json.loads(m['content'])
                        sc = ' -> patch keys=%d work=%s evq=%s' % (len(dd), [w.get('tool_name') for w in dd.get('work', [])], bool(dd.get('evidence_questions')))
                    except ValueError:
                        sc = ' -> text: ' + m['content'][:60]
            print(f"  call {e['i']:>2} {e['model']:<16} {e['shape']:<5} src={e['src']:<12} finish={e.get('finish')}"
                  + (f" T={e['transform']}" if e.get('transform') else '') + (f" div<{e['diverged_from']}>" if e.get('diverged_from') else '') + sc)
            for fn, ln, msg in per.get(e['i'], []):
                print(f'       {fn}:{ln} | {msg[:190]}')
    ws = C.world_summary(res.world)
    ep = C.episode_outcome(res.events)
    kinds = collections.Counter(e['src'].split('#')[0] for e in res.proxy.log)
    print('  calls:', len(res.proxy.log), dict(kinds), '| world calls:', ws['world_calls'], ws['calls'])
    print('  messages sent:', [str(m)[:150] for m in ws['messages']])
    print('  orders:', ws['orders'], '| declines:', [str(d)[:120] for d in ws['declines']], '| end:', ws['end'])
    print('  verdict:', res.verdict.category if res.verdict else None, (res.verdict.details[:3] if res.verdict else None))
    print('  episode event:', {k: v for k, v in (ep or {}).items() if k not in ('family',)})
    last = next((snap_of(e['payload']) for e in reversed(res.proxy.log) if e['shape'] == 'json'), {})
    if last:
        print('  last planner snapshot: phase=%s steps_left=%s reserve=%s' % (last.get('phase'), last.get('steps_left'), json.dumps(last.get('reserve'))[:200]))
        print('    guard_feedback:', json.dumps(last.get('guard_feedback'))[:900])
        req = last.get('requirements') or (last.get('previous_plan') or {}).get('requirements')
        print('    requirements:', json.dumps(req)[:700])
        print('    procedures(prev plan):', json.dumps((last.get('previous_plan') or {}).get('procedures'))[:400])
    if res.error or res.hung:
        print('  ERROR', res.error, 'hung', res.hung)
    return res


if __name__ == '__main__':
    levels = sys.argv[1:] or list(LEVELS)
    for level in levels:
        for task in C.GOALS:
            for mode in (('replace',) if level == 'CTRL' else ('sticky', 'sticky+intents')):
                one(level, task, mode)
