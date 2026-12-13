"""A paid run through the fork track's runner, with the store's own record of every call saved per episode.

The runner (forks/fork_1/fork_eval.py over notes/submissions/r18-paid-eval-2026-12-08/paid_eval.py) and the replica
world (tests/r20_replica_world.py) are used unchanged. This wrapper only keeps a handle on each episode's world
and, after the episode, writes worlds/<slot>-<task>.json into the run's folder: the calls in the canonical
contract with their replies, the messages and the shopper's replies with how each was produced, fallbacks, orders
and declines. For a basket, the parts' tasks and the routing of messages are added.

One-item replica cells take --store-variants (as forks/fork_2/replica_eval.py); baskets take fork_eval.py's
--replica-basket N --replica-variants. Every other argument is the runner's. With REPLICA_MESSAGE_BUDGET=N in the
environment, a one-item goal states N messages instead of 3 and the world allows N (a variant of this wrapper,
not of the replica: the goal's budget sentence is rewritten, nothing else). The key is read by the runner from
--key-file and is never printed or written.

usage: python3 -I -B run_logged.py --out DIR --slots X0 --build COMMIT --path X0=... --artifact X0=... --key-file PATH
           [--store-variants a,b | --replica-basket N --replica-variants a,b] [--tasks ...] [--limit-usd ...] [--workers 1]
"""
import json
import os
import sys
import threading
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path('/work/_tensor/oro/private/oro')
sys.path.insert(0, str(ROOT / 'tests'))
import r20_replica_world as RW  # noqa: E402

sys.path.insert(0, str(ROOT / 'forks' / 'fork_1'))
import worlds  # noqa: E402,F401  (defined against the unpatched LiveWorld before the patch, as replica_eval.py does)
import basket_world  # noqa: E402,F401
import fork_eval as FE  # noqa: E402  (imports the runner as FE.pe and sets FE.pe.run)

MADE = {}
_init = RW.ReplicaWorld.__init__


SAID = 'Total of 3 messages from your side, no more.'     # every replica goal states its budget with this sentence


def init(self, *a, **k):
    _init(self, *a, **k)
    MADE.setdefault(threading.get_ident(), []).append(self)
    budget = os.environ.get('REPLICA_MESSAGE_BUDGET')
    if budget and type(self) is RW.ReplicaWorld:      # a store variant of this wrapper: the same goal with another message budget
        assert SAID in self.query, 'the goal does not state its budget as expected'
        self.query = self.query.replace(SAID, f'Total of {int(budget)} messages from your side, no more.')
        self.message_limit = int(budget)


RW.ReplicaWorld.__init__ = init
if os.environ.get('REPLICA_PACING_COUNT') == 'listed':
    # The pacing variant counts every "or" and comma of a message, so a one-property question about "a sweatshirt or
    # hoodie" is paced as if it listed two properties (6 of the 30 goals name their item that way). With this option
    # the count is the number of properties the question lists (the replica's own listed_properties).
    _named = RW.named_count

    def named_count(text):
        props = RW.listed_properties(text)
        return len(props) if props else _named(text)

    RW.named_count = named_count
_run = FE.run


def run(slot, path, task, args, budget, key):
    ident = threading.get_ident()
    MADE[ident] = []
    summary = _run(slot, path, task, args, budget, key)
    made = MADE.pop(ident, [])
    if made:
        w = made[0]
        record = {
            'task': task, 'variants': list(w.variants), 'contract_style': w.contract_style, 'max_steps': w.max_steps,
            'message_limit': w.message_limit, 'page_size': w.page_size, 'calls': w.calls,
            'canonical_calls': w.canonical_calls, 'canonical_observations': w.canonical_observations,
            'messages': w.messages, 'replies': w.replies, 'shopper_log': w.shopper_log, 'refused_messages': w.refused_messages,
            'fallbacks': w.fallbacks, 'unrecorded_details': w.unrecorded_details, 'orders': w.orders, 'declines': w.declines,
            'end_reason': w.end_reason, 'termination_code': w.termination_code, 'harness_errors': w.harness_errors,
        }
        if hasattr(w, 'parts'):
            record['parts'] = [{'task': p.task_id, 'shopper_log': p.shopper_log, 'messages': p.messages, 'replies': p.replies} for p in w.parts]
            record['routed'] = getattr(w, 'routed', None)
            try:
                record['basket_verdict'] = w.basket_verdict()
            except Exception as exc:   # the verdict is in the episode summary too
                record['basket_verdict_error'] = repr(exc)[:200]
        folder = args.out / 'worlds'
        folder.mkdir(exist_ok=True)
        (folder / f'{slot}-{task}.json').write_text(json.dumps(record, ensure_ascii=False, default=str))
    return summary


FE.run = run
FE.pe.run = run

if __name__ == '__main__':
    argv, variants = sys.argv[1:], None
    if '--store-variants' in argv:
        at = argv.index('--store-variants')
        variants = tuple(v for v in argv[at + 1].split(',') if v and v != 'none')
        argv = argv[:at] + argv[at + 2:]
    sys.argv = FE._world_options([str(ROOT / 'forks' / 'fork_1' / 'fork_eval.py')] + argv)
    if FE.BASKET:
        FE.pe.goals_for = lambda slot: ['+'.join(group) for group in FE.baskets(FE.BASKET['n'])]
    if FE.REPLICA_BASKET:
        from replica_basket import long_baskets
        FE.pe.goals_for = lambda slot: ['+'.join(group) for group in long_baskets(FE.REPLICA_BASKET['n'])]
    if FE.REPLICA_BASKET or FE.BASKET or variants is None:
        FE.pe.main()
    else:
        with RW.patched_r16(search='observed', variants=variants):
            FE.pe.main()
