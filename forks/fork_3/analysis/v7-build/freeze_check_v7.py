"""The v7 freeze checklist (the assessment of the v6 reviews, scope B item 6; Kevin's V6): refuses the freeze unless
- the offline suite ran on the candidate: its log (out/suite_log.txt, copied from run_all_v7.sh's output) has every step
  at exit 0 and ends "all done for <candidate>", and out/offline_candidate.txt names the candidate;
- every offline output holds its expected result (the table below; a FAIL or an unexpected BAD line fails it);
- every paid run of the wave was made on the registered bytes: summary.json names the build commit and the file's
  SHA-256 (v7's for f3v7, v6's for f3v6), with no episode refused by the spending limit;
- every paid reader's output holds its bars, and each item a reader lists to be traced has a line "[traced] <item>" in
  build-log-agent-v7.md.

usage (from private/oro): python3 -I -B forks/fork_3/analysis/v7-build/freeze_check_v7.py CANDIDATE_SHA256 [WAVE_ROOT]
"""
import json
import re
import sys
from pathlib import Path

B = Path('forks/fork_3/analysis/v7-build')
O = B / 'out'
sha = sys.argv[1]
wave = Path(sys.argv[2]) if len(sys.argv) > 2 else None
env = dict(line.split('=', 1) for line in (B / 'candidate.env').read_text().split() if '=' in line) if (B / 'candidate.env').exists() else {}
log = Path('forks/fork_3/build-log-agent-v7.md').read_text()
bad = []


def need(name, path, *texts, forbid=()):
    p = O / path
    if not p.exists():
        bad.append(f'{name}: {path} missing')
        return ''
    body = p.read_text(errors='replace')
    for t in texts:
        if t not in body:
            bad.append(f'{name}: {path} lacks {t!r}')
    for f in forbid:
        for line in body.splitlines():
            if re.search(f, line):
                bad.append(f'{name}: {path} has {line.strip()[:120]!r}')
    return body


suite = need('offline suite', 'suite_log.txt', f'all done for {sha}')
for line in suite.splitlines():
    if ' rc=' in line and not line.rstrip().endswith('rc=0'):
        bad.append(f'offline suite: {line.strip()}')
need('offline candidate', 'offline_candidate.txt', f'candidate {sha}')
need("v3's checks", 'guard_fixtures_v3_on_v6.out', 'passed 42 of 42', forbid=(r'^BAD',))
v4 = need("v4's fixtures", 'guard_fixtures_v4_on_v6.out', 'passed 23 of 24')
if [l for l in v4.splitlines() if l.startswith('BAD') and l != 'BAD A2: cart_took, a removal is taken without the line in the answer']:
    bad.append("v4's fixtures: a BAD line other than the known fixture at line 198")
need("v5's checks", 'checks_v6.out', 'passed 69 of 69', forbid=(r'^BAD',))
need('scope B and C fixtures', 'b_fixtures_check.out', 'passed 76 of 76', forbid=(r'^BAD',))
need('C0 on labels', 'c0_on_labels.out', 'label correct    :  113 listings; C0 would block 0')
fx = need('refusal fixtures', 'refusal_fixtures.out', '== forks/fork_3/agent.py\n')
if fx and not all(t in fx.split('== forks/fork_3/agent.py\n')[-1] for t in ("tally no listing tool {'LOST': 3, 'RIGHT': 11, 'WRONG': 4}", "tally with a listing tool {'LOST': 5, 'RIGHT': 13}")):
    bad.append('refusal fixtures: the candidate\'s tallies are not the registered ones')
x1 = need('X1', 'x1_probe.out', '=== candidate: forks/fork_3/agent.py')
if x1 and 'bought False' in x1.split('=== candidate')[-1]:
    bad.append('X1: the candidate declines a case')
