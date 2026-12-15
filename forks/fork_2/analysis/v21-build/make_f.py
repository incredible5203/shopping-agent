"""v21 build, stage 5: F′, the loop's estimate after a rewrite (plan sections 1.4 and 3; Wesley's V1, Codex's P2).

F1  F priced the next light loop call from the last one's prompt bill, assuming what that call sent is still in the
    provider's cache. `trim` -> `shorten_older` rewrites earlier messages, so the cache is void from there on and the
    call is billed almost wholly at the write price (`KL6-v20-s0`: estimate $0.00614, bill $0.00726). Now the last loop
    call's cached part is fingerprinted (`Runtime.prefix_keys`: every message but the trailing status message, which
    is sent once and not kept, as `_cache_marked` leaves it out of the cache), and F's estimate applies only while the
    new messages begin with it unchanged (`Runtime.prefix_kept`); otherwise v19's estimate is used, until the next
    billed loop call fingerprints again. It covers any rewrite, not only `history_cut`.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v21-build/make_f.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage as S  # noqa: E402

STEPS = [
    ('edit', 'Runtime.call_guess',
     r"""        if kind == 'loop' and model == LIGHT and seen and self.loop_seen and self.loop_seen[1] and (self.loop_paid > 0) and (self.prompt_rate > 0):""",
     r"""        if kind == 'loop' and model == LIGHT and seen and self.loop_seen and self.loop_seen[1] and (self.loop_paid > 0) and (self.prompt_rate > 0) and self.prefix_kept(messages):"""),
    ('edit', 'Runtime.note_usage',
     r"""            self.loop_seen = (row['in'], _sized(messages))""",
     r"""            self.loop_seen = (row['in'], _sized(messages))
            self.loop_sent = self.prefix_keys(messages)"""),
    ('edit', 'Runtime.heavy_plan_fits',
     r"""    def heavy_plan_fits(self, prompt: str) -> bool:""",
     r"""    def prefix_keys(self, messages) -> tuple:
        last = len(messages)
        while last > 0 and messages[last - 1].get('role') == 'user':
            last -= 1
        return tuple((hash(json.dumps(m, sort_keys=True, default=str)) for m in messages[:last]))

    def prefix_kept(self, messages) -> bool:
        sent = getattr(self, 'loop_sent', ())
        return bool(sent) and len(messages) >= len(sent) and (tuple((hash(json.dumps(m, sort_keys=True, default=str)) for m in messages[:len(sent)])) == sent)

    def heavy_plan_fits(self, prompt: str) -> bool:"""),
]

if __name__ == '__main__':
    S.build('f', S.STAGES / 'agent_v21_d.py', S.recorded('d'), STEPS,
            changed=['Runtime.call_guess', 'Runtime.note_usage'], added=['Runtime.prefix_keys', 'Runtime.prefix_kept'], final=True)
