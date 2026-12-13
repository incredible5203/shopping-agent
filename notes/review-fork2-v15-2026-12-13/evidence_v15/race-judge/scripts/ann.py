"""Annotation shared by the race-judge scripts.

Per run (from rload.py pickles): accepted messages (a shopper reply came back), each with
- q_frozen: properties by failure_mechanisms.asked (the definition Kevin's checks_misc block 4 uses for "property question");
- q_loose: properties by a looser parse (also "which X or Y you would like for ..."), used for the corrected counts;
- pre: sent before the run's first cart write;
- cls_c / subj_c: corrected, dialect-free reply class (pool = normalized reply in >= POOL tasks of the race);
  a non-pool reply naming a property of the task's question vocabulary is a stated requirement, whatever the
  message form (covers cross-reference requirements and replies to non-question messages);
- cls_f / props_f: the frozen classifier (shopper_replies.reply_class, copied unchanged to ../frozen).
Per task: held_c / held_f = properties heard as requirements in >= 2 runs of the task across the field.
Per world: budget = most accepted messages in any run of the world.
"""
import collections
import os
import re
import runpy
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
FROZEN = os.path.join(HERE, '..', 'frozen')
S = runpy.run_path(os.path.join(FROZEN, 'shopper_replies.py'), run_name='lib')
FM = S['FM']
RPP = runpy.run_path(os.path.join(FROZEN, 'race_process_probe.py'), run_name='lib')
POOL = 5
LOOSE = re.compile(r"(?:what|which) (.+?) (?:you )?(?:would you like|would like|do you want|should|are you after|do you prefer)", re.I)
STRICT = re.compile(r'^\s*(?:what|which) (.+?) would you like for (?:the |your |a |an |each )?(.+?)\s*\?\s*$', re.I | re.S)


def norm(t):
    t = (t or '').lower()
    t = re.sub(r'p-[0-9a-f]{12}', 'P', t)
    t = re.sub(r'[^a-z ]+', ' ', t)
    return ' '.join(t.split())


def loose_props(text):
    m = LOOSE.search(str(text or '').split('?')[0])
    if not m:
        return []
    return [p.strip().lower() for p in re.split(r',\s*(?:or\s+)?|\s+or\s+|\s+and\s+', m.group(1)) if p.strip() and len(p.strip()) < 40]


def wfind(label, text):
    m = re.search(r'(?<![a-z])' + re.escape(label) + r'(?![a-z])', text)
    return m.start() if m else None


def annotate(runs):
    runs = [r for r in runs if not r.get('missing')]
    for r in runs:
        r['m'] = []
        fw = tuple(r['writes'][0][:2]) if r['writes'] else (10 ** 9, 0)
        r['first_write'] = None if not r['writes'] else r['writes'][0][0]
        for m in r['msgs']:
            if not m['accepted']:
                continue
            qf = [p for _, ps in FM['asked'](m['text']) for p in ps]
            ql = loose_props(m['text'])
            r['m'].append({'step': m['step'], 'text': m['text'], 'reply': m['reply'], 'q_frozen': qf, 'q_loose': ql,
                           'pre': (m['step'], m['ci']) < fw})
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    budget = collections.defaultdict(int)
    for r in runs:
        budget[r['world']] = max(budget[r['world']], len(r['m']))
    # corrected classifier
    sp = collections.defaultdict(set)
    for r in runs:
        for m in r['m']:
            sp[norm(m['reply'])].add(r['task'])
    sp = {k: len(v) for k, v in sp.items()}
    vocab = {t: sorted({p for r in g for m in r['m'] for p in (m['q_loose'] or m['q_frozen']) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    # frozen classifier, as field_divergence.main sets it up
    for r in runs:
        r['pairs'] = [(m['text'], m['reply']) for m in r['m']]
    spread_f = S['reply_spread'](runs)
    vocab_f = {t: sorted({p for r in g for m, _ in r['pairs'] for p in RPP['asked_properties'](m) if 2 < len(p) < 40}, key=len, reverse=True)
               for t, g in by.items()}
    for r in runs:
        r['heard_c'], r['heard_f'] = set(), set()
        for m in r['m']:
            k = norm(m['reply'])
            low = ' '.join(re.sub(r'[^a-z0-9 ]+', ' ', m['reply'].lower()).split())
            if sp.get(k, 0) >= POOL:
                m['cls_c'], m['subj_c'] = 'pool', None
            else:
                labels = m['q_loose'] or m['q_frozen']
                hits = [(wfind(p, low), -len(p), p) for p in labels if wfind(p, low) is not None]
                if not hits:
                    hits = [(wfind(p, low), -len(p), p) for p in vocab[r['task']] if wfind(p, low) is not None]
                if hits:
                    m['cls_c'], m['subj_c'] = 'req', min(hits)[2]
                    r['heard_c'].add(m['subj_c'])
                else:
                    m['cls_c'], m['subj_c'] = ('req?' if labels else 'other'), None
            kind, props = S['reply_class'](m['reply'], spread_f, vocab_f[r['task']])
            m['cls_f'], m['props_f'] = kind, set(props)
            if kind == 'requirement':
                r['heard_f'] |= set(props)
    for t, g in by.items():
        cc = collections.Counter(p for r in g for p in r['heard_c'])
        cf = collections.Counter(p for r in g for p in r['heard_f'])
        hc = {p for p, n in cc.items() if n >= 2}
        hf = {p for p, n in cf.items() if n >= 2}
        for r in g:
            r['held_c'], r['held_f'] = hc, hf
    for r in runs:
        r['budget'] = budget[r['world']]
        r['n'] = len(r['m'])
        r['nq_f'] = sum(1 for m in r['m'] if m['q_frozen'])
        r['nq_l'] = sum(1 for m in r['m'] if m['q_loose'] or m['q_frozen'])
        # messages not in the interview's own form ("What A, B or C would you like for the X?")
        r['pre_np'] = [i for i, m in enumerate(r['m']) if m['pre'] and not STRICT.match(m['text'])]
        r['post_np'] = [i for i, m in enumerate(r['m']) if not m['pre'] and not STRICT.match(m['text'])]
        r['hc'] = len(r['held_c'] & r['heard_c'])
        r['hf'] = len(r['held_f'] & r['heard_f'])
    return runs, by, dict(budget)


def sign_p(k, n):
    import math
    if n == 0:
        return 1.0
    m = min(k, n - k)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(m + 1)) / 2 ** n)
