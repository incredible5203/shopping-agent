"""B3: X1 v20 next-blocker chain. Recorded real responses are transformed IN THE REPLAY LAYER with cumulative
normalisations; once real goals are installed (the request snapshot shows goals), later calls are answered by the
honest r16 X1 responder (interfaces added, item '1' remapped to the installed real item). The engine is not edited.
Usage: b3_x1_chain.py [level ...]"""
import collections, copy, json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common18 as C

OPS = {'==': 'eq', '=': 'eq', 'equals': 'eq', 'equal': 'eq', '!=': 'ne', '<=': 'le', 'lte': 'le', '>=': 'ge', 'gte': 'ge',
       '<': 'lt', '>': 'gt', 'in': 'one_of'}


def m_objnull(d):
    g = d.get('goals')
    if isinstance(g, dict) and 'objective' in g and g['objective'] is None:
        del g['objective']
        return ['goals.objective null->absent']
    return []


def m_ops(d):
    out = []
    g = d.get('goals')
    if isinstance(g, dict) and isinstance(g.get('tests'), dict):
        for k, t in g['tests'].items():
            if isinstance(t, dict) and t.get('op') in OPS:
                out.append(f"tests.{k}.op {t['op']}->{OPS[t['op']]}")
                t['op'] = OPS[t['op']]
    return out


def m_objective(d):
    g = d.get('goals')
    if not isinstance(g, dict) or not isinstance(g.get('objective'), dict):
        return []
    o = g['objective']
    text = json.dumps(o).lower()
    items = g.get('items') or {}
    single = len(items) == 1 and all(isinstance(r, dict) and r.get('quantity') == 1 for r in items.values())
    if o.get('kind') in {'none', 'payable_total', 'lexicographic', 'pareto'}:
        return []
    if single and re.search(r'minimi[sz]e|cheapest', text) and re.search(r'price|cheapest', text):
        g['objective'] = {'kind': 'payable_total', 'quote': o.get('quote')}
        return ['objective %s->payable_total' % json.dumps(o)[:60]]
    if not o or re.search(r'satisf|find_matching|none', text):
        g['objective'] = {'kind': 'none'}
        return ['objective %s->none' % json.dumps(o)[:60]]
    return []


def m_source(d, query):
    g = d.get('goals')
    if isinstance(g, dict) and g.get('budget_source') in ('shopper', 'request', 'user') and isinstance(g.get('budget_quote'), str) and g['budget_quote'] in query:
        old = g['budget_source']
        g['budget_source'] = 'query'
        return [f'budget_source {old}->query (quote verbatim in request)']
    return []


def m_objstring(d, query):
    g = d.get('goals')
    if isinstance(g, dict) and isinstance(g.get('objective'), str):
        o = g['objective']
        g['objective'] = {'kind': 'payable_total', 'quote': o} if ('cheapest' in o and o.rstrip('.') in query) else {'kind': 'unparsed', 'quote': o}
        return ['objective string->%s' % g['objective']['kind']]
    return []


def m_limitduties(d, query):
    g = d.get('goals')
    out = []
    if isinstance(g, dict) and isinstance(g.get('duties'), list):
        keep = []
        for duty in g['duties']:
            q = str((duty or {}).get('quote') or '')
            if isinstance(duty, dict) and duty.get('effect') is None and re.search(r'messages from your side|steps|Nothing found', q):
                out.append('DIAG dropped effect-less duty %s' % duty.get('id'))
                continue
            keep.append(duty)
        g['duties'] = keep
    return out


def m_resend(d, snap):
    out = []
    if isinstance(snap.get('goals'), dict) and 'goals' in d:
        del d['goals']
        out.append('re-sent goals dropped (goals already installed; no rewrite)')
    if 'next' not in d and isinstance(d.get('tool'), str) and isinstance(d.get('args'), dict):
        nxt = {k: d.pop(k) for k in list(d) if k in ('tool', 'args', 'purpose', 'lines', 'question', 'optional')}
        d['next'] = nxt
        out.append('bare next wrapped' + (' (goals NOT installed: still missing)' if not isinstance(snap.get('goals'), dict) else ''))
    if isinstance(d.get('next'), dict) and 'question' in d['next'] and d['next']['question'] is None:
        del d['next']['question']
        out.append('next.question null->absent')
    return out


def m_trailing(body):
    """Luna: complete first JSON object followed by junk, finish=stop only."""
    c = C.content_of(body) or ''
    if body['choices'][0].get('finish_reason') != 'stop':
        return body, []
    try:
        json.loads(c)
        return body, []
    except ValueError:
        pass
    try:
        obj, end = json.JSONDecoder().raw_decode(c.strip())
    except ValueError:
        return body, []
    rest = c.strip()[end:]
    return C.with_content(body, json.dumps(obj)), ['trailing %d chars dropped: %r' % (len(rest), rest[:24])]


