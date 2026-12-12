import sys; sys.dont_write_bytecode = True
import os, pickle, json, collections, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine51 as E
eps = pickle.load(open('eps51.pkl', 'rb'))
V = E.Version('v12')
seen_world = set()
for e in eps:
    if e['agent'] != 'train' or not e['body']['passed']: continue
    calls = E.calls_of(e['body'])
    w = calls[0]['tool']
    names = {c['tool'] for c in calls}
    world = 0 if names & {'SearchListings','TechnicalData','OrderItem','HoldSelection'} else 1 if names & {'queryItems','read','setToCart','buyItem'} else 2
    if world in seen_world: continue
    seen_world.add(world)
    k = E.final_buy(calls)
    cart = E.cart_at(calls, k)
    t0 = time.time()
    keys, ep0 = E.keys_for(V, calls, k)
    print('== world', world, e['task'], 'run', e['run'], 'final buy idx', k, 'step', calls[k]['step'], 'cart', cart, 'keys', keys, 'cat_key', ep0.category_key(), 'secs', round(time.time()-t0, 2))
    print('   roles', {r: n for r, n in ep0.roles.items() if n})
    for l in cart:
        print('   line', l, 'section', E.section_of(ep0, l), 'in full', l in ep0.full)
        print('     row ', json.dumps(ep0.rows.get(l), default=str)[:600])
        print('     full', json.dumps(ep0.full.get(l), default=str)[:900])
    if len(seen_world) == 3: break
