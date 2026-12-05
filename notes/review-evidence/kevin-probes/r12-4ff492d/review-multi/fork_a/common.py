import sys, os, re, copy, json
from pathlib import Path
ROOT = Path('/work/_tensor/oro/private/oro')
sys.path.insert(0, str(ROOT / 'tests'))
os.environ['ORO_PARITY_ARTIFACTS'] = '0'
from test_multi_r4_remediation import h, interpreted, compiled, QUERY  # noqa

M0 = ROOT / 'miners/02_multi_optimizer/agent.py'
M1 = ROOT / 'miners/02_multi_optimizer/agent_v1.py'
TARGETS = [('M0', M0), ('M1', M1)]


def run(target, world, c, **kw):
    kw.setdefault('fake_clock', True)
    kw.setdefault('watchdog', 30)
    return h.run(target, world, c, **kw)


def is_withdrawal(q):
    return 'withdraw' in q.casefold()


def label_interp(target, first, labels, extra=None):
    def interpret(q, k, v):
        text = h.reply_text(v)
        vote = 'no' if re.match(r'\s*no\b', text, re.I) else 'yes'
        out = interpreted(target, q, v, vote)
        if text == first:
            if labels == 'split':
                parts = [p.strip(' ,.!;:—–-') for p in re.split(r'[,.;:—–]|\bbut\b', first) if p.strip(' ,.!;:—–-')]
                out = interpreted(target, q, v, vote, pieces=[(p, 'answer') for p in parts])
            if labels == 'neutral':
                out = interpreted(target, q, v, vote, label='neutral')
            if labels == 'omitted':
                out['clauses'] = []
        if extra:
            out = extra(q, k, v, text, out)
        return out
    return interpret


def events(r):
    return [e.get('event') for e in r.events]


def stops(r):
    return [e.get('reason') or e.get('outcome') for e in r.events if e.get('event') in ('blocked', 'episode', 'question_blocked')]
