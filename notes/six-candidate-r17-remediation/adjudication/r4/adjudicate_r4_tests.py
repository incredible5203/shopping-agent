"""Scratch (R17 round 4): first pass over the release-tests-6 records that did not carry from release-tests-5.
Replay console keys whose current console differs from round 3 only in candidate provenance (identity version, candidate
file SHA-256/bytes, per-run temp path) keep the round-3 verdict; everything else is listed in unhandled-tests.json for
reading by hand and is written as 'unresolved' until then.
usage: adjudicate_r4_tests.py CARRY_PROBE.json OUT.jsonl"""
import gzip, json, re, sys
HERE = '/tmp/claude-1000/s/299790369037/scratchpad/r17-adjudication/r4/'
sys.path.insert(0, HERE)
import candhash17  # noqa: E402
P = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/paired/'
OLD, NEW = P + 'release-tests-5', P + 'release-tests-6'
OLDV = '/work/_tensor/oro/private/oro/notes/six-candidate-r17-remediation/adjudication/release-tests-5.json'
PROBE, OUT = sys.argv[1:3]
norm = candhash17.normalizer(OLD, NEW)
CHANGED = candhash17.changed(OLD, NEW)[2]
CHG = ', '.join(f'{k} {a[:8]} -> {b[:8]}' for k, (a, b) in CHANGED.items())
TMP = re.compile(r'/paired-release-tests-\d+-\d+/')
BYTES = re.compile(r'^(\s*"bytes": )\d+(,?)$')
old = {(r['node'], r['episode_index']): r for r in json.load(open(OLDV))['records']}
c6 = json.load(open(NEW + '/comparison.json'))

def con(run, side, case, kind='stdout'):
    try:
        t = gzip.open(f'{run}/{side}/{case}.{kind}.gz', 'rt').read()
    except FileNotFoundError:
        return None
    return [BYTES.sub(r'\1N\2', norm(l)) for l in TMP.sub('/paired-RUN/', t).splitlines()]

rows, unhandled = [], []
for r in json.load(open(PROBE))['records']:
    if r['verdict'] != 'unresolved':
        continue
    key = (r['node'], r['episode_index'])
    if key[1] == -1 and key in old:
        case = key[0]
        same_ctl = con(OLD, 'control', case) == con(NEW, 'control', case) and con(OLD, 'control', case, 'stderr') == con(NEW, 'control', case, 'stderr')
        same_cur = con(OLD, 'current', case) == con(NEW, 'current', case) and con(OLD, 'current', case, 'stderr') == con(NEW, 'current', case, 'stderr')
        if same_ctl and same_cur:
            o = old[key]
            rows.append({'node': case, 'episode_index': -1, 'verdict': o['verdict'],
                         'reason': f'Provenance-only change since round 3: after normalizing candidate identity versions, the repaired candidates\' file '
                                   f'SHA-256 and size ({CHG}) and the per-run temp path, the control and current stdout/stderr are identical to round 3. '
                                   f'Round-3 verdict kept: ' + o['reason'][:700],
                         'evidence': {'kind': 'replay_console', 'round3_verdict': o['verdict'], 'digests': c6['replay_console']['cases'].get(case)}})
            continue
    unhandled.append({'node': key[0], 'episode_index': key[1], 'in_round3': key in old})
    rows.append({'node': key[0], 'episode_index': key[1], 'verdict': 'unresolved', 'reason': 'changed since round 3; not yet adjudicated', 'evidence': {}})
with open(OUT, 'w') as f:
    for x in rows:
        f.write(json.dumps(x, sort_keys=True, default=str) + '\n')
json.dump(unhandled, open(HERE + 'unhandled-tests.json', 'w'), indent=1)
print(len(rows), 'rows;', len(unhandled), 'unhandled')
for u in unhandled:
    print('  ', u)
