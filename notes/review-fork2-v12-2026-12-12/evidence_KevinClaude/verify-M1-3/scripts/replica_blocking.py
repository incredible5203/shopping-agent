"""The replica world's SubjectShopper (tests/r20_replica_world.py:536-607) measures 'blocking' names per task from the
qualifying record. Report, per task with hidden needs: names with votes, how many block, the block share (the decoy
probability for unmeasured names). Constructor only; no world episode, no agent, no model call."""
import sys, json, gzip
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r20_replica_world as RW
store = RW.Store() if hasattr(RW, 'Store') else None
tasks = store.tasks if store is not None else {}
rows = []
for tid, task in sorted(tasks.items()):
    if not task.get('hidden_needs'):
        continue
    sh = RW.SubjectShopper(task, getattr(store, 'shopper_model', None), seed='0')
    votes = sh.decoy_votes
    blocks = sorted(n for n, c in votes.items() if c['block'] > c['pass'])
    passes = sorted(n for n, c in votes.items() if not c['block'] > c['pass'])
    rows.append((tid, len(votes), len(blocks), sh.block_share))
    print(f"{tid} needs={[h['field'] for h in task['hidden_needs']]} voted names={len(votes)} blocking={len(blocks)} share={sh.block_share:.2f}")
    print(f"    blocking: {blocks[:12]}")
    print(f"    passing : {passes[:12]}")
tot_v = sum(r[1] for r in rows); tot_b = sum(r[2] for r in rows)
print(f'all tasks with hidden needs: {len(rows)}; voted names {tot_v}; blocking {tot_b} ({tot_b / max(tot_v, 1):.0%})')
