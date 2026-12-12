"""Compact race-50 episodes (all 14 agents) from round-1 cache paired50/episodes50f.pkl -> compact50.pkl.
Read-only on harvest. Fields: agent, run, task, passed, cat, term, steps, msgs[(step,msg,reply)], cart(final),
searches[(step,args)], reads[(step,pid,title)], carts[(step,kind,args,obs-short)], final[(step,kind,args,obs)]"""
import sys, os, pickle, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'paired50'))
from feat import kind, unwrap
eps = pickle.load(open(os.path.join(HERE, '..', 'paired50', 'episodes50f.pkl'), 'rb'))
out = []
def short(o, n=400):
    s = json.dumps(o, ensure_ascii=False); return s if len(s) <= n else s[:n] + '...'
for e in eps:
    f = e['f']; b = e['body']
    rec = {k: e[k] for k in ('agent', 'aid', 'run', 'validator', 'task', 'family', 'eid')}
    rec.update(passed=f['passed'], cat=f['cat'], term=f['term'], steps=f['steps'], msgs=f['msgs'], cart=f['cart'],
               end=f['end'], searches=[], reads=[], carts=[], final=[], events=f['events'])
    for s in b['interaction']:
        si = s['step_index']
        for c in s['calls']:
            c['_msg'] = s.get('message') is not None
            k = kind(c); o, ev, ref = unwrap(c.get('observation')); a = c.get('args') or {}
            if k == 'search':
                items = (o.get('page_found_items') or o.get('records') or []) if isinstance(o, dict) else []
                ids = []
                for it in items:
                    if isinstance(it, dict):
                        pid = next((v for v in it.values() if isinstance(v, str) and v.startswith('p-')), None)
                        ids.append(pid)
                rec['searches'].append((si, a, ids))
            elif k == 'read':
                oo = o['value'] if isinstance(o, dict) and set(o) == {'value'} else o
                rec['reads'].append((si, short(a, 80), short(oo, 600)))
            elif k in ('cart_set', 'cart_view'):
                rec['carts'].append((si, k, short(a, 200), short(o, 300)))
            elif k in ('finalize', 'finalize_refused', 'decline'):
                rec['final'].append((si, k, short(a, 300), short(o, 300), ev))
    out.append(rec)
pickle.dump(out, open(os.path.join(HERE, 'compact50.pkl'), 'wb'))
print(len(out))
