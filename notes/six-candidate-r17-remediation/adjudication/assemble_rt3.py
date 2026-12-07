"""Scratch (R17): carry release-tests-2 verdicts to release-tests-3 where the raw episode record (or the replay console
digest pair) is byte-identical, take the re-adjudicated r17-assessment-single rows from verdicts-tests3-assessment.jsonl,
and write the release-tests-3 verdict JSON covering exactly release-tests-3's flagged set. Anything else -> unresolved.
usage: assemble_rt3.py RT2_DIR RT3_DIR OUT.json"""
import glob, hashlib, json, os, sys
from collections import Counter

RT2, RT3, OUT = sys.argv[1].rstrip('/'), sys.argv[2].rstrip('/'), sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
VOCAB = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff',
         'unresolved', 'genuine_lost_completion', 'wrong_order']
BLOCKING = {'genuine_lost_completion', 'wrong_order', 'unresolved'}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
c2 = json.load(open(os.path.join(RT2, 'comparison.json')))
c3 = json.load(open(os.path.join(RT3, 'comparison.json')))


def raw(c):
    return {(k, e['index']): json.dumps(e, sort_keys=True) for k, v in c['changed'].items() for e in v.get('episodes', []) if e['adjudication_required']}


raw2, raw3 = raw(c2), raw(c3)
cons2, cons3 = c2['replay_console']['cases'], c3['replay_console']['cases']
rt2_rows = {}
for path in sorted(glob.glob(os.path.join(HERE, 'verdicts-tests-*.jsonl'))):
    for line in open(path):
        r = json.loads(line)
        rt2_rows[(r['node'], int(r['episode_index']))] = r
assess = {}
for line in open(os.path.join(HERE, 'verdicts-tests3-assessment.jsonl')):
    r = json.loads(line)
    assess[(r['node'], int(r['episode_index']))] = r
required = list(raw3) + [(k, -1) for k in c3['replay_console']['changed']]
records, how = [], Counter()
for key in required:
    node, idx = key
    if key in assess:
        r = dict(assess[key]); r.setdefault('evidence', {})['release_tests_2'] = 're-adjudicated on release-tests-3 (r17-assessment-single replay adapted; RT2 current side had a record error)'
        how['re-adjudicated (assessment replay)'] += 1
    elif idx != -1 and key in raw2 and raw2[key] == raw3[key] and key in rt2_rows:
        r = dict(rt2_rows[key]); r.setdefault('evidence', {})['release_tests_2'] = 'raw episode record byte-identical to release-tests-2; verdict carried'
        how['carried: episode record byte-identical'] += 1
    elif idx == -1 and node in cons2 and cons2[node] == cons3[node] and key in rt2_rows:
        r = dict(rt2_rows[key]); r.setdefault('evidence', {})['release_tests_2'] = 'control/current console digests identical to release-tests-2; verdict carried'
        how['carried: console digests identical'] += 1
    else:
        r = {'node': node, 'episode_index': idx, 'verdict': 'unresolved', 'reason': 'record differs from release-tests-2 and has no re-adjudication', 'evidence': {}}
        how['UNRESOLVED: differs, no verdict'] += 1
    assert r['verdict'] in VOCAB
    records.append(r)
assert len({(r['node'], r['episode_index']) for r in records}) == len(records) == len(required)
gone = sorted(set(raw2) - set(raw3))
counts = Counter(r['verdict'] for r in records)
blocking = [{'node': r['node'], 'episode_index': r['episode_index'], 'verdict': r['verdict'], 'reason': r['reason']} for r in records if r['verdict'] in BLOCKING]
out = {
    'gate': 'R17 paired release tests/replays, final run release-tests-3',
    'comparison': {'path': 'notes/six-candidate-r17-remediation/paired/release-tests-3/comparison.json', 'sha256': sha(os.path.join(RT3, 'comparison.json'))},
    'release_tests_2_comparison_sha256': sha(os.path.join(RT2, 'comparison.json')),
    'control': '4519e72f bound to e8bb2e5b', 'current': 'b393eeb4',
    'vocabulary': VOCAB, 'blocking_verdicts': sorted(BLOCKING),
    'vocabulary_note': 'R16 vocabulary; intended_r16_fix is renamed intended_r17_fix = an intended fix of this round.',
    'coverage': {'required': len(required), 'adjudication_required_episodes': len(raw3), 'console_keys': len(c3['replay_console']['changed']),
                 'how': dict(how), 'release_tests_2_keys_not_in_release_tests_3': len(gone),
                 'release_tests_2_keys_gone_sample': [list(k) for k in gone[:5]]},
    'verdict_counts': dict(sorted(counts.items())), 'blocking_count': len(blocking), 'blocking': blocking,
    'scripts': {os.path.abspath(p): sha(p) for p in sorted(glob.glob(os.path.join(HERE, '*.py')))},
    'inputs': {os.path.basename(p): sha(p) for p in sorted(glob.glob(os.path.join(HERE, 'verdicts-tests*.jsonl')))},
    'records': records,
}
if os.path.exists(OUT):
    os.remove(OUT)
json.dump(out, open(OUT, 'x'), indent=1, default=str)
print(json.dumps({k: out[k] for k in ('coverage', 'verdict_counts', 'blocking_count')}, indent=1))
