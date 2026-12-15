"""v20 build, stage 4: F (plan section 2; passed its trial in P1). The light loop call estimated from the episode's usage.

The same three edits as the trial arm (../v20-prep/f-trial/make_v19f.py), but for one key: the `loop_guess` trace entry
names v19's estimate `full`, where the trial arm named it after the version. The gate's team-identity check rejects a
version tag in the submitted source ("string 'v19' matches 'version_tag'"), which the trial arm, never gated, had not
met. `Runtime.note_usage` is node for node the trial arm's; `Runtime.start_counts` also holds D's state. This is the last stage: it also writes
forks/fork_2/agent.py.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-build/make_f.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / 'v20-prep' / 'f-trial'))
import stage as S  # noqa: E402
import make_v19f as TRIAL  # noqa: E402

UNITS = {0: 'Runtime.start_counts', 1: 'Runtime.note_usage', 2: 'Runtime.call_guess'}
STEPS = [('edit', UNITS[i], old.rstrip('\n'), new.rstrip('\n').replace("'v19': round(guess, 5)", "'full': round(guess, 5)"))
         for i, (old, new) in enumerate(TRIAL.EDITS)]

if __name__ == '__main__':
    S.build('f', S.STAGES / 'agent_v20_d.py', S.recorded('d'), STEPS,
            changed=['Runtime.start_counts', 'Runtime.note_usage', 'Runtime.call_guess'], final=True)
