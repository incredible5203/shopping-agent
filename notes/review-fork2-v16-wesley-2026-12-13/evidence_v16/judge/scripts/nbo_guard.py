"""A C-1-type guard for D1-out's predicted cost: not_the_best_option (NBO) per agent, races 50-52, against sasu_v8;
the field null of (agent - sasu_v8), all runs and task-paired (tasks where both have runs).
Usage: python3 -I -B nbo_guard.py RAW [RAW ...]"""
import sys
sys.dont_write_bytecode = True
import collections, glob, gzip, json, statistics
for raw in sys.argv[1:]:
    sel = json.load(open(f'{raw}/race-selection.json'))['agents']
    per = collections.defaultdict(collections.Counter)
    for agent in sel:
        doc = json.load(gzip.open(f"{raw}/race/{agent['race_id']}/{agent['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                eid = item.get('episode_result_id')
                fs = glob.glob(f'{raw}/feedback/{eid[:2]}/{eid}.json.gz') if eid else []
                if not fs:
                    continue
                b = json.load(gzip.open(fs[0]))['body']
                c = per[agent['agent_name']]
                c['runs'] += 1
                c['passed'] += bool(b.get('passed'))
                c['nbo'] += b.get('failure_category') == 'not_the_best_option'
    s = per.get('sasu_v8')
    print(f'==== {raw.split("/")[-2]}')
    for a in ('train', 'sasu_v8'):
        if a in per:
            print(f"   {a:8} runs {per[a]['runs']}, passed {per[a]['passed']}, not_the_best_option {per[a]['nbo']}")
    d = sorted(per[a]['nbo'] - s['nbo'] for a in per if a not in ('train', 'sasu_v8'))
    print(f"   field NBO minus sasu_v8's: {d}; median {statistics.median(d)}; field NBO counts {sorted(per[a]['nbo'] for a in per if a not in ('train',))}")
    if 'train' in per:
        print(f"   train minus sasu_v8: {per['train']['nbo'] - s['nbo']:+d}")
