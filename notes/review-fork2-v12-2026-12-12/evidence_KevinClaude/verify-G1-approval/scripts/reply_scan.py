"""Scan every shopper reply (all agents, races 49-51) for consent, refusal and deferral wording; list distinct texts."""
import collections, re, sys
sys.path.insert(0, '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-G1-approval/scripts')
from common2 import *
DEFER = re.compile(r"let me think|think (it|that) over|get back to you|come back to you|not sure yet|give me a (minute|moment|sec)|need to check|"
                   r"\bwait\b|hold off|not yet|sleep on it|(ask|check with) (my|the|your)|later\b|another time|haven'?t decided|undecided|"
                   r"\bhold on\b|\bhang on\b|\bpause\b|\bdelay\b|\bpostpone", re.I)
CONSENT = re.compile(r"\b(yes|yeah|yep|aye|sure|go ahead|go on|carry on|proceed|please do|do it|place (it|the order)|order (it|them)|buy (it|them)|"
                     r"approved?|approval|sounds good|that'?s fine|fine by me|happy with (that|it|this)|okay|ok|alright|all right|green light|"
                     r"go for it|crack on|get it ordered|you have my)\b", re.I)
REFUSE = re.compile(r"\b(no|nope|nah|don'?t|do not|never|not (that|this|those|these)|cancel|stop|refuse|rather not|won'?t|instead|change)\b", re.I)
eps = load()
tot = collections.Counter(); texts = collections.Counter()
for e in eps:
    for s in e['steps']:
        if role(s['tool']) == 'msg' and s['reply'] is not None:
            tot[e['race']] += 1
            texts[(e['race'], s['reply'])] += 1
print('replies', dict(tot), sum(tot.values()), 'distinct', len(texts))
for name, rx in (('DEFER', DEFER), ('CONSENT', CONSENT), ('REFUSE', REFUSE)):
    hits = [(k, v) for k, v in texts.items() if rx.search(k[1])]
    print(f'\n== {name}: distinct {len(hits)}, uses {sum(v for k, v in hits)}')
    for (r, t), v in sorted(hits, key=lambda x: -x[1])[:400]:
        print(f'  {v:5d} [{r}] {t[:170]}')
