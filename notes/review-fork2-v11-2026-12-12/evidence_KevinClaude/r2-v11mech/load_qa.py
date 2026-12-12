"""Read-only loader: race-49/50 messages (q, a) with cart context, all agents; full interaction kept for
passed episodes and for train/sasu_v8. Writes data/qa<race>.pkl."""
import sys; sys.dont_write_bytecode = True
import json, gzip, os, pickle, re, collections
sys.path.insert(0, '/work/_tensor/oro/private/oro/forks/fork_2/analysis/tools')
import event_probe as EP
RAWS = {50: '/work/_tensor/oro/harvest/race50-2026-12-11/raw', 49: '/work/_tensor/oro/harvest/race49-2026-12-10/raw'}
KEEP_FULL = {'train', 'sasu_v8'}
def load(race):
    raw = RAWS[race]
    sel = json.load(open(raw + '/race-selection.json'))['agents']
    eps = []
    for a in sel:
        doc = json.load(gzip.open(f"{raw}/race/{a['race_id']}/{a['agent_version_id']}/problems.json.gz"))['body']
        for run_i, g in enumerate(doc.get('generated_results') or []):
            for it in g['items']['items']:
                eid = it.get('episode_result_id')
                fp = f"{raw}/feedback/{eid[:2]}/{eid}.json.gz" if eid else None
                if not fp or not os.path.exists(fp):
                    continue
                b = json.load(gzip.open(fp))['body']
                inter = b.get('interaction') or []
                calls = []
                msgs = []
                for s in inter:
                    for c in s.get('calls') or []:
                        calls.append((s['step_index'], c, bool(s.get('shopper_message'))))
                    if s.get('shopper_message') is not None:
                        q = s.get('message') or ' '.join(str(v) for c in s.get('calls') or [] for v in (c.get('args') or {}).values() if isinstance(v, str))
                        cart = EP.cart_until(calls[:-1])
                        msgs.append(dict(step=s['step_index'], q=q, a=str(s['shopper_message']),
                                         cart_lines=sum(1 for v in cart.values() if v and v > 0)))
                final = EP.cart_until(calls)
                e = dict(race=race, agent=a['agent_name'], aid=a['agent_version_id'], run=run_i, task=b['task_id'],
                         passed=bool(b.get('passed')), cat=b.get('failure_category'), term=b.get('termination_code'),
                         steps=b.get('step_count'), msgs=msgs, final_cart={k: v for k, v in final.items() if v and v > 0})
                if a['agent_name'] in KEEP_FULL or (b.get('passed') and len(e['final_cart']) >= 2):
                    e['interaction'] = inter
                eps.append(e)
    return eps
if __name__ == '__main__':
    for race in (49, 50):
        eps = load(race)
        pickle.dump(eps, open(f'data/qa{race}.pkl', 'wb'))
        print(race, len(eps), collections.Counter(e['agent'] for e in eps).most_common(3), sum('interaction' in e for e in eps))
