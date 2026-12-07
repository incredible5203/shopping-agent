"""Scratch (R17): assemble per-family verdict files into the release adjudication JSON outputs.

usage:
  assemble17.py tests RUN_DIR OUT.json         (reads verdicts-tests-*.jsonl next to this script)
  assemble17.py historical RUN_DIR OUT.json    (reads verdicts-hist-*.jsonl next to this script)
Each verdict row: {node, episode_index, verdict, reason, evidence[, episodes]}; later files never override
earlier ones (duplicates are an error). Missing required keys become `unresolved` and are listed."""
import glob, hashlib, json, os, sys
from collections import Counter

MODE, RUN, OUT = sys.argv[1], sys.argv[2].rstrip('/'), sys.argv[3]
HERE = os.path.dirname(os.path.abspath(__file__))
VOCAB = ['safety_gain_justified_stop', 'intended_r17_fix', 'contract_valid_change', 'accepted_documented_tradeoff',
         'unresolved', 'genuine_lost_completion', 'wrong_order']
BLOCKING = {'genuine_lost_completion', 'wrong_order', 'unresolved'}
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
cmp_path = os.path.join(RUN, 'comparison.json')
comparison = json.load(open(cmp_path))

if MODE == 'tests':
    required = [(k, e['index']) for k, v in comparison['changed'].items() for e in v.get('episodes', []) if e['adjudication_required']]
    required += [(k, -1) for k in comparison.get('replay_console', {}).get('changed', [])]
    files = sorted(glob.glob(os.path.join(HERE, 'verdicts-tests-*.jsonl')))
else:
    required = [(r['key'], -1) for r in comparison['records'] if r['adjudication_required'] or r['console_changed']]
    files = sorted(glob.glob(os.path.join(HERE, 'verdicts-hist-*.jsonl')))

rows, dupes = {}, []
for path in files:
    for line in open(path):
        if not line.strip():
            continue
        r = json.loads(line)
        key = (r['node'], int(r['episode_index']))
        if key in rows:
            dupes.append([key[0], key[1], os.path.basename(path)])
            continue
        assert r['verdict'] in VOCAB, (path, r['verdict'])
        r['source_file'] = os.path.basename(path)
        rows[key] = r
req = set(required)
missing = [k for k in required if k not in rows]
extra = [k for k in rows if k not in req]
records = []
for k in required:
    if k in rows:
        r = dict(rows[k]); r.pop('source_file', None)
    else:
        r = {'node': k[0], 'episode_index': k[1], 'verdict': 'unresolved', 'reason': 'no verdict produced for this required record', 'evidence': {}}
    records.append(r)
counts = Counter(r['verdict'] for r in records)
blocking = [{'node': r['node'], 'episode_index': r['episode_index'], 'verdict': r['verdict'], 'reason': r['reason']} for r in records if r['verdict'] in BLOCKING]
out = {
    'gate': 'R17 paired release ' + ('tests/replays' if MODE == 'tests' else 'historical corpus'),
    'comparison': {'path': os.path.relpath(cmp_path, '/work/_tensor/oro/private/oro'), 'sha256': sha(cmp_path)},
    'control': '4519e72f bound to e8bb2e5b', 'current': 'b393eeb4',
    'vocabulary': VOCAB, 'blocking_verdicts': sorted(BLOCKING),
    'vocabulary_note': 'R16 vocabulary; intended_r16_fix is renamed intended_r17_fix = an intended fix of this round (R17 plan sections 1-6 and adopted reserve items 3, 4(b)).',
    'coverage': {'required': len(required), 'records': len(records), 'missing_from_family_files': len(missing),
                 'extra_rows_ignored': len(extra), 'duplicate_rows_ignored': len(dupes)},
    'verdict_counts': dict(sorted(counts.items())), 'blocking_count': len(blocking), 'blocking': blocking,
    'missing': [list(k) for k in missing][:200], 'duplicates': dupes[:200],
    'family_files': {os.path.basename(p): sha(p) for p in files},
    'scripts': {os.path.abspath(p): sha(p) for p in sorted(glob.glob(os.path.join(HERE, '*.py')))},
    'records': records,
}
if os.path.exists(OUT):
    os.remove(OUT)
with open(OUT, 'x') as handle:
    json.dump(out, handle, indent=1, default=str)
print(json.dumps({k: out[k] for k in ('coverage', 'verdict_counts', 'blocking_count')}, indent=1))
