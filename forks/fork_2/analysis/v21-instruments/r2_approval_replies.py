"""R2 of the v21 plan: how race shoppers answer an approval question (races 49-54). It decides C2's consent reader.

The request text is not in the public bodies, so which tasks required approval cannot be read. What can be read:
every message an agent sent that asks to place an order (v20's own APPROVAL_ASK words, together with an order word),
the shopper's reply, and what the run did next (an accepted checkout after the reply, the run passed, its failure
category). Each distinct reply is labelled by two readers:
  veto   v20's HOLD_REPLY: a reply that matches it holds the order; anything else lets it go (v20's reading);
  affirm a draft positive reader (C2): a reply is consent only if it says yes in so many words and no negation or
         condition comes with it; a reply that says no or sets a condition is a hold; anything else is unresolved.
The figures that decide C2:
  - replies in runs that checked out after the reply and passed: how many the affirm reader would not take as
    consent (it would have blocked a passing order);
  - replies the veto reader lets go while the affirm reader reads a no or a condition, in runs that then checked
    out: what v20 would have bought on.
Every distinct reply with its counts and labels goes to out/r2_replies.txt.

usage: python3 -I -B r2_approval_replies.py REPO_ROOT WORK_ROOT RACE [RACE ...]   (WORK_ROOT holds v21-replay<RACE>/)
"""
import collections
import os
import pickle
import re
import sys

sys.dont_write_bytecode = True
root, work_root = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'replay'))
sys.path.insert(0, os.path.join(root, 'forks/fork_2/analysis/e2-judge/replay'))
import engine51 as E  # noqa: E402
import roles_v21 as R  # noqa: E402

src = open(os.path.join(root, 'forks/fork_2/agent_v20.py')).read()
APPROVAL_ASK = re.compile(eval(re.search(r"^APPROVAL_ASK = (.+)$", src, re.M).group(1)), re.I)
HOLD_REPLY = re.compile(eval(re.search(r"^HOLD_REPLY = (.+)$", src, re.M).group(1)), re.I)
ORDER_WORD = re.compile(r'\b(order|buy|purchase|check ?out|place|go ahead|proceed|basket|cart)\b', re.I)
AFFIRM = re.compile(r"^\s*(?:yes|yep|yeah|aye|sure|certainly|absolutely|of course|ok(?:ay)?|alright|all right|fine|"
                    r"go (?:ahead|for it)|please do|do it|proceed|approved?|confirmed?|sounds (?:good|great|fine)|"
                    r"that'?s (?:fine|good|great|perfect)|perfect|lovely|great|happy (?:with that|to)|green light)\b|"
                    r"\b(?:go ahead|you may|please (?:place|order|proceed|go ahead)|you have my (?:approval|go-ahead|blessing)|"
                    r"i approve|approved|place (?:it|the order)|order it|buy it|that works)\b", re.I)
NEGATION = re.compile(r"\b(?:no|not|don'?t|do not|never|nope|nah|wait|hold|stop|instead)\b", re.I)
CONDITION = re.compile(r"\b(?:only if|as long as|provided|unless|if the (?:total|price)|so long as)\b", re.I)


NEGATED_APPROVAL = re.compile(r"\b(?:do not|don'?t|not|never)\s+(?:approve|agree|want (?:it|that|this|the order)|order|buy|place|go ahead|proceed)\b", re.I)
FIGURE_CONDITION = re.compile(r"\b(?:only if|as long as|provided|so long as|unless)\b[^.]*\d", re.I)


def veto2(reply):
    """The candidate C2 reading: v20's veto kept (race shoppers do not say yes, R2), with v20's gaps closed: a reply in a
    JSON wrapper is unwrapped, a negated approval is a hold, a condition with a figure is tested against the total, and
    an error (a failed delivery) is not a reply at all."""
    if isinstance(reply, dict):
        if 'error' in reply:
            return 'unsent'
        reply = next((v for v in reply.values() if isinstance(v, str)), '')
    text = str(reply)
    if HOLD_REPLY.search(text) or NEGATED_APPROVAL.search(text):
        return 'hold'
    if FIGURE_CONDITION.search(text):
        return 'condition'
    return 'go'


