import pickle, json, collections
runs = pickle.load(open('r52.pkl','rb'))
seen=collections.defaultdict(int)
for r in runs:
    for s in r['steps']:
        for c in s['calls']:
            t=c['tool']
            if t in ('ItemsQuery','DataFullSpecs','ItemDescribe','OptionsLineUp','listings_query','shelf_narrow','item_examine','sift_inventory','show_item'):
                if seen[t]<1:
                    seen[t]+=1
                    print(t, json.dumps(c['args'])[:300]); print('    =>', json.dumps(c['obs'])[:1500])
