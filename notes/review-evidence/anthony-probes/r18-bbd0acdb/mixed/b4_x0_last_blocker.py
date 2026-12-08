"""B4: confirm the last X0 router blocker. Same as B2 continuation C (+item_intents +requirements_complete from later
scripted planner calls) but the recorded call-1 procedures are removed (DIAGNOSTIC: not a benign normalisation), to
show whether the limit/decline restatements turned into required procedures are what blocks the purchase."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common18 as C
import b2_x0_diag as D

for task, level in (('t-0040fbe66b', 'L3diag'), ('t-0040fbe66b', 'L2'), ('t-fc0b16b797', 'L3diag'), ('t-20fcb00ff0', 'L3diag')):
    res, seen = D.run(task, level, ('item_intents', 'requirements_complete'))
    ws = C.world_summary(res.world)
    ep = C.episode_outcome(res.events) or {}
    print(f"{C.GNAME[task]:<8} {level:<7} calls={len(res.proxy.log)} world={ws['world_calls']} last={ws['calls'][-3:]} orders={[(o['lines'][0]['id'], o.get('charged')) for o in ws['orders']]} "
          f"verdict={res.verdict.category} outcome={ep.get('outcome')} target={seen['assess']}")

import json
import b1_x0_chain as B
for level in ('L3diag', 'L2'):
    res, seen = D.run('t-0040fbe66b', level, ('item_intents', 'requirements_complete'))
    print('---', level, 'router: messages', [str(m)[:110] for m in res.world.messages], 'replies', [str(r)[:90] for r in res.world.replies])
    for e in res.proxy.log[-6:]:
        print('   call', e['i'], e['model'], e['shape'], e['src'], str((e.get('scripted_content') or {}).get('content') or (e.get('scripted_content') or {}).get('tool_calls'))[:200] if isinstance(e.get('scripted_content'), dict) else '')
    snap = next((B.snap_of(e['payload']) for e in reversed(res.proxy.log) if e['shape'] == 'json'), {})
    print('   guard_feedback:', [f[:160] for f in (snap.get('guard_feedback') or [])][-4:])
    print('   clarifications:', json.dumps(snap.get('clarifications'))[:400])
    print('   unresolved:', json.dumps(snap.get('unresolved'))[:300])
    print('   exceptions (last 4 distinct):', list(dict.fromkeys(m[:150] for _, _, _, m in res.exc))[-4:])