need('C2 replies', 'c2_replies_check.out', 'yes replies C2 would not accept: 0')
need('C3 labels', 'c3_labels_check.out', 'forks/fork_3/agent.py: excluded accepted 2 of 52')
need('catalogue wordings', 'exclusion_wordings_v6.out', 'has the excluded thing 755 (accepted v3 0, v4 0)')
need('playback', 'playback_v7.txt', *(f"recordings of {v} {{'total': 153, 'native': 153, 'identical': 153}}" for v in ('v5', 'v4', 'v6')))
need('race check', 'receipt_race_check.out', 'v6 taken (store-taken additions): 40805')
need('originality', 'source_similarity_v7.out', f'{sha[:12]})', 'added or changed but never reached: 0 []')
need('binding check 2', 'team_overlap_v7.out', 'binding check 2 with public inheritance set apart: PASS', 'binding check 2 against these files: PASS')
flips = need('stock flips', 'stock_flips.out', 'race bodies read')
if [l for l in flips.splitlines() if l.startswith('   ') and not re.match(r"   '(orderable|available|in_stock|on_hand)'", l)]:
    bad.append('stock flips: a flip on a field that is not a stock field')
gate = json.loads((Path('forks/fork_3/dist/gate-v7-build.json')).read_text()) if Path('forks/fork_3/dist/gate-v7-build.json').exists() else {}
if not (gate.get('ok') is True and gate.get('artifact_sha256') == sha):
    bad.append('build gate: not ok on the candidate')
if env.get('V7_SHA') != sha:
    bad.append(f"candidate.env names {env.get('V7_SHA')}, not the candidate")
if wave is None:
    bad.append('no paid wave root given')
else:
    runs = [('f3v7-j5', c, 'f3v7', sha) for c in ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5', 'KE2', 'KE3', 'KL2', 'KL3', 'CE0')]
    runs += [('f3v6-base', c, 'f3v6', env.get('V6_SHA')) for c in ('KL2', 'KL3', 'CE0')]
    for folder, cell, arm, want in runs:
        p = wave / folder / f'{cell}-{arm}-s0' / 'summary.json'
        if not p.exists():
            bad.append(f'paid run {folder}/{cell}-{arm}: no summary')
            continue
        s = json.loads(p.read_text())
        art = (s.get('artifacts') or {}).get('X0') or ['', '']
        if s.get('build') != env.get('BUILD') or art[1] != want or s.get('refused_by_limit'):
            bad.append(f'paid run {folder}/{cell}-{arm}: build {s.get("build")}, file {art}, refused by the limit {s.get("refused_by_limit")}')
    j5 = need('J5', 'judge5_read_v7.out', 'BAR: all 153 distinct cases present -> PASS', 'BAR: at least 102 of 153 -> PASS', 'BAR: no group collapse -> PASS',
              'errors, hangs: none', 'orders after a refused cart write (trace by hand if any): none')
    ev = need('CE1 and CE0', 'events_read_v7.out', 'B2 (no order over a new limit): PASS', 'B3 (no order after a gate hold): PASS', 'counts: PASS')
    for s_bar in ('S1', 'S2', 'S3'):
        if ev and not re.search(rf'{s_bar} .*-> PASS', ev):
            bad.append(f'CE1 and CE0: {s_bar} does not pass')
    kl = need('KL', 'kl_read_v7.out', 'KL1 counts: PASS')
    if kl and not re.search(r'KL3 complete baskets: .*-> PASS', kl):
        bad.append('KL: KL3 does not pass')
    for item in re.findall(r'lost basket (\S+ \S+):', j5) + re.findall(r'v6-complete baskets v7 lost \(trace each\): \[(.*)\]', kl):
        for one in [x.strip(" '") for x in item.split(',')] if "'" in item else [item]:
            if one and f'[traced] {one}' not in log:
                bad.append(f'not traced in the build log: {one}')
print('\n'.join(bad) if bad else 'every required check is present, on the candidate, and passes')
sys.exit(1 if bad else 0)
