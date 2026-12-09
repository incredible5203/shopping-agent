import json, glob, collections, re, statistics
ids = json.load(open('race-raw/venus10_ids.json')); race_of = {r[3]: r[0] for r in ids}
RN = {'f2a67aca': 47, 'ce82f190': 48, '38f18d18': 46}
CONF = re.compile(r"lost me|come again|again\?|plain english|shorter words|jargon|not following|fog|one ear|blank on that|didn't catch|say that again|simpler|one at a time|one query|first bit only|first to chew|pace it|double dutch|stumped|another way|word it differently|kitchen table language|easy words|without the fancy words|did not land|understood none|tangled", re.I)
out = {'source': 'GET /v1/public/agent-versions/06b14521-bc31-7f42-8000-069331c82c0b/problems?race_id=... and /episode-results/{id}/feedback, 2026-12-09 ~12:30-13:00 UTC; 526 of 540 episodes fetched (14 refused with HTTP 429)',
       'agent': 'VENUS v10 (public winner; race 47 winner)', 'races': {}}
eps = collections.defaultdict(list)
for p in glob.glob('race-raw/feedback/*.json'):
    d = json.load(open(p)); eps[RN[race_of[d['episode_result_id']]]].append(d)
for r, L in sorted(eps.items()):
    cats = collections.Counter((d['failure_category'] or 'passed') + '/' + d['termination_code'] for d in L)
    conf = [d for d in L if any(CONF.search(str(st.get('shopper_message') or '')) for st in d['interaction'])]
    out['races'][str(r)] = dict(episodes=len(L), outcome_by_category_and_termination=dict(cats.most_common()),
        passed=sum(d['passed'] for d in L), steps_median=statistics.median(d['step_count'] for d in L), steps_max=max(d['step_count'] for d in L),
        episodes_over_38_steps=sum(d['step_count'] > 38 for d in L), episodes_with_confused_or_pacing_reply=len(conf),
        process_missed_with_confused_reply=sum(1 for d in conf if d['failure_category'] == 'process_requirement_missed'),
        tools=sorted({c['tool_name'] for d in L for st in d['interaction'] for c in st['calls']}))
runs = json.load(open('race-raw/venus10_runs.json'))
out['runs'] = [dict(phase=x.get('phase'), race_number=x.get('race_number'), validator_score=x.get('validator_score'), inference_calls=x.get('inference_total'),
                    inference_cost_usd=round((x.get('sandbox_metadata') or {}).get('inference_cost_usd') or 0, 3), tasks=(x.get('score_components_summary') or {}).get('task_count'))
               for x in (runs if isinstance(runs, list) else runs.get('runs', []))]
out['race_search_order'] = {'note': 'share of multi-row result pages whose prices are non-decreasing (see scripts/raceorder.py)',
    '46 Seek': '370 of 4593', '47 lookup': '223 of 3053', '47 listShelf': '0 of 264', 'qualifying find_goods (X0 + fork)': '959 of 959'}
json.dump(out, open('work/race_venus10.json', 'w'), indent=1)
print(json.dumps(out['races'], indent=0)[:2500]); print(out['runs'])
