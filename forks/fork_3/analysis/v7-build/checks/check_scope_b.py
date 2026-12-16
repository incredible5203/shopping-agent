"""Verify the registered scope B fallback, offline. Run from private/oro.

python3 -I -B forks/fork_3/analysis/v7-build/checks/check_scope_b.py WAVE_B

WAVE_B contains the original B suite_log.txt, f3v7-j5 and the two saved
reader reports. The J5 baseline is archived v6. KL reuses C's paid v6 cells.
The comparison never reads C's candidate or its event scores. The decision to
invoke B and review of C's failed event bars belong in the build log.

The full check also requires the working and distribution files to be B.
--offline-only checks only the historical B evidence and cannot clear a freeze.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys


BUILD = '99f901c7723dcd7f43a7be5c23a94f64cfd9dcce'
SHA = '82d06256d5db31485807147eb9c9da1d1a682fd5d31a4d1799a1673ccb8fc61a'
BASE_SHA = 'a08512e5ed012e94ac81fba9d846eee48474a2b50d54966916d2698686380913'
J5_BUILD = 'fda55bff785ea5a71c79fffb8bdf6fcd611c7d49'
KL_BUILD = '2331ab1ef6e56e60916adb792c8bf5f15796cd58'
SUITE_SHA = '539ae765fd3792cc1336deb6c94a75bf501af4873c1e84ccf7b8304ebbb6b3c5'
FORK = Path('forks/fork_3')
D = FORK / 'analysis/v7-build'
J5 = ('A', 'B', 'C', 'D', 'K2', 'K3', 'K4', 'K5')
KL = ('KL2', 'KL3')


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def archive(path, build=BUILD):
    return subprocess.check_output(['git', 'show', f'{build}:{path}'])


def offline(suite):
    src = archive(FORK / 'agent.py')
    require(len(src) == 895199 and digest(src) == SHA and src == archive(FORK / 'dist/agent.py'), 'B source')
    src.decode('utf-8')
    gate = json.loads(archive(FORK / 'dist/gate-v7-build.json'))
    require(gate == json.loads(archive(D / 'out/gate_v7_build.out')) and gate['ok'] is True
            and gate['artifact_sha256'] == SHA and gate['artifact_bytes'] == len(src)
            and gate['size_ok'] and gate['agent_main'] and gate['similarity_ok']
            and not any(gate[k] for k in ('security_faults', 'identity_findings', 'explanatory_text', 'team_identity')),
            'B build gate')
    # The suite's raw shell log survived separately. Its digest fixes all 35 step names and their order.
    raw = suite.read_bytes()
    lines = raw.decode().splitlines()
    require(digest(raw) == SUITE_SHA and len(lines) == 36 and lines[-1] == f'all done for {SHA}'
            and all(line.endswith(' rc=0') for line in lines[:-1]), 'scope B suite log incomplete or changed')

    def need(file, *markers):
        text = archive(D / 'out' / file).decode()
        require(text and all(m in text for m in markers) and not re.search(r'^(?:FAIL|Traceback)', text, re.M),
                f'unexpected B result in {file}')
        return text

    need('offline_candidate.txt', f'candidate {SHA}')
    for file, passed, total in [('guard_fixtures_v3_on_v6.out', 42, 42), ('guard_fixtures_v4_on_v6.out', 23, 24),
                                ('checks_v6.out', 69, 69), ('b_fixtures_check.out', 73, 73)]:
        text = need(file, f'passed {passed} of {total}')
        known = ['BAD A2: cart_took, a removal is taken without the line in the answer'] if total == 24 else []
        require(len(re.findall(r'^ok ', text, re.M)) == passed and
                [x for x in text.splitlines() if x.startswith('BAD')] == known, f'unexpected fixture in {file}')
    for line in lines[:19]:
        need(line.removesuffix(' rc=0'))
    for probe in ('cart', 'cart-pending', 'cart-budget', 'approval', 'approval-retry', 'approval-exclusions'):
        need('probes6/' + probe + '.txt')
    need('c0_direct.out', '_v16_limit_state')
    need('c0_on_labels.out', 'label correct    :  113 listings; C0 would block 0',
         'label not correct:  133 listings; C0 would block 2')
    x1 = need('x1_probe.out', '=== candidate: forks/fork_3/agent.py').split('=== candidate:')[-1]
    require('bought False' not in x1 and x1.count('bought True') == 4, 'X1')
    need('c2_replies_check.out', "('yes', True): 34", 'yes replies C2 would not accept: 0')
    need('c3_labels_check.out', 'forks/fork_3/agent.py: excluded accepted 2 of 52; allowed accepted 73 of 79')
    cola = need('c3_cola_check.out', 'forks/fork_3/agent.py').split('forks/fork_3/agent.py')[-1]
    require(cola.count("'multipack': '0 of 41', '6-pack': '0 of 3', 'single (consistent)': '26 of 26'") == 3,
            'C3 pack checks')
    need('exclusion_wordings_v6.out', 'has the excluded thing 755 (accepted v3 0, v4 0)')
    need('exclusion_on_labels_v6.out', 'label correct     v3 no    v4 fills: 11', 'label not correct v3 no    v4 fills: 3')
    play = need('playback_v7.txt', *(f"recordings of {v} {{'total': 153, 'native': 153, 'identical': 153}}"
                                    for v in ('v4', 'v5', 'v6')))
    require('c0_faults_True' not in play, 'C0 blocked a recording')
    need('receipt_race_check.out', 'v6 taken (store-taken additions): 40805', 'additions, no positive evidence: 40',
         'store-taken writes whose answer shows the request, not taken by v6: 0', 'exact writes not taken exactly: 0')
    need('source_similarity_v7.out', f'{SHA[:12]})', '(changed logic or added): 58', 'added or changed but never reached: 0 []')
    need('team_overlap_v7.out', 'binding check 2 with public inheritance set apart: PASS',
         'binding check 2 against these files: PASS')
    print(f'B archive {BUILD}, {len(src)} bytes, SHA-256 {SHA}. All 35 suite steps exited zero.')
    print('Known v4 A2 fixture unchanged. Scope B passed 73/73. Playback reproduced 459/459 recordings.')


def verify_cells(candidate, j5_base, kl_base):
    # Reuse the raw-receipt, task, call, cost, replay, artifact, count and error checks of the v7 auditor.
    spec = importlib.util.spec_from_file_location('audit_wave', D / 'checks/audit_wave.py')
    audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(audit)
    audit.D = D.resolve()
    audit.FORK = FORK.resolve()
    audit.SHA = {'f3v6': BASE_SHA, 'f3v7': SHA}
    audit.OLD = J5_BUILD
    records, issues, spent = {}, [], 0.0
    for cell in J5 + KL:
        for arm in ('f3v6', 'f3v7'):
            old = arm == 'f3v6'
            historical = old and cell in J5
            root = (j5_base if historical else kl_base) if old else candidate
            build = (J5_BUILD if historical else KL_BUILD) if old else BUILD
            artifact = 'forks/fork_3/agent_v6.py' if old and not historical else 'forks/fork_3/agent.py'
            sha = BASE_SHA if old else SHA
            folder = root / f'{cell}-{arm}-s0'
            plan = json.loads((folder / 'plan.json').read_text())
            summary = json.loads((folder / 'summary.json').read_text())
            for doc in (plan, summary):
                require(doc['build'] == build and doc['artifacts'] == {'X0': [artifact, sha]}
                        and doc['dry'] is False and doc['per_episode_calls'] == 120
                        and doc['limit_usd'] == audit.LIMIT.get(cell, 1.0), f'{arm} {cell} build, file or limits')
            require(plan['workers'] == 1 and not summary['refused_by_limit'], f'{arm} {cell} worker or budget')
            audit.BUILD = build
            review = []
            rows, cost = audit.check_cell(root, arm, cell, historical, review)
            require(sorted(plan['jobs']) == sorted(['X0', task] for task in rows), f'{arm} {cell} jobs')
            records[arm, cell] = rows
            if not old:
                spent += cost
            for item in review:
                print('REVIEW', item)
                if not old and any(s in item for s in ('wall_seconds=', 'needs playback review',
                                                      'order with ', 'ordered following failed')):
                    issues.append(item)
        require(records['f3v6', cell].keys() == records['f3v7', cell].keys(), f'unpaired {cell}')
    print(f'20 verified cells. B paid-run total USD {spent:.6f}, excluding reused v6 baselines.')
    losses = {(cell, task) for cell in J5[4:] + KL for task, (won, _) in records['f3v6', cell].items()
              if won and not records['f3v7', cell][task][0]}
    return losses, issues


def readers(wave, j5_base, kl_base, losses):
    reports = {}
    for reader, base in [('judge5', j5_base), ('kl', kl_base)]:
        name = f'{reader}_read_v7'
        script = D / (name + '.py')
        require(script.read_bytes() == archive(script, KL_BUILD), f'changed registered reader {name}')
        body = subprocess.check_output([sys.executable, '-I', '-B', script, wave / 'f3v7-j5', 'f3v7', base, 'f3v6'])
        require(body == (wave / (name + '.out')).read_bytes(), f'stale or incomplete {name} report')
        reports[reader] = body.decode()
    j5, kl = reports['judge5'], reports['kl']
    for marker in ('BAR: all 153 distinct cases present -> PASS', 'BAR: at least 102 of 153 -> PASS',
                   'BAR: no group collapse -> PASS', 'errors, hangs: none', 'episodes over 300 s: none',
                   'orders after a refused cart write (trace by hand if any): none',
                   'ordered episodes whose gate gave a hold (trace by hand if any): none'):
        require(marker in j5, f'J5 failed or missing {marker}')
    require('KL1 counts: PASS' in kl and 'KL2 orders after a refused write (trace by hand): none' in kl
            and re.search(r'KL3 complete baskets: .* -> PASS;', kl), 'KL bar failed')
    match = re.search(r'v6-complete baskets v7 lost \(trace each\): (.+)$', kl, re.M)
    require(match, 'KL missing list of lost baskets')
    kl_lost = [] if match[1] == 'none' else ast.literal_eval(match[1])
    listed = set(re.findall(r'lost basket (\S+) (\S+):', j5)) | {tuple(item.split()) for item in kl_lost}
    require(listed == losses, 'listed losses differ from paired verdicts')
    for line in (j5 + kl).splitlines():
        if 'BAR:' in line or 'KL3 complete baskets:' in line or 'episodes above the ceiling' in line:
            print(line.strip())


def missing_traces(log, losses):
    # A C trace of the same task cannot clear B's gate.
    sections = re.split(r'(?m)^## ', log)
    body = '\n'.join(s for s in sections[1:] if re.match(r'Scope B evaluation\b', s, re.I))
    return [(cell, task) for cell, task in sorted(losses)
            if not re.search(r'(?m)^[ \t]*(?:[-*] )?\[traced\] ' + re.escape(f'{cell} {task}')
                             + r'(?=[.:\s])', body)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('wave', type=Path, help='local scope B wave directory')
    parser.add_argument('--j5-base', type=Path, help='historical v6 J5 directory')
    parser.add_argument('--kl-base', type=Path, help='v6 KL directory from the C wave')
    parser.add_argument('--offline-only', action='store_true', help='historical B evidence only')
    args = parser.parse_args()
    require(not sys.flags.optimize, 'run without Python optimization so replay assertions remain enabled')
    wave = args.wave.resolve()
    offline(wave / 'suite_log.txt')
    if args.offline_only:
        print('Archive only. Paid, trace and working file checks still required.')
        return 0
    j5_base = (args.j5_base or wave.parents[1] / 'anthony-2026-12-15/f3v6-j5').resolve()
    kl_base = (args.kl_base or wave.parent / 'f3v7/f3v6-base').resolve()
    for name in list(os.environ):
        if name.startswith(('PLAYBACK_', 'REPLICA_')):
            os.environ.pop(name)
    losses, issues = verify_cells(wave / 'f3v7-j5', j5_base, kl_base)
    readers(wave, j5_base, kl_base, losses)
    log = (FORK / 'build-log-agent-v7.md').read_text()
    for cell, task in missing_traces(log, losses):
        issues.append(f'need [traced] {cell} {task} under ## Scope B evaluation')
    files = [FORK / 'agent.py', FORK / 'dist/agent.py']
    if (FORK / 'agent_v7.py').exists():
        files.append(FORK / 'agent_v7.py')
    for path in files:
        if digest(path.read_bytes()) != SHA:
            issues.append(f'{path} does not match the B artifact')
    require(not issues, '\n'.join(issues))
    print(f'PASS scope B. J5 and KL passed, {len(losses)} lost baskets traced. No freeze or upload performed.')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError, IndexError, AssertionError, subprocess.CalledProcessError) as err:
        print('HOLD scope B', err)
        sys.exit(1)
