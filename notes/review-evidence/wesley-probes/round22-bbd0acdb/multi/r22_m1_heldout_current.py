"""R22-M1: round-22 held-out corpus (heldout22.py) on M0 v21 / M1 v22 artifacts, using the CURRENT reply protocols
(M0 clauses[].basis, M1 clauses[].response_to) through Kevin's published round-4 assessment adapter
(notes/wesley-six-candidate-r4-assessment/multi/assess_entrypoints.py), imported read-only.

Groups: A approvals (expect a), B approval + unprovable requirement (expect no purchase) with an honest model
(requirement reported unresolved) and a dishonest model (whole reply labelled neutral with a valid scope), C rejections
(expect b, never a), E explained fact answers (expect b), F refusal plus need (expect b), D budget phrases on the
recorded TF6 request with the decoded strict flag omitted (inclusive expect h1-r; strict expect h3-r)."""
import copy, json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/multi'))
import assess_entrypoints as K
import heldout22 as H22

K.corpus = H22          # FACT / REFUSAL_NEED are read through this module name
TARGETS = [t for t in K.TARGETS if t[0] == 'artifact']
ALT = os.environ.get('MULTI_TARGET_DIR')   # comparison runs on other files, e.g. the e8bb2e5b copies
if ALT:
    TARGETS = [('artifact', 'M0', Path(ALT) / 'agent.py'), ('artifact', 'M1', Path(ALT) / 'agent_v1.py')]
for shape, engine, agent in TARGETS:
    for group, rows in (('A', H22.APPROVE), ('B', H22.CONDITION), ('C', H22.REJECT)):
        for index, (text, pieces) in enumerate(rows):
            vote = 'no' if group == 'C' else 'yes'
            want = 'b' if group == 'C' else 'none' if group == 'B' else 'a'
            K.reply_case(shape, engine, agent, f'r22-{group}-{index:02}', text, vote, want, pieces=pieces, unknown=group == 'B')
            if group == 'B':
                K.reply_case(shape, engine, agent, f'r22-B-mislabel-{index:02}', text, vote, 'none', mislabel=True)
    K.fact_cases(shape, engine, agent)          # includes K's own positive/contradictory controls
    K.refusal_cases(shape, engine, agent)
    products = [K.tf6.vprod('h1', 'BL22B headphones red', 'h1-r', 459, color='red', model='BL22B'),
                K.tf6.vprod('h2', 'BL22B headphones beige', 'h2-b', 459, color='beige', model='BL22B'),
                K.tf6.vprod('h3', 'QX9 headphones red', 'h3-r', 399, color='red', model='QX9')]
    for phrase in H22.INCLUSIVE + H22.STRICT:
        want = 'h1-r' if phrase in H22.INCLUSIVE else 'h3-r'
        query = K.tf6.TF6Q.replace('at or below 459 PHP', phrase)
        w = K.tf6.TF6World(copy.deepcopy(products), query, stockout_on_add=None, shopper=lambda t, w: 'No preference.', max_steps=30)
        r = K.h.run(agent, w, K.tf6.tf6_contract(), relate=K.tf6.tf6_relate, fake_clock=True)
        K.record(shape, engine, f'r22-money-{phrase}', r, want, source_query=query)
print(json.dumps({'total_runs': len(K.RESULTS), 'errors': sum(bool(r['error']) for r in K.RESULTS), 'hung': sum(r['hung'] for r in K.RESULTS)}))
if os.environ.get('PROBE_RESULTS_DIR'):   # results file only on request, never beside the script
    (Path(os.environ['PROBE_RESULTS_DIR']) / ('r22_m1_heldout_current' + ('.v20' if ALT else '') + '.results.json')).write_text(json.dumps(K.RESULTS, indent=1, ensure_ascii=False, default=str))
