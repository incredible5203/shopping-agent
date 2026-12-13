"""not_the_best_option counts, train against sasu_v8, races 50-52: all runs, the shared validator, and task pairs on
the shared validator (how a sasu_v8 not-best compares with train's run of the same task, and the reverse).
Race 50's train (fork_2 v0) has no pick_swap (D1); races 51 (v8) and 52 (v13) have it.
Run: python3 -I -B not_best_pairs.py <harvest root>"""
import gzip, json, os, sys, collections
ROOT = sys.argv[1]
RACES = [('race50', 'race50-2026-12-11', 'raw', '06b1a93e-1129-7e5d-8000-8f587de472cd', None),
         ('race51', 'race51-2026-12-12', 'raw', '06b1c18e-4993-77b8-8000-9f3b3fb20d6a', '5CAQA'),
         ('race52', 'race52-2026-12-13', 'raw2', '06b1d546-b2a6-7e6d-8000-5092ead76fef', '5FRa6')]
SASU = '06b18422-cab0-7988-8000-c61201e76116'


def load(folder, raw, aid):
    rd = os.path.join(ROOT, folder, raw, 'race')
    out = {}
    for rid in os.listdir(rd):
        p = os.path.join(rd, rid, aid, 'problems.json.gz')
        if not os.path.exists(p):
            continue
        for g in json.load(gzip.open(p))['body']['generated_results']:
            for r in g['items']['items']:
                e = r['episode_result_id']
                f = json.load(gzip.open(os.path.join(ROOT, folder, raw, 'feedback', e[:2], e + '.json.gz')))['body']
                out[(r['item_id'], r['validator_hotkey'][:5])] = (bool(f.get('passed')), f.get('failure_category'))
    return out


for race, folder, raw, train, shared in RACES:
    t, s = load(folder, raw, train), load(folder, raw, SASU)
    nb = lambda d, v=None: sum(1 for k, x in d.items() if x[1] == 'not_the_best_option' and (v is None or k[1] == v))
    n = lambda d, v=None: sum(1 for k in d if v is None or k[1] == v)
    print(f'{race}: all runs train {nb(t)}/{n(t)} sasu {nb(s)}/{n(s)}')
    if shared:
        print(f'   shared validator {shared}: train {nb(t, shared)}/{n(t, shared)} sasu {nb(s, shared)}/{n(s, shared)}')
        pairs = collections.Counter()
        for k in t:
            if k[1] != shared or k not in s:
                continue
            (tp, tc), (sp, sc) = t[k], s[k]
            if sc == 'not_the_best_option' and tc == 'not_the_best_option':
                pairs['both not-best'] += 1
            elif sc == 'not_the_best_option':
                pairs['sasu not-best, train ' + ('passed' if tp else 'other failure')] += 1
            elif tc == 'not_the_best_option':
                pairs['train not-best, sasu ' + ('passed' if sp else 'other failure')] += 1
        print('   task pairs:', dict(sorted(pairs.items())))
