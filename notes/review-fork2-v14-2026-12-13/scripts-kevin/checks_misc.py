"""Assessment checks for the v14 reviews (each prints one block).

1. unfinished: train v3's race-52 runs that ended with no final order, against sasu_v8's runs of the same task, by
   validator.
2. silent_sources: in the paid smokes run64-run71, whether each `silent_search` event's requirement came from the
   request (the episode's brief) or not.
3. near_holds: `_near_holds` on the reviews' examples, v14's own function (loaded with the replay harness's stubbed
   proxy, no network).
4. message_budget: races 51 and 52, train against sasu_v8: runs leaving a shopper message unused (fewer messages than
   the task's most), messages that name no property, and property questions.

Usage: python3 -I checks_misc.py   (paths are absolute)
"""
import collections
import glob
import gzip
import json
import pickle
import sys

sys.dont_write_bytecode = True
FORK = '/work/_tensor/oro/private/oro/forks/fork_2'
sys.path.insert(0, FORK + '/analysis/tools')
sys.path.insert(0, FORK + '/analysis/e2-judge/replay')
RAW52 = '/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
RAW51 = '/work/_tensor/oro/harvest/race51-2026-12-12/raw'


def unfinished():
    import field_divergence as FD  # noqa: F401  (loader shared with the frozen tools)
    val = {}
    for f in glob.glob(RAW52 + '/race/*/*/problems.json.gz'):
        for g in (json.load(gzip.open(f, 'rt')).get('body') or {}).get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                val[it['episode_result_id']] = it.get('validator_hotkey', '')[:6]
    res = collections.defaultdict(list)
    eps = pickle.load(open('/tmp/claude-0/s/593366673341/scratchpad/e2rebuild/r52/eps52.pkl', 'rb'))
    for e in eps:
        b = e['body']
        if b and e['agent'] in ('train', 'sasu_v8'):
            res[(b['task_id'], e['agent'])].append((val.get(b['episode_result_id'], '?'), b['passed'], b['termination_code'], b['step_count']))
    print('== 1. train v3 runs with no final order (validator, passed, termination, steps)')
    for (t, a), xs in sorted(res.items()):
        if a != 'train':
            continue
        for x in xs:
            if x[2] not in ('placed_order', 'declined'):
                print('  ', t, x, '| sasu_v8:', res[(t, 'sasu_v8')])


def silent_sources():
    c = collections.Counter()
    for r in sorted(glob.glob(FORK + '/eval/run6[4-9]-*') + glob.glob(FORK + '/eval/run7[01]-*')):
        for f in glob.glob(r + '/events/*.json'):
            tr = json.load(open(f))
            tr = tr if isinstance(tr, list) else tr.get('trace') or []
            musts = {m for e in tr if e.get('kind') == 'brief' for it in e['brief'].get('items') or [] for m in it.get('musts') or []}
            for e in tr:
                if e.get('kind') == 'silent_search':
                    c[(r.split('/')[-1][:5], 'from the request' if e['need'] in musts else 'not in the request')] += 1
    print('== 2. silent_search events by requirement source:', dict(sorted(c.items())))


def near_holds():
    import harness as H
    m, _ = H.load(FORK + '/agent_v14.py')
    print('== 3. _near_holds(wanted, fact value), v14')
    for want, have in [('waterproof', 'Waterproof: No'), ('10', '10 oz'), ('leather', 'faux leather'), ('silk', 'silky'),
                       ('1000 watts', '10000 watts'), ('2.5', '256-bit aes'), ('2.5', '25°C to 70°C'), ('2.5', '3.5"'),
                       ('flashing', 'flashing'), ('no waterproof', 'no waterproof')]:
        print(f'   {want!r:16} vs {have!r:18} -> {m._near_holds(want, have)}')


def message_budget():
    import failure_mechanisms as FMOD
    import field_divergence as FD
    print('== 4. shopper messages, train against sasu_v8')
    for race, raw in (('51', RAW51), ('52', RAW52)):
        runs = FD.load(raw)
        most = collections.defaultdict(int)
        for r in runs:
            most[r['task']] = max(most[r['task']], len(r['pairs']))
        c = collections.Counter()
        for r in runs:
            if r['agent'] not in ('train', 'sasu_v8'):
                continue
            nonq = sum(1 for m, _ in r['pairs'] if not FMOD.asked(m))
            c[(r['agent'], 'runs leaving a message unused')] += len(r['pairs']) < most[r['task']]
            c[(r['agent'], 'messages naming no property')] += nonq
            c[(r['agent'], 'property questions')] += len(r['pairs']) - nonq
        print(f'   race {race}:', {f'{a}: {k}': v for (a, k), v in sorted(c.items())})


if __name__ == '__main__':
    unfinished()
    silent_sources()
    near_holds()
    message_budget()
