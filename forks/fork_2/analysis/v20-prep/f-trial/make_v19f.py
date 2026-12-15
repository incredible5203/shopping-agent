"""A trial arm for the v20 plan's change F: v19 with the light model's loop call estimated from the episode's usage.

Built from forks/fork_2/agent_v19.py; three units change (README.md beside this file):
- `Runtime.start_counts`: two states, `loop_paid` (the prompt cost of the last light loop call) and `prompt_rate` (the
  highest prompt cost per prompt token among the episode's light calls).
- `Runtime.note_usage`: both are set from the provider's usage (the prompt part of `cost_details`; the whole cost when
  the split is missing).
- `Runtime.call_guess`: for a loop call of the light model after an earlier one, the estimate is the smaller of v19's
  and 2 x 1.25 x (loop_paid + the prompt's growth in tokens x prompt_rate + the highest completion cost of its loop
  calls). The growth is scaled from the prompt's size as `loop_seen` already does. When F's estimate is the smaller,
  one trace entry of kind `loop_guess` records both, so a run can be checked call by call.

Usage (repository root):  python3 -I -B forks/fork_2/analysis/v20-prep/f-trial/make_v19f.py
"""
import ast
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[5]
V19 = ROOT / 'forks/fork_2/agent_v19.py'
OUT = Path(__file__).resolve().parent / 'v19f.py'
V19_SHA = '23d81f9c26caa4abba3177b448acdafd4f2784c0a6c20f6b663b899f620e360c'
EDITS = [
    ("""        self.loop_seen: tuple[int, int] | None = None
""", """        self.loop_seen: tuple[int, int] | None = None
        self.loop_paid = 0.0
        self.prompt_rate = 0.0
"""),
    ("""            self.note_rates(usage, model, ticket.kind, _chars(messages))
""", """            self.note_rates(usage, model, ticket.kind, _chars(messages))
            if model == LIGHT and isinstance(row.get('in'), int) and (row['in'] > 0):
                split = usage.get('cost_details') if isinstance(usage.get('cost_details'), dict) else {}
                given = split.get('upstream_inference_prompt_cost')
                given = float(given) if isinstance(given, (int, float)) else float(usage['cost'])
                self.prompt_rate = max(self.prompt_rate, given / row['in'])
                if ticket.kind == 'loop':
                    self.loop_paid = given
"""),
    ("""        return (_chars(messages) * rate + out) * GUESS_MARGIN
""", """        guess = (_chars(messages) * rate + out) * GUESS_MARGIN
        if kind == 'loop' and model == LIGHT and seen and self.loop_seen and self.loop_seen[1] and (self.loop_paid > 0) and (self.prompt_rate > 0):
            grown = max(0.0, _sized(messages) * self.loop_seen[0] / self.loop_seen[1] - self.loop_seen[0])
            cached = 2 * GUESS_MARGIN * (self.loop_paid + grown * self.prompt_rate + max(seen))
            if cached < guess:
                self.trace.append({'kind': 'loop_guess', 'v19': round(guess, 5), 'f': round(cached, 5), 'cost': round(self.cost, 5)})
                guess = cached
        return guess
"""),
]


def units(text):
    out = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.ClassDef):
            for f in node.body:
                if isinstance(f, ast.FunctionDef):
                    out[f'{node.name}.{f.name}'] = ast.dump(f)
    return out


def main():
    raw = V19.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == V19_SHA, 'agent_v19.py is not v19'
    text = raw.decode('utf-8')
    for old, new in EDITS:
        assert text.count(old) == 1, old[:60]
        text = text.replace(old, new)
    compile(text, 'v19f', 'exec')
    before, after = units(raw.decode('utf-8')), units(text)
    changed = sorted(k for k in after if after[k] != before.get(k))
    assert changed == ['Runtime.call_guess', 'Runtime.note_usage', 'Runtime.start_counts'], changed
    OUT.write_text(text)
    data = text.encode()
    print(f'units that differ from v19: {", ".join(changed)}')
    print(f'written {OUT.relative_to(ROOT)}: {len(data)} bytes, SHA-256 {hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
