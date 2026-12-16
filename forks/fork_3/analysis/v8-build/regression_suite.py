"""Run B's local test programs on the candidate. Keep every generated file outside Git.

The 99f901c77 probes label the candidate arm v6 or v7, depending on their
original review. This harness binds that arm to one checked candidate digest.
"""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

from regression_inputs import BASE, FORK, HISTORY, ROOT, YESTERDAY, digest, save

F = Path('forks/fork_3')
D = F / 'analysis/v7-build'
W = Path('notes/review-fork3-v4-wesley-2026-12-15')
X = Path('notes/review-fork3-v6-wesley-2026-12-15')
V3 = '58bf45d20fe4239af129956cb902f4f2ea54ed7846aea414fae63ce99bea037d'
B = HISTORY[7][2]
V4_PROBES = ('gate', 'gate-native', 'cart', 'swap', 'exclusions')
V6_PROBES = ('cart', 'cart-pending', 'cart-budget', 'approval', 'approval-retry', 'approval-exclusions')


def git(*args):
    return subprocess.check_output(['git', *map(str,args)], cwd=ROOT)


def archived(path):
    return git('show', f'{BASE}:{path}')


def materialize(work, candidate, sha):
    # All fixture-relative candidate paths resolve under this run's private mirror.
    def write(path, data):
        file = work / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(data)
    paths = [D / p for p in ('checks','probes','c3_labels/labels.jsonl','race_check')]
    paths.extend([F / f'analysis/v{i}-build/guard_fixtures_v{i}.py' for i in (3,4)])
    paths.extend([Path('forks/fork_2/checks/finish.py'),Path('forks/fork_2/analysis/v21-instruments/fixture_store.py'),
                  F/'analysis/v5-build/out/probes/cart.jsonl', F/'analysis/v6-build/c3_labels/labels.jsonl',
                  W/'scripts/exclusion_wordings.py',W/'scripts/exclusion_on_labels.py',
                  W/'out/absence_musts.out', X/'scripts/c0_direct.py',
                  Path('forks/fork_2/analysis/v21-instruments/out/r2_replies.txt')])
    for name in git('ls-tree','-r','--name-only',BASE,'--',*paths).decode().splitlines():
        content = archived(name)
        if '/probes/' in name:
            content = content.replace(B.encode(), sha.encode())
        write(name,content)
    write(F/'agent.py', candidate.read_bytes())
    for i in (4,5,6):
        path = F / f'agent_v{i}.py'
        write(path, archived(path))
        assert digest(work/path) == HISTORY[i][2]
        write(path.with_suffix('.json'),archived(path.with_suffix('.json')))
    write(F/'agent_v3.py', git('show', '9b48e488a:forks/fork_3/agent.py'))
    assert digest(work/F/'agent_v3.py') == V3
    assert digest(work/F/'agent.py') == sha
    for folder in ('notes/qualifying-replica','tests'):
        (work/folder).symlink_to(ROOT/folder, target_is_directory=True)
    save(work/'inputs.json',{str(p.relative_to(work)):digest(p) for p in sorted(work.rglob('*'))
                             if p.is_file()})


def tasks():
    agent, v3, v5 = [F / name for name in ('agent.py','agent_v3.py','agent_v5.py')]
    jobs = {}
    for i in (3,4):
        jobs[f'guard_fixtures_v{i}_on_v6.out'] = (F/f'analysis/v{i}-build/guard_fixtures_v{i}.py',agent)
    for n in V4_PROBES:
        jobs[f'probes4/{n}.jsonl'] = (D/f'probes/{n}-v4review-on-v6.py',v3)
    for n in V6_PROBES:
        jobs[f'probes6/{n}.txt'] = (D/f'probes/{n}-v6review-on-v7.py',)
    for n in ('receipts','retry','approval','exclusions'):
        jobs[f'probes/{n}.jsonl'] = (D/f'probes/{n}-Codex-on-v6.py',)
    jobs.update({
        'probes/plan-probes.txt':(D/'probes/plan-probes-Codex-on-v6.py',),
        'probes/whole_cart_probe.out':(D/'probes/whole_cart_probe-on-v6.py',),
        'c3_labels_check.out':(D/'checks/c3_labels_check.py',v5,agent),
        'c3_cola_check.out':(D/'checks/c3_cola_check.py',v5,agent),
        'exclusion_wordings_v6.out':(W/'scripts/exclusion_wordings.py',agent,v3,W/'out/absence_musts.out'),
        'exclusion_on_labels_v6.out':(W/'scripts/exclusion_on_labels.py',agent,v3,YESTERDAY/'f3v4'),
        'c2_replies_check.out':(D/'checks/c2_replies_check.py',agent),
        'x1_probe.out':(D/'probes/x1_probe-on-v7.py',),
        'c0_on_labels.out':(D/'checks/c0_on_labels_v7.py',agent,YESTERDAY/'f3v6-j5'),
        'c0_direct.out':(X/'scripts/c0_direct.py',agent),
        'receipt_race_check.out':(D/'race_check/receipt_race_check.py',agent,v5),
    })
    return jobs


