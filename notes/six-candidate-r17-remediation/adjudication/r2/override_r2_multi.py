"""Scratch (R17 round 2): manual re-derivation of the two MULTI historical invocations whose rule-library verdicts were stale
or unresolved (0053 p3_attrib, 0012 p05_hidden_answers). Writes rows-hist/verdicts-hist-zz-override.jsonl (sorted last, so it
supersedes the rule-library rows for these keys in carry17.py)."""
import gzip, json, os, re
from collections import Counter
H = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/release-historical-2'
D = os.path.dirname(os.path.abspath(__file__))
lib = {json.loads(l)['node']: json.loads(l) for l in open(os.path.join(D, 'verdicts-hist-multi.jsonl'))}


def labels(side, idx):
    c = Counter()
    for l in gzip.open(f'{H}/{side}/{idx:04d}.stdout.gz', 'rt'):
        m = re.match(r'(M[01]) .*\| (RIGHT|WRONG-BUY|WRONG-DECLINE|STOP|WRONG)\b', l)
        if m:
            c[m.group(1) + ':' + m.group(2)] += 1
    return dict(c)


def rows(side, idx, pat):
    return [l.rstrip()[:200] for l in gzip.open(f'{H}/{side}/{idx:04d}.stdout.gz', 'rt') if re.search(pat, l)]


out = []
k53 = [k for k in lib if '::0053::' in k][0]
r = dict(lib[k53]); r['episodes'] = list(r['episodes'])
cur = rows('current', 53, r'^M1 E pareto')
assert all('RIGHT' in l and 'BUY p-a5' in l for l in cur), cur
assert all(e['verdict'] not in ('genuine_lost_completion', 'wrong_order', 'unresolved') for e in r['episodes'])
r['verdict'] = 'intended_r17_fix'
r['reason'] = ('p3_attrib round 2: M1 v20 restores the G8 chair Pareto completions lost in round 1 (coordinator: expected). '
               "Current M1 'E pareto' rows all RIGHT BUY p-a5 (the gold), including the '9.5 kg' strings row the control stopped on. "
               f"Label counts control {labels('control', 53)} -> current {labels('current', 53)}; no WRONG-BUY/WRONG-DECLINE. "
               'Per-episode verdicts from the rule library are kept (none blocking); its stale round-1 row finding is superseded.')
r['evidence'] = dict(r.get('evidence', {}), m1_pareto_rows_current=cur, override='manual re-derivation (override_r2_multi.py)')
out.append(r)
k12 = [k for k in lib if '::0012::' in k][0]
r = dict(lib[k12]); eps = []
lost = rows('current', 12, r"^M1 A ne:No plastic, please\.")
ctl = rows('control', 12, r"^M1 A ne:No plastic, please\.")
assert len(lost) == 3 and all('NOFINISH' in l and 'unresolved shopper update' in l for l in lost), lost
assert len(ctl) == 3 and all('RIGHT' in l and 'BUY sbx1@400' in l for l in ctl), ctl
for e in r['episodes']:
    e = dict(e)
    if e['verdict'] == 'unresolved':
        e['verdict'] = 'genuine_lost_completion'
        e['reason'] = ("M1 v20 loses the correct order sb @400 for the reply 'No plastic, please.' (hidden need material != plastic; "
                       "label ne plastic is honest): control and round-1 M1 v19 bought sb (RIGHT); current asks 'I still cannot establish "
                       "unrepresented shopper clause from \"No plastic, please\"...' and stops with 'unresolved shopper update'. Cause (round-2 "
                       "agent analysis): alternate.py negated_literals (:1458) strips a leading 'no' as an answer particle, so reply_label_conflict "
                       "(:1470) flags the honest ne label as contradicted. No plan section or ruling covers losing an honestly labelled exclusion; "
                       "the MULTI report's round-two 'polarity reader fails toward stopping' is a limit statement, not a contract ruling.")
    eps.append(e)
r['episodes'] = eps
r['verdict'] = 'genuine_lost_completion'
r['reason'] = ("NEW in round 2 (M1 v20 regression): 3 rows 'M1 A ne:No plastic, please. hidden q=None/1/2' go from RIGHT BUY sbx1@400 to "
               "NOFINISH ['unresolved shopper update']; the other M1/M0 'ne:' replies still buy sb. 15 resource-only episodes are the M0 relate call (+1 inference).")
r['evidence'] = dict(r.get('evidence', {}), control_rows=ctl, current_rows=lost, override='manual re-derivation (override_r2_multi.py)')
out.append(r)
with open(os.path.join(D, 'rows-hist', 'verdicts-hist-zz-override.jsonl'), 'w') as f:
    for x in out:
        f.write(json.dumps(x, default=str) + '\n')
print([(x['node'][:60], x['verdict']) for x in out])
