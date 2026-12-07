"""LIVE-X1: the distinct live shopper no-preference replies (released `mind` feedback, 2026-12-06) as answers to the
mixed suite world's bulb-type question, through Kevin's round-4 mixed adapter P.hidden(no_pref=True), typed (current
records) and legacy. Correct: the purchase completes (indifference resolves the optional property). TARGETS label=dir pairs
(a dir holding agent.py / agent_v1.py) or 'cur'."""
import json, os, sys, glob
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/mixed'))
import probe as P
RAW = ROOT / 'notes/submissions/primary-v19-4520891/zero-score-analysis/raw'
replies = []
for f in sorted(glob.glob(str(RAW / 'mind/feedback/*.json'))):
    for st in json.load(open(f))['response']['interaction']:
        for c in st.get('calls') or []:
            if c['tool_name'] == 'contact_customer':
                v = (c.get('observation') or {}).get('value')
                if isinstance(v, str) and v not in replies: replies.append(v)
if os.environ.get('EXTRA_REPLIES'): replies += json.loads(os.environ['EXTRA_REPLIES'])
print('LIVE REPLIES', len(replies), json.dumps(replies, ensure_ascii=False))
tot = {}
for label, d in [t.split('=', 1) for t in os.environ['TARGETS'].split(',')]:
    targets = {'X0': Path(d) / 'agent.py', 'X1': Path(d) / 'agent_v1.py'} if d != 'cur' else P.TARGETS['artifact']
    for name, target in targets.items():
        for typed in (True, False):
            for text in replies:
                r = P.hidden(target, name, text, typed=typed, no_pref=True)
                ok = bool(r['bought'])
                tot.setdefault((label, name, typed), []).append(ok)
                print(json.dumps({'target': label, 'candidate': name, 'typed': typed, 'reply': text, 'bought': r['bought'], 'questions': [q[:120] for q in r['questions']], 'error': r['error']}, ensure_ascii=False), flush=True)
for (label, name, typed), oks in tot.items():
    print(f"SUMMARY {label} {name} {'typed' if typed else 'legacy'}: completed {sum(oks)} of {len(oks)}")
