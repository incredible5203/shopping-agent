"""v20 build, stage 3: D (plan section 2). The cart verdict carries its producer.

- `Runtime.start_counts`: the state `replied_by` (the model whose reply `ask` last returned).
- `Runtime.ask`: a reply served from the cache has no producer (`replied_by` None), as v18 counted it not heavy.
- `Runtime.ask_models`: the model whose reply it returns is recorded.
- `CartCheck.judged_check` returns the verdict as before and leaves its producer in `judged_by`; a second call's falsy
  reply (an unread one, or an empty object) leaves the first verdict and its producer standing, as v19's `or got` left
  the verdict. (Its return is unchanged so that the checks which stand in for it, `check_overrule` and
  `overrule_strict`, still run: a first form that returned a pair broke them.)
- `CartCheck.check_cart` clears `judged_by`, calls `judged_check`, and reads `by_heavy` from the producer. The
  `model_rows` filter (v18's `answered`, with v19's E) goes: one rule replaces two, and the empty-object route the v19
  brief left open is closed.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-build/make_d.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage as S  # noqa: E402

STEPS = [
    ('edit', 'Runtime.start_counts',
     """        self.replies: dict[tuple[str, str], str] = {}
""",
     """        self.replies: dict[tuple[str, str], str] = {}
        self.replied_by: str | None = None
        self.judged_by: str | None = None
"""),
    ('edit', 'Runtime.ask',
     """        if (kind, prompt) in self.replies:
            self.trace.append({'kind': 'same_prompt', 'call': kind})""",
     """        self.replied_by = None
        if (kind, prompt) in self.replies:
            self.trace.append({'kind': 'same_prompt', 'call': kind})"""),
    ('edit', 'Runtime.ask_models',
     """            if got is not None:
                self.replies[kind, prompt] = json.dumps(got)
                return got""",
     """            if got is not None:
                self.replies[kind, prompt] = json.dumps(got)
                self.replied_by = model
                return got"""),
    ('edit', 'CartCheck.judged_check',
     """        judges = self.judges(limit)
        got = None
        if len(judges) > 1 and (not lead) and (not self.audited) and (self.brief.get('pick') not in ('cheapest', 'most', 'least')):
            got = self.ask('check', prompt)
            if got:
                judges = [HEAVY] if got.get('ok') is False and HEAVY in self.judges(limit) else []
        if judges and (not self.no_credit):
            got = (self.ask('check', prompt, judges) if judges == [LIGHT] else self.ask('check.judges', prompt, judges)) or got
        return got""",
     """        judges = self.judges(limit)
        got, by = (None, None)
        if len(judges) > 1 and (not lead) and (not self.audited) and (self.brief.get('pick') not in ('cheapest', 'most', 'least')):
            got = self.ask('check', prompt)
            by = self.replied_by if got else None
            if got:
                judges = [HEAVY] if got.get('ok') is False and HEAVY in self.judges(limit) else []
        if judges and (not self.no_credit):
            again = self.ask('check', prompt, judges) if judges == [LIGHT] else self.ask('check.judges', prompt, judges)
            if again:
                got, by = (again, self.replied_by)
        self.judged_by = by
        return got"""),
    ('edit', 'CartCheck.check_cart',
     """        rows_before = len(self.model_rows)
        got = self.judged_check(limit, lead, prompt)
        answered = [row for row in self.model_rows[rows_before:] if row.get('call') in ('check', 'check.judges') and 'status' not in row and (not row.get('unread'))]
        by_heavy = bool(answered) and answered[-1].get('model') == HEAVY""",
     """        self.judged_by = None
        got = self.judged_check(limit, lead, prompt)
        by_heavy = self.judged_by == HEAVY"""),
]

if __name__ == '__main__':
    S.build('d', S.STAGES / 'agent_v20_c.py', S.recorded('c'), STEPS,
            changed=['Runtime.start_counts', 'Runtime.ask', 'Runtime.ask_models', 'CartCheck.judged_check', 'CartCheck.check_cart'])
