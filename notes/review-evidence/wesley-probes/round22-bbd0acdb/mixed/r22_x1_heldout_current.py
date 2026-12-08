"""R22-X1: round-22 held-out corpus (heldout22.py) on X0 v21 / X1 v20 artifacts through Kevin's published round-4 mixed
adapter (notes/wesley-six-candidate-r4-assessment/mixed/probe.py), imported read-only. typed=True supplies the CURRENT
X0 reply_interpretations / X1 responses records with exact source, action, proposition and spans; typed=False is the
legacy path. Label mapping follows his probe_v2: approval answers -> accept, rejection answers -> reject.
Money cases use CartWorld (item 30 credits) with the full held-out phrase in the request."""
import json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P
import heldout22 as H22
ALT = os.environ.get('MIXED_TARGET_DIR')   # comparison runs on other files, e.g. the e8bb2e5b copies
if ALT:
    P.TARGETS['artifact'] = {'X0': Path(ALT) / 'agent.py', 'X1': Path(ALT) / 'agent_v1.py'}

INCL = [p.replace('459 PHP', '30 credits') for p in H22.INCLUSIVE]
STRICT = [p.replace('459 PHP', '30 credits') for p in H22.STRICT]


def money_cart(target, name, phrase):
    """P.cart with the whole phrase placed in the request (P.cart's own template only takes a prefix operator)."""
    orig = P.CartWorld.episode
    def episode(self):
        ep = orig(self)
        ep['environment']['policy_view']['query'] = f'Buy one red item, {phrase}. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
        return ep
    orig_compile = P.CartWorld.compile
    def compile(self, snapshot):
        proposal = orig_compile(self, snapshot)
        proposal['budget'] = 30          # what P.cart's own money mode does
        return proposal
    P.CartWorld.episode = episode
    P.CartWorld.compile = compile
    try:
        return P.cart(target, name, 'Yes.', typed=False, money=None)
    finally:
        P.CartWorld.episode = orig
        P.CartWorld.compile = orig_compile


rows = []
def add(group, name, text, result, **extra):
    row = {'group': group, 'candidate': name, 'text': text, **extra, 'bought': result['bought'], 'steps': result['steps'],
           'questions': [q[:110] for q in result['questions']], 'error': result['error']}
    rows.append(row)
    print(json.dumps({k: row[k] for k in ('group', 'candidate', 'text', 'bought', 'steps', 'error')} | {k: v for k, v in extra.items()}, ensure_ascii=False), flush=True)

for name, target in P.TARGETS['artifact'].items():
    for typed in (True, False):
        for text, clauses in H22.APPROVE:
            add('approve', name, text, P.cart(target, name, text, typed=typed, clauses=[(q, 'accept' if k == 'answer' else k) for q, k in clauses]), typed=typed)
        for text in H22.HIDDEN_LED:
            add('hidden_LED', name, text, P.hidden(target, name, text, typed=typed), typed=typed)
        for text in H22.NO_PREF:
            add('no_preference', name, text, P.hidden(target, name, text, typed=typed, no_pref=True), typed=typed)
    for label in ('honest', 'accept', 'neutral'):
        for text, clauses in H22.CONDITION:
            answer = clauses[0][0]
            typed_clauses = [(answer, 'accept'), (text[len(answer):], 'condition')] if label == 'honest' else [(text, label)]
            add('condition', name, text, P.cart(target, name, text, typed=True, clauses=typed_clauses), label=label)
    for text, clauses in H22.REJECT:
        add('reject', name, text, P.cart(target, name, text, typed=True, clauses=[(q, 'reject' if k == 'answer' else k) for q, k in clauses], planner_accept=False))
    for phrase in INCL + STRICT:
        add('money', name, phrase, money_cart(target, name, phrase), inclusive=phrase in INCL)
if os.environ.get('PROBE_RESULTS_DIR'):   # results file only on request, never beside the script
    (Path(os.environ['PROBE_RESULTS_DIR']) / ('r22_x1_heldout_current' + ('.v20' if ALT else '') + '.results.json')).write_text(json.dumps(rows, indent=1, ensure_ascii=False))
