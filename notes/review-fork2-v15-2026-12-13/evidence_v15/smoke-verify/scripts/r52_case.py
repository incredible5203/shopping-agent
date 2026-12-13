import sys; sys.path.insert(0, sys.argv[1]); from race_load import load_race
import json
R='/work/_tensor/oro/harvest/race52-2026-12-13/raw2'
runs=load_race(R, {'train':'06b1d546-b2a6-7e6d-8000-5092ead76fef','sasu':'06b18422-cab0-7988-8000-c61201e76116'})
for t in sys.argv[2].split(','):
    for r in runs:
        if r['item']!=t: continue
        print('==', t, r['agent'], r['validator'][:6], r['verdict'], (r['fb'] or {}).get('failure_category'))
        for s in r['steps']:
            for c in s.get('calls') or []:
                if c['tool_name'] in ('ask_shopper','BuyerSay','message','order_end','TaskWrapUp','pass_request','order_item','hold_item','HoldToBasket','stash_to_basket'):
                    print('   ', s['step_index'], c['tool_name'], json.dumps(c.get('args'))[:200], '->', json.dumps(c.get('observation'))[:200])
