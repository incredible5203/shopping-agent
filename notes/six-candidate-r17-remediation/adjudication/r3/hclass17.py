"""Scratch (R17 r3): classify each historical invocation that did not carry byte-identically from round 2.
For each: is the paired `comparison` (control-vs-current episode diffs) identical to round 2 after identity/hash
normalization? are the process outcomes unchanged? and is every round-2 -> round-3 current-console difference a volatile
or provenance field? Volatile: request/prompt byte counts, cpu/elapsed timings, cost estimates derived from byte counts,
candidate-file sizes/sha, code-similarity ratios between candidate files. Prints the unexplained lines.
usage: hclass17.py OLD_RUN NEW_RUN CARRY_PROBE.json HEPDIFF.json OUT.json"""
import json, re, sys
OLD, NEW, PROBE, HEP, OUT = sys.argv[1:6]
sys.path.insert(0, '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r3')
VER = re.compile(r'\b(verification_fsm|obligation_graph|constraint_table|basket_frontier|orchestrator|transaction_workflow)\.v\d+')
HASHES = {'6273f2c8e9e15f1cc5d4cecb3f1371d3912634b0fedbb5f5161c475bcaeb7421': 'S0-SHA', '5b9e9c5ac1a4d0fe6691dd1f091453dd4639f0af43bc424ad71084e8af4f21f3': 'S0-SHA',
          '6104beaa0481ba5b8259141d00050f571b30b83512b03839dd5c1b9c00fefe48': 'M1-SHA', 'fb0009fda0509573ab678048241365ecf0bdc1287cf2b4d08db1bd9eedcdcd3d': 'M1-SHA'}
HASHES.update({k[:8]: v + '8' for k, v in list(HASHES.items())})
HRX = re.compile('|'.join(sorted(HASHES, key=len, reverse=True)))
norm = lambda s: HRX.sub(lambda m: HASHES[m.group(0)], VER.sub(r'\1.vX', s))
VOL = [re.compile(p) for p in (
    r'(total_bytes|mean_bytes|max_bytes|bytes|max_planner_request_bytes|req_bytes total|total|max|mean|planner mean|out_bytes\(planner\) mean|first/last)[=:"\s]+[\d/ ]+',
    r'cpu=[\d.]+s', r'total_cpu=[\d.]+s', r'"elapsed_seconds": [\d.e-]+', r'est \$[\d.]+-[\d.]+', r'context bytes first/last=\d+/\d+',
    r'(containment|jaccard|prompt_char_overlap) [\d./]+', r"'success', \d+\)", r' 0\.\d\b', r'sha256=\S+', r'\b\d+ bytes\b')]
def vol(l):
    for rx in VOL:
        l = rx.sub('<V>', l)
    return l
c1 = {r['key']: r for r in json.load(open(OLD + '/comparison.json'))['records']}
c2 = {r['key']: r for r in json.load(open(NEW + '/comparison.json'))['records']}
probe = json.load(open(PROBE)); hep = json.load(open(HEP))
res = {}
for r in probe['records']:
    if r['verdict'] != 'unresolved':
        continue
    k = r['node']; a, b = c1[k], c2[k]; h = hep[k]
    cmp_same = norm(json.dumps(a.get('comparison'), sort_keys=True)) == norm(json.dumps(b.get('comparison'), sort_keys=True))
    proc_same = [a['sides'][s].get('process_outcome') for s in ('control', 'current')] == [b['sides'][s].get('process_outcome') for s in ('control', 'current')]
    unexplained = {}
    for kd, ls in (h.get('console_diff') or {}).items():
        minus = [vol(l[1:]) for l in ls if l.startswith('-')]; plus = [vol(l[1:]) for l in ls if l.startswith('+')]
        um = [x for x in minus if x not in plus]; up = [x for x in plus if x not in minus]
        if um or up:
            unexplained[kd] = {'-': um[:12], '+': up[:12]}
    res[k] = {'index': h['index'], 'script': h['script'], 'arguments': h['arguments'], 'hep_class': h['class'], 'comparison_same_as_round2': cmp_same,
              'process_same': proc_same, 'episode_diffs_vs_round2': h.get('episode_diffs'), 'control_unchanged': h.get('control_unchanged'),
              'unexplained_console': unexplained, 'old_required': h['old_required'], 'category': b['category']}
json.dump(res, open(OUT, 'w'), indent=1)
from collections import Counter
print(Counter((v['hep_class'], v['comparison_same_as_round2'], bool(v['episode_diffs_vs_round2']), bool(v['unexplained_console'])) for v in res.values()))
for k, v in sorted(res.items(), key=lambda kv: kv[1]['index']):
    if v['unexplained_console'] and not v['episode_diffs_vs_round2']:
        print('##', v['index'], v['script'][-60:], v['arguments'][:3], 'cmp_same=', v['comparison_same_as_round2'])
        for kd, u in v['unexplained_console'].items():
            for x in u['-'][:4]: print('   -', x[:250])
            for x in u['+'][:4]: print('   +', x[:250])
