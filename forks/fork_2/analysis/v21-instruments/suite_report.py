"""Compare two agents' offline suite outputs with crashes and unmet expectations shown apart: v21 instrument I12.

Why. suite_compare.sh (notes/fork2-v19-wesley-2026-12-14/scripts) marks a check "identical" when both outputs are
equal once the agent path is masked. Three checks crash on both arms and many exit 0 with unmet expectations, so
"47 of 50 identical" hides them (Kevin's Codex v20 review). The root cause: the comparison reads equality only, not
whether a check ran or met its expectations.

What it reports, for the outputs OUTDIR/NAME.CHECK.out that v20-prep/suite_all.sh writes (exit status last):
  - each check's state on each arm: crash (exit status not 0, or a traceback), retired (suite_registry.json), the
    expectations met ("passed X of Y", "FAILED", "passed"), and whether the two outputs are equal (path masked);
  - crashes that are not retired: a fault of the agent or of the check, to trace;
  - checks whose passed count falls from arm A to arm B, or below the registry's known count: to explain;
  - unmet expectations on arm B, known ones and new ones apart.
Exit status 1 if a check crashes on arm B and is not retired, or if a check is missing on either arm.

usage: python3 -I -B suite_report.py OUTDIR NAME_A AGENT_A NAME_B AGENT_B [--registry FILE]
"""
import glob
import json
import os
import re
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))


def read(path, agent):
    text = open(path, errors='replace').read()
    lines = [x for x in text.splitlines() if x.strip()]
    m = re.match(r'exit (-?\d+)$', lines[-1]) if lines else None
    code = int(m.group(1)) if m else None
    body = lines[:-1] if m else lines
    crash = code != 0 or 'Traceback (most recent call last)' in text
    reason = next((x.strip() for x in reversed(body) if re.match(r'\s*\w+(Error|Exception)\b', x)), '') if crash else ''
    score = re.findall(r'\bpassed (\d+) of (\d+)', text)
    met = (int(score[-1][0]), int(score[-1][1])) if score else None
    failed = bool(re.search(r'^\s*FAILED\b', text, re.M))
    masked = text.replace(agent, 'AGENT')
    last = (body[-1] if body else '').strip()[:100]
    return {'code': code, 'crash': crash, 'reason': reason[:160], 'met': met, 'failed': failed, 'masked': masked, 'last': last}


def unmet(r):
    return r['failed'] or (r['met'] is not None and r['met'][0] < r['met'][1])


def show(r):
    if r is None:
        return 'missing'
    if r['crash']:
        return f"CRASH (exit {r['code']}: {r['reason'] or 'no exception line'})"
    if r['met']:
        return f"{r['met'][0]} of {r['met'][1]}"
    return 'FAILED' if r['failed'] else r['last'][:60]


def main():
    args = sys.argv[1:]
    reg_path = args.pop(args.index('--registry') + 1) if '--registry' in args else os.path.join(HERE, 'suite_registry.json')
    args = [a for a in args if a != '--registry']
    out, na, pa, nb, pb = args[0], args[1], os.path.realpath(args[2]), args[3], os.path.realpath(args[4])
    reg = json.load(open(reg_path))
    retired, carried, known = reg.get('retired', {}), reg.get('not_carried', {}), reg.get('unmet_known', {})
    checks = sorted({os.path.basename(p)[len(n) + 1:-4] for n in (na, nb) for p in glob.glob(os.path.join(out, f'{n}.*.out'))})
    rows, faults, explain, new_unmet = [], [], [], []
    counts = {'equal': 0, 'different': 0, 'retired': 0, 'missing': 0}
    for c in checks:
        fa, fb = os.path.join(out, f'{na}.{c}.out'), os.path.join(out, f'{nb}.{c}.out')
        ra = read(fa, pa) if os.path.exists(fa) else None
        rb = read(fb, pb) if os.path.exists(fb) else None
        if ra is None or rb is None:
            counts['missing'] += 1
            faults.append(f'{c}: output missing for {na if ra is None else nb}')
            rows.append((c, 'MISSING', show(ra), show(rb)))
            continue
        same = ra['masked'] == rb['masked']
        if c in retired:
            counts['retired'] += 1
            rows.append((c, 'retired', show(ra), show(rb)))
            continue
        counts['equal' if same else 'different'] += 1
        rows.append((c, 'equal' if same else 'DIFFERENT', show(ra), show(rb)))
        if rb['crash']:
            faults.append(f"{c}: crashes on {nb} ({rb['reason'] or 'exit ' + str(rb['code'])})")
        if ra['met'] and rb['met'] and rb['met'][0] < ra['met'][0]:
            explain.append(f"{c}: passed {ra['met'][0]} → {rb['met'][0]} of {rb['met'][1]}")
        k = known.get(c)
        if k and rb['met'] and k[0] is not None and rb['met'][0] < k[0]:
            explain.append(f'{c}: passed {rb["met"][0]}, below the registry\'s {k[0]} of {k[1]}')
        if unmet(rb) and c not in known and c not in carried:
            new_unmet.append(f'{c}: {show(rb)}')
    print(f'{"check":24} {"outputs":10} {na:>24} | {nb}')
    for c, s, a, b in rows:
        print(f'{c:24} {s:10} {a[:24]:>24} | {b[:70]}')
    print(f"\nchecks {len(checks)}: equal {counts['equal']}, different {counts['different']}, retired {counts['retired']}, missing {counts['missing']}")
    print('\nretired (shown, not compared):')
    for c in sorted(retired):
        print(f'   {c}: {retired[c]}')
    print('\nnot carried since v12 (recorded, not gated):', ', '.join(sorted(carried)))
    print(f'\nunmet expectations on {nb}, known (suite_registry.json):', ', '.join(sorted(c for c in known if c in checks)))
    print(f'unmet expectations on {nb}, NOT known:', '; '.join(new_unmet) or 'none')
    print('\nto explain (a passed count fell):', '; '.join(explain) or 'none')
    print('faults (crash not retired, or output missing):', '; '.join(faults) or 'none')
    sys.exit(1 if faults else 0)


if __name__ == '__main__':
    main()
