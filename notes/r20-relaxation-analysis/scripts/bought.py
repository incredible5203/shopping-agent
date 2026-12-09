import sys, json
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from load import *
from stats import ep_stats
G = goals()
x0 = load_dir(X0DIR); fk = load_dir(FORKDIR)
frun = run_of(None, FORKDIR + 'problems.json')
def records(eps):
    rec = {}
    for e in eps:
        for st, c in calls(e):
            o = c['observation'] or {}
            if c['tool_name'] == 'find_goods':
                for l in o.get('listings_set') or []:
                    rec.setdefault(l['id'], {}).update({k: v for k, v in l.items()})
            if c['tool_name'] == 'detail_product' and isinstance(o, dict) and o.get('id'):
                rec.setdefault(o['id'], {}).update(o)
    return rec
REC = records(x0 + fk)
if __name__ == '__main__':
    for task in sorted(G):
        print('=' * 100); print(task, G[task]); 
        fe = [e for e in fk if e['task_id'] == task]
        for e in fe:
            buys = [c['args'] for st, c in calls(e) if c['tool_name'] == 'put_quantity']
            dec = [c['args'] for st, c in calls(e) if c['tool_name'] == 'decline']
            print('  FORK', frun[e['episode_result_id']][:8], e['termination_code'], e['passed'], e['failure_category'], 'steps', e['step_count'], 'buys', [b.get('article') for b in buys], 'decl', [d.get('explanation_note','')[:150] for d in dec])
        ids = {c['args'].get('article') for e in fe for st, c in calls(e) if c['tool_name'] == 'put_quantity'}
        for i in ids:
            r = REC.get(i, {})
            print('    ', i, r.get('price'), '|', r.get('aisle_name'), '|', (r.get('name') or '')[:120], '| facts', json.dumps(r.get('facts'))[:300], '| stock', r.get('stock_ok'))