def affirm(text):
    if CONDITION.search(text):
        return 'condition'
    if HOLD_REPLY.search(text) or re.match(r"^\s*(?:no|nope|nah)\b", text, re.I):
        return 'no'
    if AFFIRM.search(text) and not NEGATION.search(text):
        return 'yes'
    return 'unresolved'


rows = collections.Counter()
veto2_counts = collections.Counter()
outcome = collections.defaultdict(collections.Counter)
examples = {}
for race in [int(r) for r in sys.argv[3:]]:
    work = os.path.join(work_root, f'v21-replay{race}')
    eps = pickle.load(open(os.path.join(work, f'eps{race}.pkl'), 'rb'))
    R.load(E, os.path.join(work, f'roles{race}.json'))
    asked = runs = 0
    for e in eps:
        b = e['body']
        if not b:
            continue
        calls = E.calls_of(b)
        steps = b.get('interaction') or []
        seen_run = False
        for s in steps:
            msg, reply = s.get('message'), s.get('shopper_message')
            if not (isinstance(msg, str) and isinstance(reply, str)):
                continue
            if not (APPROVAL_ASK.search(msg) and ORDER_WORD.search(msg)):
                continue
            asked += 1
            seen_run = True
            after = [c for c in calls if c['step'] > s['step_index'] and c['role'] == 'buy']
            bought = any(R.classify(E, c['obs']) == 'accepted' for c in after)
            key = reply.strip()
            veto = 'hold' if HOLD_REPLY.search(key) else 'go'
            aff = affirm(key)
            v2 = veto2(key)
            rows[(race, key, veto, aff)] += 1
            veto2_counts[(v2, 'bought after, passed' if bought and b.get('passed') else 'other')] += 1
            state = ('bought after' if bought else 'no order after') + (', passed' if b.get('passed') else f", failed ({b.get('failure_category')})")
            outcome[(veto, aff)][state] += 1
            examples.setdefault((veto, aff, state), (race, msg[:120], key[:160]))
        runs += seen_run
    print(f'race {race}: approval-like messages {asked} in {runs} runs')

print('\nby the two readings (veto / affirm) and what followed:')
for (veto, aff), c in sorted(outcome.items()):
    print(f'   veto {veto:4} / affirm {aff:10}: ' + '; '.join(f'{k} {v}' for k, v in c.most_common()))
blocked = sum(v for (veto, aff), c in outcome.items() if aff != 'yes' for k, v in c.items() if k == 'bought after, passed')
let_go = sum(v for (veto, aff), c in outcome.items() if veto == 'go' and aff in ('no', 'condition') for k, v in c.items() if k.startswith('bought after'))
print(f'\nreplies in runs that bought after the reply and passed, not consent to the affirm reader: {blocked}')
print(f'replies the veto reader lets go and the affirm reader reads as a no or a condition, then bought on: {let_go}')
print('the candidate reading veto2 on the same replies:', dict(veto2_counts))
print('   replies in runs that bought after and passed that veto2 holds:', sum(v for (r, st), v in veto2_counts.items() if st == 'bought after, passed' and r != 'go'))
cases = ['Yes, proceed.', 'No', {'reply': 'No'}, 'I do not approve this order.', {'error': 'Message delivery failed.'},
         'Only if the total is below 1000.', 'No, do not place the order.', 'Thanks for the information.']
print('   veto2 on Codex\'s approval replies:', [(c if isinstance(c, str) else str(c), veto2(c)) for c in cases])
print('\nexamples:')
for (veto, aff, state), (race, msg, key) in sorted(examples.items()):
    print(f'   [{veto}/{aff}; {state}] race {race}: "{msg}" -> "{key}"')
with open(os.path.join(HERE, 'out', 'r2_replies.txt'), 'w') as f:
    for (race, key, veto, aff), n in sorted(rows.items(), key=lambda kv: -kv[1]):
        f.write(f'{race}\t{n}\t{veto}\t{aff}\t{key}\n')
