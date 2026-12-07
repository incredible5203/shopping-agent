"""Anthony r17 (Part A, X0-L4): does a planner-declared record_bindings.category_path (the team's R16 repair) save the
membership question? Same 10 corpus goals, public wording, live_complete surface, control replies; the aisle value is
(a) the corpus aisle (e.g. 'Desk Lamps' for kind 'desk lamp'), (b) exactly the kind text. X0 with/without category_path."""
import sys, os, copy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hx, corpus as C
from common import CUR_X0, CUR_X1, ident
print('#', ident(CUR_X0)); print('#', ident(CUR_X1))
for aisle_mode in ('corpus aisle', 'aisle == kind'):
    for engine, decl in (('X0', True), ('X0', False), ('X1', None)):
        res = []
        for g in C.GOALS:
            g = copy.deepcopy(g)
            if aisle_mode == 'aisle == kind':
                g['aisle'] = g['kind']
            w = hx.HWorld(g)
            w.qlimit = 3
            r = hx.run_x0(CUR_X0, w, model=hx.X0Model(w, category_path=decl)) if engine == 'X0' else hx.run_x1(CUR_X1, w, model=hx.X1Model(w, ask_optional=False))
            member_q = sum(1 for q, a in w.replies if 'your requested' in q)
            res.append((w.cls(), member_q, len(w.messages)))
        print('%-14s %s category_path=%-5s pass %2d/10  membership questions %2d  messages %2d' % (aisle_mode, engine, decl, sum(c == 'pass' for c, _, _ in res),
              sum(m for _, m, _ in res), sum(n for _, _, n in res)))
