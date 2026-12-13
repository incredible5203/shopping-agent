"""Shared annotation: field-wide reply spread, per-task vocabulary, reply class per message, heard/held per run,
task shape. Imports fork_2's shopper_replies.py read-only (no bytecode)."""
import sys, collections, pickle
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import shopper_replies as S  # noqa: E402

def annotate(runs):
    for r in runs:
        r['pairs'] = [(m['text'], m['reply']) for m in r['msgs']]
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m in r['msgs'] for p in m['props'] if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    for r in runs:
        r['heard'] = set()
        for m in r['msgs']:
            kind, props = S.reply_class(m['reply'], spread, vocab[r['task']])
            m['cls'] = kind
            m['named'] = set(props)
            if kind == 'requirement':
                r['heard'] |= props
        r['asked'] = {p for m in r['msgs'] for p in m['props']}
    held, count = {}, {}
    shape = {}
    for t, g in by.items():
        c = collections.Counter(p for r in g for p in r['heard'])
        count[t] = c
        held[t] = {p for p, n in c.items() if n >= 2}
        sizes = collections.Counter(len(r['cart']) for r in g if r['passed'] and r['cart'])
        if not sizes:
            sizes = collections.Counter(len(r['cart']) for r in g if r['placed'] and r['cart'])
        shape[t] = 'several' if sizes and sizes.most_common(1)[0][0] > 1 else 'one'
    for r in runs:
        # leave-one-out known points: stated as a requirement to 2+ OTHER runs of the task
        c = count[r['task']]
        r['known'] = {p for p, n in c.items() if n - (p in r['heard']) >= 2}
        r['held'] = held[r['task']]
        r['shape'] = shape[r['task']]
    passable = {t for t, g in by.items() if any(x['passed'] for x in g)}
    return {'spread': spread, 'vocab': vocab, 'held': held, 'shape': shape, 'by': by, 'passable': passable}

def first_known_pos(m, known):
    """0-based position of the first known point among a question's listed properties; None if none listed; 'np' if no properties."""
    if not m['props']:
        return 'np'
    for i, p in enumerate(m['props']):
        if p in known:
            return i
    return None

def annotate_refined(runs, ctx):
    """Second class set: refined pool map; heard2 / held2 / known2 at property level, and item-level subjects."""
    import refined as R
    import re as _re
    def item_key(phrase):
        if not phrase:
            return None
        first = _re.split(r'\s+or\s+|,', phrase)[0].strip()
        w = first.split()[-1] if first.split() else first
        return _re.sub(r'(?<=[a-z]{3})(?:es|s)$', '', w)
    for r in runs:
        r['heard2'] = set()
        r['heard2i'] = set()
        for m in r['msgs']:
            k, props = R.refined(m['reply'], ctx['spread'], ctx['vocab'][r['task']])
            m['cls2'] = k
            m['named2'] = set(props)
            m['ikey'] = item_key(m['item'])
            if k == 'requirement':
                r['heard2'] |= props
                r['heard2i'] |= {(m['ikey'], p) for p in props}
    for t, g in ctx['by'].items():
        c = collections.Counter(p for r in g for p in r['heard2'])
        ci = collections.Counter(p for r in g for p in r['heard2i'])
        for r in g:
            r['held2'] = {p for p, n in c.items() if n >= 2 and p != '?'}
            r['known2'] = {p for p, n in c.items() if n - (p in r['heard2']) >= 2 and p != '?'}
            r['known2i'] = {p for p, n in ci.items() if n - (p in r['heard2i']) >= 2 and p[1] != '?'}
            r['held2i'] = {p for p, n in ci.items() if n >= 2 and p[1] != '?'}
