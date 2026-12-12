"""Independent cache: the repo's own loader (field_divergence.load, the one behind the plan's outputs), plus per-step
messages read directly from the raw feedback (message text as sent, number of '?' etc.). Read-only on the harvest."""
import gzip, json, glob, pickle, sys, time
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import field_divergence as FD  # noqa
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
OUT = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-m1-1/cache'
for race in map(int, sys.argv[1:]):
    raw = RAWS[race]
    t = time.time()
    runs = FD.load(raw)
    # rebuild the same iteration order to attach episode ids (FD.load iterates selection -> groups -> items, skipping
    # items whose feedback file is missing)
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    eids = []
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for g in (doc.get('body') or {}).get('generated_results') or []:
            for it in (g.get('items') or {}).get('items') or []:
                if glob.glob(f"{raw}/feedback/{it['episode_result_id'][:2]}/{it['episode_result_id']}.json.gz"):
                    eids.append((a['agent_name'], it['episode_result_id']))
    assert len(eids) == len(runs)
    for r, (name, eid) in zip(runs, eids):
        assert r['agent'] == name
        r['eid'] = eid
        r['seen'] = len(r['seen']); r['opened'] = len(r['opened']); r['carted'] = len(r['carted'])
    pickle.dump(runs, open(f'{OUT}/runs{race}.pkl', 'wb'))
    print(race, len(runs), f'{time.time() - t:.0f}s', flush=True)
