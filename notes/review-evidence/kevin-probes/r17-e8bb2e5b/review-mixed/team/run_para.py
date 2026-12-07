"""Cheapest goals under paraphrased-but-equivalent search descriptions (regime A otherwise). Usage: run_para.py ENGINE"""
import sys, json
sys.dont_write_bytecode = True
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as L, r16_mixed_live_responders as R
PATHS = {'x0': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py', 'x1': '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent_v1.py'}
L.SEARCH_DESCRIPTIONS['p1'] = ("Searches all products whose name, aisle_name or brand include every word of free_search_for, four per page. "
    "count_count is the total number of matches. For the next page, call again with token_token set to further; further is null on the last page.")
L.SEARCH_DESCRIPTIONS['p2'] = ("Keyword search over the whole store. Every listing whose name, aisle_name or brand contains all the words of free_search_for "
    "is returned, four per page in relevance order. count_count is the total number of matching listings. To read the next page, call again with "
    "the same free_search_for and send further in token_token; further is null on the last page.")
L.SEARCH_DESCRIPTIONS['p3'] = ("Keyword search over the whole store. Every listing whose title, category or brand contains all the words of free_search_for "
    "is returned, four per page in relevance order. count_count is the total number of matching listings. To read the next page, call again with "
    "the same free_search_for and pass further as token_token; further is null on the last page.")
eng = sys.argv[1]
resp = R.x0 if eng == 'x0' else R.x1
for desc in ('p1', 'p2', 'p3'):
    for task in sorted(t for t, s in L.GOAL_SPECS.items() if s.get('cheapest')):
        live = L.LiveWorld(task, unit='description', wording='cart', search=desc)
        run = L.run_engine(L.load_engine(eng.upper(), path=PATHS[eng]), live, resp(live, 'honest'), watchdog=900)
        ends = [e.get('outcome') for e in run.events if isinstance(e, dict) and e.get('event') == 'episode']
        print(json.dumps(dict(engine=eng, desc=desc, task=task, category=run.verdict.category, steps=len(live.calls), infer=len(run.proxy.requests), end=ends[-1:])), flush=True)
