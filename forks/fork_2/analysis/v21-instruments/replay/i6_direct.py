"""I6, checked directly on the run the v20 build traced in race 51 (t-ab6b4f744f, Heron, run 0).

Each arm (the file it loads is printed) replays the run's ending twice on the repaired roles: with the old store,
which holds prices only and accepts every checkout, and with I6's store, which refuses a checkout holding a line the
run saw go out of stock. It shows whether "no ending differs" on the repaired instrument (judge_v21.py) comes from the
refusal and not from both arms running the same file.

usage (in the v21 work folder of race 51): python3 -I -B i6_direct.py
"""
import sys, os, pickle, collections
R_ = '/work/_tensor/oro/private/oro'
sys.path.insert(0, R_ + '/forks/fork_2/analysis/v21-instruments/replay')
sys.path.insert(0, R_ + '/forks/fork_2/analysis/v17-build')
sys.path.insert(0, R_ + '/forks/fork_2/analysis/e2-judge/replay')
import engine51 as E, roles_v21 as R, decline_replay as D, finish_replay as F
state = R.load(E, 'roles51.json')
eps = pickle.load(open('eps51.pkl', 'rb'))
E.learn_roles([e['body'] for e in eps if e['body']]); R.install(E, state)
e = next(x for x in eps if x['body'] and x['body']['task_id'] == 't-ab6b4f744f' and x['agent'] == 'Heron' and x['run'] == 0)
D.G['ne'] = pickle.load(open('needs51.pkl', 'rb')); _, D.G['parsed'], _ = pickle.load(open('parsed51.pkl', 'rb'))
E.PATHS['v19'] = R_ + '/forks/fork_2/agent_v19.py'; E.PATHS['v20'] = R_ + '/forks/fork_2/agent_v20.py'
plain_build = E.build
def refusing_build(ver, calls, upto, items, max_steps=60, extra_obs=(), keys=None):
    ep, store = plain_build(ver, calls, upto, items, max_steps=max_steps, extra_obs=extra_obs, keys=keys)
    sk = ep.stock_key
    gone = {i for i, r in ep.rows.items() if sk and (r.get(sk) is False)}
    resp = store.respond
    def refusing(body):
        if (body.get('action') or {}).get('name') == 'checkout' and any(q and i in gone for i, q in store.cart.items()):
            store.step += 1
            return {'observation': {'status': 'refused', 'reason': 'gone'}, 'finished': False, 'step': store.step}
        return resp(body)
    ver.client.handler = refusing
    print('   gone lines at the replayed point (stock key %s):' % sk, sorted(gone)[:5])
    return ep, store
for arm in ('v19', 'v20'):
    D.G['ver'] = arm; D._init()
    print(arm, 'loaded from', os.path.basename(D.G['V'].m.__file__) if hasattr(D.G['V'], 'm') else '?')
    for name, b in (('prices only', plain_build), ('refusing', refusing_build)):
        E.build = b
        fam, r = F._work(e)
        print(f'   {arm} {name}: {r[2]}')
