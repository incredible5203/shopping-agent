"""Scratch (R17 rounds 4+): carry the previous round's verdicts to the next paired run where the records are identical, take
re-adjudicated rows for everything else, and write the round-2 verdict JSON.

usage:
  carry17.py tests OLD_RUN OLD_VERDICTS.json NEW_RUN NEW_ROWS_DIR OUT.json
  carry17.py historical OLD_RUN OLD_VERDICTS.json NEW_RUN NEW_ROWS_DIR OUT.json

Carry classes (in order):
  byte-identical      raw comparison record (tests: the episode; historical: the whole invocation `comparison` plus the
                      normalized console digest of both sides) is byte-identical to the previous round
  identity-only       identical after replacing engine identity versions (*.vN) by vX and the repaired candidates' file
                      sha256 (full or 8-hex prefix; derived from the two runs' manifests by candhash17.py) by a
                      per-candidate placeholder (the repaired engines changed bytes)
Otherwise the row must come from NEW_ROWS_DIR/verdicts-{tests,hist}-*.jsonl (re-adjudicated on the new run); a carry-eligible
row that is ALSO re-adjudicated must agree in verdict or it is listed under `disagreements` (the re-adjudicated row wins).
Missing rows -> unresolved."""
import glob, hashlib, json, os, re, sys
from collections import Counter

MODE, OLD, OLDV, NEW, ROWS, OUT = sys.argv[1:7]
ROUND = sys.argv[7] if len(sys.argv) > 7 else '4'
VOCAB = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff',
         'unresolved', 'genuine_lost_completion', 'wrong_order']
BLOCKING = {'genuine_lost_completion', 'wrong_order', 'unresolved'}
IDV = re.compile(r'(verification_fsm|obligation_graph|constraint_table|basket_frontier|orchestrator|transaction_workflow)\.v\d+')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import candhash17  # noqa: E402  (candidate-file hash map derived from the two runs' manifests)
norm = candhash17.normalizer(OLD, NEW)
OLD_COMMIT, NEW_COMMIT, CHANGED = candhash17.changed(OLD, NEW)
c1 = json.load(open(os.path.join(OLD, 'comparison.json')))
c2 = json.load(open(os.path.join(NEW, 'comparison.json')))
old_rows = {(r['node'], int(r['episode_index'])): r for r in json.load(open(OLDV))['records']}


def tests_raw(c):
    out = {(k, e['index']): json.dumps(e, sort_keys=True) for k, v in c['changed'].items() for e in v.get('episodes', []) if e['adjudication_required']}
    for k in c['replay_console']['changed']:
        out[(k, -1)] = json.dumps(c['replay_console']['cases'].get(k), sort_keys=True)
    return out


def hist_raw(c):
    out = {}
    for r in c['records']:
        if r['adjudication_required'] or r['console_changed']:
            out[(r['key'], -1)] = json.dumps({'comparison': r.get('comparison'), 'category': r['category'],
                                              'console': [r['sides'][s].get('console_normalized_sha256') for s in ('control', 'current')],
                                              'process': [r['sides'][s].get('process_outcome') for s in ('control', 'current')]}, sort_keys=True)
    return out


raw1, raw2 = (tests_raw(c1), tests_raw(c2)) if MODE == 'tests' else (hist_raw(c1), hist_raw(c2))
pattern = 'verdicts-tests*.jsonl' if MODE == 'tests' else 'verdicts-hist-*.jsonl'
new_rows = {}
for path in sorted(glob.glob(os.path.join(ROWS, pattern))):
    for line in open(path):
        if line.strip():
            r = json.loads(line)
            new_rows[(r['node'], int(r['episode_index']))] = r
records, how, disagreements = [], Counter(), []
for key in raw2:
    cls = None
    if key in raw1 and key in old_rows:
        if raw1[key] == raw2[key]:
            cls = 'byte-identical'
        elif norm(raw1[key]) == norm(raw2[key]):
            cls = 'identity-only'
    if key in new_rows:
        r = dict(new_rows[key])
        if cls and old_rows[key]['verdict'] != r['verdict']:
            disagreements.append({'node': key[0], 'episode_index': key[1], 'previous': old_rows[key]['verdict'], 'this_round': r['verdict']})
        r.setdefault('evidence', {})['previous_record'] = cls or ('changed' if key in raw1 else 'new key')
        how['re-adjudicated' + ('' if not cls else ' (also ' + cls + ')')] += 1
    elif cls:
        r = dict(old_rows[key]); r['evidence'] = dict(r.get('evidence') or {}); r['evidence']['previous_record'] = cls + '; previous-round verdict carried'
        how['carried: ' + cls] += 1
    else:
        r = {'node': key[0], 'episode_index': key[1], 'verdict': 'unresolved', 'reason': 'changed since the previous round and not re-adjudicated', 'evidence': {}}
        how['UNRESOLVED: missing'] += 1
    assert r['verdict'] in VOCAB
    records.append(r)
counts = Counter(r['verdict'] for r in records)
blocking = [{'node': r['node'], 'episode_index': r['episode_index'], 'verdict': r['verdict'], 'reason': r['reason']} for r in records if r['verdict'] in BLOCKING]
out = {'gate': f'R17 round {ROUND} ({MODE})', 'comparison': {'path': os.path.relpath(os.path.join(NEW, 'comparison.json'), '/work/_tensor/oro/private/oro'), 'sha256': sha(os.path.join(NEW, 'comparison.json'))},
       'candidate_changes': {k: list(v) for k, v in CHANGED.items()}, 'commits': [OLD_COMMIT, NEW_COMMIT],
       'previous_round': {'comparison_sha256': sha(os.path.join(OLD, 'comparison.json')), 'verdicts': os.path.relpath(OLDV, '/work/_tensor/oro/private/oro'), 'verdicts_sha256': sha(OLDV)},
       'vocabulary': VOCAB, 'blocking_verdicts': sorted(BLOCKING),
       'vocabulary_note': 'R16 vocabulary; intended_r17_fix = an intended fix of this round.',
       'coverage': {'required': len(raw2), 'records': len(records), 'how': dict(how), 'previous_keys_gone': len(set(raw1) - set(raw2)),
                    'new_keys': len(set(raw2) - set(raw1))},
       'verdict_counts': dict(sorted(counts.items())), 'blocking_count': len(blocking), 'blocking': blocking,
       'disagreements_with_carry': disagreements,
       'scripts': {os.path.abspath(p): sha(p) for p in sorted(glob.glob(os.path.join(ROWS, '*.py')) + [os.path.abspath(__file__), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'candhash17.py')])},
       'records': records}
if os.path.exists(OUT):
    os.remove(OUT)
json.dump(out, open(OUT, 'x'), indent=1, default=str)
print(json.dumps({k: out[k] for k in ('coverage', 'verdict_counts', 'blocking_count')}, indent=1), len(disagreements), 'disagreements')