def checks(folder, parity, fixtures_only=False):
    result = {}
    def check(label, ok):
        assert label not in result
        result[label] = bool(ok)

    def report(name):
        return (folder/name).read_text()

    def jsonl(name):
        return [json.loads(line) for line in report(name).splitlines() if line]

    for name, count in [('guard_fixtures_v3_on_v6.out',42), ('guard_fixtures_v4_on_v6.out',24),
                        ('checks_v6.out',69), ('b_fixtures_check.out',73)]:
        text = report(name)
        bad = [line for line in text.splitlines() if line.startswith('BAD')]
        allowed = ['BAD A2: cart_took, a removal is taken without the line in the answer']
        check(name, (not bad or count == 24 and bad == allowed)
              and f'passed {count-len(bad)} of {count}' in text
              and len(re.findall(r'^ok ',text,re.M)) == count-len(bad))
    carts = [json.loads(line[2:]) for line in report('probes6/cart.txt').splitlines() if line.startswith('7 ')]
    for case in ('unrelated','duplicate'):
        row, = [r for r in carts if r['case'] == case]
        held = [{i:n for i,n in m.items() if n>0} for m in row['bought']]
        target = {'B100':1, 'C200':1}
        if parity:
            ok = held == [{**target,'X300':1}]
        else:
            ok = held in ([], [target]) or case == 'duplicate' and held == [{'B100':1,'X300':1}]
        check('additional ' + case,ok and bool(row['actions']))

    test = report('x1_probe.out').split('=== candidate: forks/fork_3/agent.py')
    check('X1 4/4',len(test)==2 and test[-1].count('bought True')==4 and 'bought False' not in test[-1])
    c2 = report('c2_replies_check.out')
    check('C2 yes 34/34', "('yes', True): 34" in c2 and 'yes replies C2 would not accept: 0' in c2)
    check('C0 direct','_v16_limit_state' in report('c0_direct.out'))
    c0 = report('c0_on_labels.out')
    check('C0 labels', 'label correct    :  113 listings; C0 would block 0' in c0 and
          'label not correct:  133 listings; C0 would block 2' in c0)
    check('C3 labels', 'forks/fork_3/agent.py: excluded accepted 2 of 52; allowed accepted 73 of 79'
          in report('c3_labels_check.out'))
    cola = report('c3_cola_check.out').split('forks/fork_3/agent.py')
    check('C3 pack',len(cola)==2 and cola[-1].count("'multipack': '0 of 41', '6-pack': '0 of 3', 'single (consistent)': '26 of 26'")==3)
    check('exclusion wording','has the excluded thing 755 (accepted v3 0, v4 0)' in report('exclusion_wordings_v6.out'))
    labels = report('exclusion_on_labels_v6.out')
    check('exclusion labels','label correct     v3 no    v4 fills: 11' in labels and 'label not correct v3 no    v4 fills: 3' in labels)
    text = report('probes/whole_cart_probe.out').split('=== v6: forks/fork_3/agent.py')
    check('whole cart',len(text)==2 and text[-1].count('taken = True')==2 and
          text[-1].count("bought [{'C200': 2, 'B100': 1}]")==3 and text[-1].count('finished True')==2)
    # Compare outcomes by fixture identity. Calls may change after a correction.
    for name,key in [('receipts','bought'),('retry','purchased')]:
        file = f'probes/{name}.jsonl'
        expected = [json.loads(line) for line in archived(D/'out'/file).splitlines()]
        actual = jsonl(file)
        check(name+' coverage',len(actual)==len(expected) and bool(actual))
        for idx,(left,right) in enumerate(zip(expected,actual)):
            check(f'{name} {idx}',all(right.get(k)==v for k,v in left.items() if k not in ('v4','v5','v6'))
                  and left['v6'][key]==right['v6'][key])
    for name in ('approval','exclusions'):
        file = f'probes/{name}.jsonl'
        expected = [json.loads(line) for line in archived(D/'out'/file).splitlines()]
        actual = jsonl(file)
        check(name+' coverage',len(actual)==len(expected) and bool(actual))
        if name == 'approval':
            check('approval outcomes',[(r['case'],r['unauthorized'],'order' in r['store']) for r in actual]==
                  [(r['case'],r['unauthorized'],'order' in r['store']) for r in expected])
        else:
            check('exclusion outcomes',[r.get('v6',{}).get('ordered') for r in actual]==
                  [r.get('v6',{}).get('ordered') for r in expected])
    if fixtures_only:
        return result
    race = json.loads(report('receipt_race_check.out'))
    for key,value in {'additions':40845,'additions, positive':40805,'v5 refuses a store-taken addition':1542,
                      'v6 taken (store-taken additions)':40805,'   exact: v6 taken with the exact map':12345,
                      'repeated-id writes answered with the last rows':1307,'   repeated: v6 taken':1307,
                      'additions, no positive evidence':40}.items():
        check(key,race['tally'].get(key)==value)
    check('exact writes',not race['other_bad'] and not race['exact_bad'])
    check('partial removals',len(race['partial'])==32 and all(r[0]=='taken' for r in race['partial']))
    check('zero positives among 40 uncertain',len(race['failures'])==40 and
          all(r[1] in ('unknown','refused') for r in race['failures']))
    return result


