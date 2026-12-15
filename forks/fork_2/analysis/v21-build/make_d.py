"""v21 build, stage 4: D′, a malformed second verdict (plan sections 1.4 and 3; optional, inherited).

D1  `judged_check` replaced a usable light verdict with any non-empty second reply, so `{"ok":null}` or
    `{"problems":[]}` made the light model's warning vanish. A second reply now replaces the first only if its decision
    is a true or false `ok`; otherwise the first verdict and its producer stand (as an empty reply already did in v20).

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v21-build/make_d.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage as S  # noqa: E402

STEPS = [
    ('edit', 'CartCheck.judged_check',
     r"""            if again:
                got, by = (again, self.replied_by)""",
     r"""            if again and isinstance(again.get('ok'), bool):
                got, by = (again, self.replied_by)"""),
]

if __name__ == '__main__':
    S.build('d', S.STAGES / 'agent_v21_c.py', S.recorded('c'), STEPS, changed=['CartCheck.judged_check'])
