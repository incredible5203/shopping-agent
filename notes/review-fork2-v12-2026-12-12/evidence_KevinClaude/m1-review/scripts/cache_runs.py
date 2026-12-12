"""Cache the three race harvests as compact run lists (read-only use of the repo's field_divergence loader).
Adds per-run step-level messages (step index, message text, shopper reply) and the race's agent ids."""
import gzip, json, glob, os, pickle, sys, time
TOOLS = '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools'
sys.path.insert(0, TOOLS)
import field_divergence as FD  # noqa
RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw', 50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}
OUT = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/m1-review/cache'

def steps_of(raw):
    """episode id -> list of (step_index, message, shopper_message, [tool names]) and world notes count"""
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    out = {}
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        for g in (doc.get('generated_results') or []):
            for it in (g.get('items') or {}).get('items') or []:
                eid = it.get('episode_result_id')
                if not eid:
                    continue
                p = glob.glob(f"{raw}/feedback/{eid[:2]}/{eid}.json.gz")
                if not p:
                    continue
                body = json.load(gzip.open(p[0]))['body']
                st = []
                for s in body.get('interaction') or []:
                    if s.get('shopper_message') or s.get('message'):
                        st.append((s.get('step_index'), s.get('message'), s.get('shopper_message'),
                                   [c.get('tool_name') for c in s.get('calls') or []]))
                out[(a['agent_name'], body['task_id'], it.get('validator_hotkey'), eid)] = st
    return out

for race, raw in RAWS.items():
    t = time.time()
    runs = FD.load(raw)
    # FD.load does not keep episode ids; rebuild order of iteration identically for matching
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    eids = []
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for group in (doc.get('body') or {}).get('generated_results') or []:
            for item in (group.get('items') or {}).get('items') or []:
                paths = glob.glob(f"{raw}/feedback/{item['episode_result_id'][:2]}/{item['episode_result_id']}.json.gz")
                if not paths:
                    continue
                eids.append((a['agent_name'], item['episode_result_id'], group.get('identity', {}).get('validator_hotkey') if isinstance(group.get('identity'), dict) else None))
    assert len(eids) == len(runs), (len(eids), len(runs))
    st = steps_of(raw)
    st_by_eid = {k[3]: v for k, v in st.items()}
    for r, (name, eid, _) in zip(runs, eids):
        assert r['agent'] == name
        r['eid'] = eid
        r['msgs'] = st_by_eid.get(eid, [])
        r['race'] = race
        # drop bulky sets not needed
        r['seen'] = len(r['seen'])
    pickle.dump(runs, open(f'{OUT}/runs{race}.pkl', 'wb'))
    print(race, len(runs), f'{time.time() - t:.0f}s')
