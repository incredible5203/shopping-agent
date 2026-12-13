import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v14wf/f1-verify')
import vlib as V
ALL = V.load_all()
m, c = ALL['v13']
A, B = 'p-a00000000001', 'p-b00000000002'
recs = {A: V.rec(A, 'jacket classic', 'Rain Jackets', 50, None, specs='Waterproof: No', material='nylon'),
        B: V.rec(B, 'jacket everyday', 'Rain Jackets', 40, None, **{'water resistance': 'waterproof', 'material': 'nylon'})}
ep, shop = V.make(m, c, recs, [('jacket', 'Rain Jackets', 1, ['water resistance: waterproof'])], {A: 1})
print('full', {k: v for k, v in ep.full.items()})
print('rows', ep.rows)
print('prop_pairs B', ep.prop_pairs(B, 'water resistance'), 'holds', ep.need_holds(B, 'water resistance: waterproof'), ep.need_holds(B, 'water resistance: waterproof', True))
print('proven', ep.proven_candidates(1))