def suite(candidate, sha, out, parity, jobs, fixtures_only=False):
    work = out/'mirror'
    materialize(work,candidate,sha)
    folder = work/D/'out'
    folder.mkdir()
    run_info = {}

    def run(job):
        name, args = job
        destination = folder/name
        destination.parent.mkdir(exist_ok=True,parents=True)
        cwd=work
        if name == 'receipt_race_check.out':
            cwd=ROOT.parents[1]
            args=(Path(__file__).with_name('regression_receipts.py'),
                  *(work / a for a in args),sha,str(jobs))
        with destination.open('w') as stream, Path(str(destination)+'.err').open('w') as err:
            result = subprocess.run([sys.executable,'-I','-B',*args],cwd=cwd,stdout=stream,
                                    stderr=err,timeout=3000)
        run_info[name]=dict(status=result.returncode,output=digest(destination),program=digest(cwd/args[0]))
        if result.returncode or not destination.stat().st_size:
            print(name, 'incomplete', Path(str(destination)+'.err').read_text()[-500:],flush=True)
        else:
            print(name,'complete',flush=True)
    before=tasks()
    if fixtures_only:
        del before['receipt_race_check.out']
    after={'checks_v6.out':(D/'checks/checks_v6.py',),'b_fixtures_check.out':(D/'checks/b_fixtures_check.py',)}
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        list(pool.map(run, list(before.items())[::-1]))
        list(pool.map(run,after.items()))
    assert digest(work/F/'agent.py') == sha
    errors = [name for name,info in run_info.items() if info['status'] or not (folder/name).stat().st_size]
    save(out/'programs.json',run_info)
    if errors:
        raise RuntimeError(f'Incomplete program outputs {errors}')
    outcomes=checks(folder,parity,fixtures_only)
    save(out/'suite.json',dict(sha256=sha, parity=parity, fixtures_only=fixtures_only, checks=outcomes, programs=run_info))
    return [k for k,v in outcomes.items() if not v]

