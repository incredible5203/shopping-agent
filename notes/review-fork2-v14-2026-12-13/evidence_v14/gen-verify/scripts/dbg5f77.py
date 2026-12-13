import sys
sys.dont_write_bytecode = True
import pickle, collections
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/gen-verify/scripts')
sys.argv = ['x', '51', '/dev/null']
import field_real as F
F.init()
for e in F.EPS:
    b = e['body']
    if not b or b['task_id'] != 't-5f773bdbce' or not b['passed'] or b['termination_code'] != 'placed_order': continue
    calls = F.E.calls_of(b); k = F.E.final_buy(calls); cart = F.E.cart_at(calls, k)
    srch = [c for c in calls[:k] if c['role'] == 'search']
    print('agent', e['agent'], 'search calls', len(srch), [ (c['tool'], c['args']) for c in srch][:5])
    print('roles of calls', collections.Counter((c['tool'], c['role']) for c in calls[:k]))
    ver = F.V['v13']
    keys, ep0 = F.E.keys_for(ver, calls, k)
    print('ep0 roles', ep0.roles)
    ep = ep0
    for c in srch[:3]:
        try:
            u = ep.unspelled(c['tool'], c['obs'])
            print('records_in', len(ep.records_in(u)), type(u), str(u)[:200])
        except Exception as ex:
            print('ERR', repr(ex)[:200])
    ep.searched = [dict(c['args']) for c in srch][-8:]
    print('value_template with searched', ep.value_template())
    print('search_template', ep.search_template())
    print('schema', ep.schemas.get('SearchListings'), 'page_args', ep.page_args, 'shapes', (ep.shapes.get('SearchListings') or {}).get('next_arg'))
    break
import re
m = ver.m
print('snake', m._snake('QString'), 'free_texts', m._free_texts(ep.schemas['SearchListings']['properties']))
labels = {str(r.get(ep.category_key()) or '').strip().lower() for r in ep.rows.values()} - {''}
print('queries', [a.get('QString') for a in ep.searched])
print('queries equal to a label', [a.get('QString') for a in ep.searched if str(a.get('QString') or '').strip().lower() in labels])
print('fields_by_use', ep.fields_by_use(['QString']))