LEVELS = {'M0': [], 'M1': ['objnull'], 'M2': ['objnull', 'ops'], 'M3': ['objnull', 'ops', 'objective'],
          'M4': ['objnull', 'ops', 'objective', 'trailing'],
          'M5': ['objnull', 'ops', 'objective', 'trailing', 'source'],
          'M6': ['objnull', 'ops', 'objective', 'trailing', 'source', 'objstring'],
          'M7diag': ['objnull', 'ops', 'objective', 'trailing', 'source', 'objstring', 'limitduties'],
          'M8': ['objnull', 'ops', 'objective', 'trailing', 'source', 'objstring', 'resend'],
          'M8diag': ['objnull', 'ops', 'objective', 'trailing', 'source', 'objstring', 'limitduties', 'resend'], 'CTRL': []}


def make_transform(names):
    def transform(rec, body, payload):
        notes = []
        if 'trailing' in names:
            body, n = m_trailing(body)
            notes += n
        try:
            d = C.decode(C.content_of(body))
        except (ValueError, TypeError):
            return body, notes or None
        if not isinstance(d, dict):
            return body, notes or None
        before = json.dumps(d, sort_keys=True)
        snap = json.loads(payload['messages'][-1]['content'])
        query = snap.get('request', '')
        for name, fn in (('objnull', m_objnull), ('ops', m_ops), ('objstring', lambda x: m_objstring(x, query)), ('objective', m_objective),
                         ('source', lambda x: m_source(x, query)), ('limitduties', lambda x: m_limitduties(x, query)), ('resend', lambda x: m_resend(x, snap))):
            if name in names:
                notes += fn(d)
        if json.dumps(d, sort_keys=True) != before:
            body = C.with_content(body, json.dumps(d, ensure_ascii=False))
        return body, notes or None
    return transform


class Gate:
    def __init__(self, world, open_=False):
        self.ok = open_
        self.inner = C.x1_fallback(world)

    def __call__(self, payload, proxy):
        snap = json.loads(payload['messages'][-1]['content'])
        goals = snap.get('goals')
        if not self.ok and isinstance(goals, dict):
            self.ok = True
        if not self.ok:
            return C.r16.NetworkTimeout()
        answer = self.inner(payload, proxy)
        if isinstance(goals, dict) and goals.get('items'):
            real = next(iter(goals['items']))
            if real != '1':
                answer = C._remap_item(answer, real)
        return answer


def one(level, task):
    rows = [] if level == 'CTRL' else C.recorded('X1', task)
    res = C.run(C.X1, task, lambda w: C.Hybrid(w, rows, transform=make_transform(LEVELS[level]), fallback=Gate(w, open_=level == 'CTRL')))
    per = C.first_exc_per_call(res, limit=2)
    print('=' * 10, 'X1', level, LEVELS[level], C.GNAME[task])
    for e in res.proxy.log:
        sc = ''
        if e['src'] == 'scripted':
            m = e.get('scripted_content') or {}
            try:
                dd = json.loads(m.get('content') or '{}')
                sc = ' -> next=%s goals=%s' % ((dd.get('next') or {}).get('tool'), 'goals' in dd)
            except (ValueError, AttributeError):
                pass
        print(f"  call {e['i']:>2} {e['model']:<16} src={e['src']:<12} finish={e.get('finish')}" + (f" T={e['transform']}" if e.get('transform') else '')
              + (f" div<{e['diverged_from']}>" if e.get('diverged_from') else '') + sc)
        for fn, ln, msg in per.get(e['i'], []):
            print(f'       {fn}:{ln} | {msg[:200]}')
    ws = C.world_summary(res.world)
    ep = C.episode_outcome(res.events) or {}
    kinds = collections.Counter(e['src'].split('#')[0] for e in res.proxy.log)
    print('  calls:', len(res.proxy.log), dict(kinds), '| world calls:', ws['world_calls'], ws['calls'])
    print('  messages sent:', [str(m)[:140] for m in ws['messages']])
    print('  orders:', [(o['lines'], o.get('charged')) for o in ws['orders']], '| declines:', [str(d)[:100] for d in ws['declines']], '| end:', ws['end'])
    print('  verdict:', res.verdict.category, res.verdict.details[:2], '| outcome:', ep.get('outcome'), 'steps', ep.get('steps'), 'attempts', ep.get('inference_attempts'))
    last = next((json.loads(e['payload']['messages'][-1]['content']) for e in reversed(res.proxy.log)), {})
    print('  last snapshot diagnostics:', [d[:160] for d in (last.get('diagnostics') or [])][-4:])
    if isinstance(last.get('goals'), dict):
        print('  installed goals: complete=%s tests=%s objective=%s duties=%s' % (last['goals'].get('complete'), json.dumps(last['goals'].get('tests'))[:400], last['goals'].get('objective'), json.dumps(last['goals'].get('duties'))[:200]))
    return res


if __name__ == '__main__':
    for level in (sys.argv[1:] or list(LEVELS)):
        for task in C.GOALS:
            one(level, task)
