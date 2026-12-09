import sys, json, re, statistics
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
from stats import ep_stats
fk = load_dir(FORKDIR); frun = run_of(None, FORKDIR + 'problems.json')
RUNS = {'06b193ab': 'A', '06b193ac': 'B'}
DP = {
 ('t-19e695ad40', 'request_not_met'): ('membership', 'bought a listing from the Cola aisle for a Multipacks & Sharing Bags request'),
 ('t-3254025544', 'request_not_met'): ('attribute on noisy facts', 'bought a listing with no pack type field; "pack size: 1" read as single'),
 ('t-3553587b35', 'request_not_met'): ('attribute on noisy facts', 'matched "formal" in style while occasion is casual'),
 ('t-a9bf915ffc', 'request_not_met'): ('attribute on noisy facts', 'size field lists available sizes including Large; the judged size is not large'),
 ('t-fc0b16b797', 'request_not_met'): ('attribute on noisy facts', 'lens power range "+/- 6.00" judged against 0.1 and -50~-600'),
 ('t-32cbbe307e', 'not_the_best_option'): ('cheapest without full coverage', 'opened 4-6 of 49-50 price-ordered rows and bought 4818/3500 while a cheaper eligible listing existed'),
 ('t-b47de9595e', 'not_the_best_option'): ('cheapest without full coverage', 'skipped the four cheaper rows (2290-2790) on page 1 of a price-ordered chain and bought 4290'),
 ('t-e622afe641', 'request_not_met'): ('terminal act (wrong decline)', 'declined with an eligible listing in the cart; the delivery-date clause was unverifiable'),
 ('t-fa3dff6e42', 'request_not_met'): ('search strategy (wrong decline)', '25-30 searches for slip-on in 315-630 rows found nothing it accepted, then declined'),
 ('t-6fd2a792df', 'needs_not_found'): ('hidden need', 'the pack type single need was not elicited in this run; bought a 12-pack'),
}
rows = []
for e in sorted(fk, key=lambda e: (e['task_id'], frun[e['episode_result_id']][:8])):
    s, seen, opened, replies = ep_stats(e)
    buys = [c['args'].get('article') for st, c in calls(e) if c['tool_name'] == 'put_quantity' and c['args'].get('verb_type') != 'discard']
    last_cart = [c['observation'] for st, c in calls(e) if c['tool_name'] == 'trolley_contents']
    final = [l['id'] for l in (last_cart[-1] or {}).get('lines_lines', [])] if last_cart else []
    dp = DP.get((e['task_id'], e['failure_category'])) if not e['passed'] else None
    rows.append(dict(task=e['task_id'], run=RUNS[frun[e['episode_result_id']][:8]], episode_result_id=e['episode_result_id'], passed=e['passed'],
                     termination=e['termination_code'], failure_category=e['failure_category'], steps=e['step_count'], searches=s['searches'], pages=s['pages'],
                     details=s['details'], questions=s['questions'], final_cart=final, decision_point=dp[0] if dp else None, note=dp[1] if dp else None))
json.dump(rows, open(__import__('os').environ.get('R20_OUT', '.') + '/fork_episodes.json', 'w'), indent=1)
print(collections.Counter((r['decision_point'], r['termination']) for r in rows if not r['passed']))
print(sum(r['passed'] for r in rows))
