"""A digest of the replica worlds' default behaviour, to show that the I3 variants change nothing unless asked for.

For every replica task (one-item worlds) and every basket of 4 and 6 goals, under the variant sets the fork's runs
use, it records the request text, the replies and reply kinds to a fixed set of messages (one name, a list, a name
holding "or", a message naming nothing held), the message limit and a basket verdict for a scripted order. It prints
one SHA-256 per variant set and one for all. Run it before and after a change to the replica: equal digests mean
the default paths are untouched. Offline; no agent runs.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-prep/i3/default_digest.py
"""
import hashlib
import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
import r20_replica_world as RW  # noqa: E402
import replica_basket as RB  # noqa: E402

MESSAGES = ['What color would you like?', 'Do you have a preference for size, color or material?',
            'What pack type would you like for the jam or marmalade?', 'Any particular brand?',
            'What material and pattern do you want for the sweatshirt or hoodie?', 'Thanks, noted.']
SETS = [(), ('subject_shopper',), ('race48_contract', 'subject_shopper'), ('race_like', 'subject_shopper')]


def world_digest(make):
    out = []
    w = make()
    out.append(w.query)
    for text in MESSAGES:
        out.append(json.dumps(w._contact_customer({'note_text': text}), sort_keys=True, default=str))
    out.append(json.dumps(w.shopper_log, sort_keys=True, default=str))
    out.append(json.dumps(w.refused_messages, default=str))
    return out


def main():
    os.environ['REPLICA_SHOPPER_SEED'] = '1'
    store = RW.Store.get()
    total = hashlib.sha256()
    for variants in SETS:
        h = hashlib.sha256()
        for task in sorted(store.tasks):
            for item in world_digest(lambda: RW.ReplicaWorld(task, variants=variants)):
                h.update(item.encode())
        print(f'one-item worlds, variants {list(variants) or "none"}: {h.hexdigest()}')
        total.update(h.hexdigest().encode())
    for size in (4, 6):
        for variants in (('race48_contract',), ('race48_contract', 'subject_shopper')):
            h = hashlib.sha256()
            for tasks in RB.long_baskets(size, store):
                b = RB.ReplicaBasket(tasks, variants=variants)
                for item in world_digest(lambda: RB.ReplicaBasket(tasks, variants=variants)):
                    h.update(item.encode())
                h.update(json.dumps(b.basket_verdict(), sort_keys=True, default=str).encode())
            print(f'baskets of {size}, variants {list(variants)}: {h.hexdigest()}')
            total.update(h.hexdigest().encode())
    print(f'all: {total.hexdigest()}')


if __name__ == '__main__':
    main()
