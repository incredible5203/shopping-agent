"""R21-S5: do the real suite-160 budget sentences compile? For each of the 30 archived problems in
winners/raw/suite-160-problems.json (read as data only), the suite-shaped harness request (e2e_src.BASE, which keeps the
real sentence "Total of 3 messages from your side, no more.") has its budget sentence replaced by that problem's actual
budget sentence; the compiled contract's budget amount and clause span are updated to match. Nothing else changes.
Reported per candidate: whether the agent gets past compile (any tool step) and its first message.
SINGLE_TARGET_DIR (optional) runs other single files, e.g. the 497a90f0 copies."""
import json, os, re, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base7 import *
import base7 as B
import e2e_src as E
OLD = "I can spend 1500 US cents, and not a cent over that."
assert OLD in E.BASE
ROWS = [("Only show me what's actually on the shelf, nothing that's sold out or on back order.", "hard", ["stock"]),   # e2e_src.compiled's ledger
        ("I need a router for the spare room, and the input voltage has to read 5V, nothing else will do.", "hard", ["1", "c-volt"]),
        (OLD, "hard", ["budget"]), ("Please check with me before you place the order.", "procedure", ["approval"]),
        ("Total of 3 messages from your side, no more.", "procedure", ["questions_limit"]),
        ("Wrap up inside 38 steps, otherwise it doesn't count.", "procedure", ["steps"]),
        ("Nothing found? Just say so, and don't offer a substitute.", "context", [])]
data = json.loads((B.PRIVATE / 'winners/raw/suite-160-problems.json').read_text())
items = data if isinstance(data, list) else data.get('problems') or list(data.values())
def texts(x):
    if isinstance(x, str): yield x
    elif isinstance(x, dict):
        for v in x.values(): yield from texts(v)
    elif isinstance(x, list):
        for v in x: yield from texts(v)
counts = {}
for k, it in enumerate(items):
    goal = max((t for t in texts(it) if 'US cents' in t), key=len)
    sentence = next(s.strip() for s in re.split(r'(?<=[.!?])\s+', goal) if 'US cents' in s)
    amount = int(re.search(r'(\d+)\s+US cents', sentence).group(1))
    q = E.BASE.replace(OLD, sentence)
    for which in ('S0', 'S1'):
        w = World(E.catalog(), q, max_steps=38, shopper=lambda m, w: 'Yes.')
        c = E.compiled(q, cheapest=False, global_scope=False, ledger=False)
        c['rules']['budget'] = amount
        c['clauses'] = E.spans(q, [(sentence if text == OLD else text, kind, targets) for text, kind, targets in ROWS])
        r = run(B.AGENTS[which], w, c, observe_hook=E.observe, relation_hook=E.relation)
        started = r['steps'] > 0
        counts.setdefault(which, []).append(started)
        print(json.dumps({'problem': k, 'candidate': which, 'budget_sentence': sentence, 'amount': amount, 'started': started, 'steps': r['steps'], 'first_message': (r['messages'] or [''])[0][:100], 'outcome': r['outcome']}, ensure_ascii=False), flush=True)
for which, v in counts.items():
    print(f'SUMMARY {which}: past compile on {sum(v)} of {len(v)} real budget sentences')
