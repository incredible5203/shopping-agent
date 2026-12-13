"""Replica labels of the listings in the v16-smoke swap counterfactual (read-only; no model, no world run)."""
import sys
sys.dont_write_bytecode = True
sys.path[:0] = ['/work/_tensor/oro/private/oro/tests']
import r20_replica_world as rw
CASES = [('t-a9bf915ffc', 'p-4251b5126d82', 'p-6a8a72d6e843'), ('t-b47de9595e', 'p-a6eb681ac7a5', 'p-10dea96f8a77'),
         ('t-32cbbe307e', 'p-b015bb8aa16a', 'p-f1dd99609db5'), ('t-a9bf915ffc', 'p-b015bb8aa16a', None)]
for task, line, best in CASES:
    w = rw.ReplicaWorld(task, variants=('subject_shopper',))
    labels = w.task.get('labels') or {}
    single = rw.single_labels(labels)
    def lab(i):
        if i is None:
            return None
        rec = w.store.catalogue.get(i) if hasattr(w.store, 'catalogue') else None
        price = None
        try:
            price = (rec or {}).get('row', {}).get('price') if isinstance(rec, dict) else None
        except Exception:
            pass
        return single.get(i, 'no single label'), price
    print(task, 'line', line, lab(line), '| pick_swap target', best, lab(best), '| decline label', (labels.get('decline') or {}).get('category'))
