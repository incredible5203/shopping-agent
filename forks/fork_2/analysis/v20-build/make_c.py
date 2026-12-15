"""v20 build, stage 2: C (plan section 2). At the approval step, "not done" with no call is not a pass.

`CartGate.gate`: after its one nudge, a verdict that still lists unproven steps and gives no call goes to `code_gate`,
the code's own approval question. `code_gate` asks only steps that need a message, only while messages and steps
remain, honours forbidden messages and reads a hold reply as a hold. When it lets the order go on, the cart's gate is
marked done as v19 marks it. One trace entry of kind `gate_code_asks` records the steps.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-build/make_c.py
"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage as S  # noqa: E402

STEPS = [
    ('edit', 'CartGate.gate',
     """            if not call or name not in self.schemas or name in ending:
                if not call:
                    self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))""",
     """            if not call and unproven and nudged:
                self.trace.append({'kind': 'gate_code_asks', 'steps': _clip(unproven, 120)})
                go, text = self.code_gate(stage, steps, said)
                if go:
                    self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))
                return (go, text)
            if not call or name not in self.schemas or name in ending:
                if not call:
                    self.gate_ok.add((stage, self.cart_mark() + f'#{self.version}'))"""),
]

if __name__ == '__main__':
    S.build('c', S.STAGES / 'agent_v20_ab.py', S.recorded('ab'), STEPS, changed=['CartGate.gate'])
