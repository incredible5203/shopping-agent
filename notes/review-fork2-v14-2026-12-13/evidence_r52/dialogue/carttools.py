import pickle, json, collections
runs = pickle.load(open('r52.pkl','rb'))
seen=collections.defaultdict(int)
for r in runs:
    for s in r['steps']:
        for c in s['calls']:
            t=c['tool']
            if t in ('hold_item','HoldToBasket','SummaryMyItems','stash_to_basket','summary_my_items','order_item','TaskWrapUp','order_end','pass_request'):
                if seen[t]<2:
                    seen[t]+=1
                    print(t, json.dumps(c['args'])[:300]); print('    =>', json.dumps(c['obs'])[:600])
