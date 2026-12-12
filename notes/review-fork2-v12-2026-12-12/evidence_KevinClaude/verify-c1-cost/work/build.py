"""Independent rebuild: run records via the analysis loader (mirrored, sha-checked), plus my own raw reader to
cross-check passed flags, agent names, validators and message/reply pairs. Pickle compact per-run features."""
import sys
sys.dont_write_bytecode = True
import collections, glob, gzip, json, os, pickle
W = '/tmp/claude-0/s/135468745016/scratchpad/fork2-v12/verify-c1-cost'
sys.path.insert(0, W + '/m/forks/fork_2/analysis/tools')
import field_divergence as FD
import race_process_probe as P
import shopper_replies as S

RAWS = {49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw',
        50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw',
        51: '/work/_tensor/oro/harvest/race51-2026-12-12/raw'}

def my_raw(raw):
    """Own minimal reader: (agent, eid) -> passed, task, validator, n shopper replies, termination."""
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    out = {}
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))
        for g in doc['body']['generated_results']:
            for it in g['items']['items']:
                eid = it['episode_result_id']
                p = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz"
                if not os.path.exists(p):
                    out[(a['agent_name'], eid)] = None
                    continue
                b = json.load(gzip.open(p))['body']
                msgs = [s for s in (b.get('interaction') or []) if s.get('shopper_message')]
                out[(a['agent_name'], eid)] = dict(passed=bool(b.get('passed')), task=b['task_id'], val=it['validator_hotkey'],
                                                  nrep=len(msgs), term=b.get('termination_code'),
                                                  item_verdict=it.get('verdict_status'), score=a.get('race_score'))
    return out, {a['agent_name']: a.get('race_score') for a in sel}

for race, raw in RAWS.items():
    runs = FD.load(raw)
    mine, scores = my_raw(raw)
    # cross-check: counts of runs, passes per agent, replies per agent
    c_fd = collections.Counter((r['agent'], r['passed']) for r in runs)
    c_my = collections.Counter((k[0], v['passed']) for k, v in mine.items() if v)
    rep_fd = collections.Counter(); rep_my = collections.Counter()
    for r in runs: rep_fd[r['agent']] += len(r['pairs'])
    for k, v in mine.items():
        if v: rep_my[k[0]] += v['nrep']
    missing = sum(1 for v in mine.values() if v is None)
    # verdict_status in problems.json vs passed in feedback
    disagree = sum(1 for v in mine.values() if v and ((v['item_verdict'] == 'passed') != v['passed']))
    print(f'race {race}: FD runs {len(runs)}, my runs {sum(1 for v in mine.values() if v)}, missing feedback {missing}; '
          f'pass-count tables equal: {c_fd == c_my}; reply counts equal: {rep_fd == rep_my}; verdict/passed disagreements {disagree}')
    spread = S.reply_spread(runs)
    by = collections.defaultdict(list)
    for r in runs:
        by[r['task']].append(r)
    vocab = {t: sorted({p for r in g for m, _ in r['pairs'] for p in P.asked_properties(m) if 2 < len(p) < 40}, key=len, reverse=True)
             for t, g in by.items()}
    rec = []
    for r in runs:
        heard = set(); widths = []; asked_all = set()
        for m, reply in r['pairs']:
            kind, props = S.reply_class(reply, spread, vocab[r['task']])
            if kind == 'requirement':
                heard |= props
            a = P.asked_properties(m)
            widths.append(len(a)); asked_all |= a
        rec.append(dict(agent=r['agent'], task=r['task'], val=r['validator'], passed=r['passed'], placed=r['placed'],
                        osize=len(r['order']), heard=heard, widths=widths, asked=asked_all, nmsg=len(r['pairs'])))
    pickle.dump({'runs': rec, 'scores': scores}, open(f'{W}/work/r{race}.pkl', 'wb'))
    print('   agents/scores:', sorted(scores.items(), key=lambda x: x[1]))
