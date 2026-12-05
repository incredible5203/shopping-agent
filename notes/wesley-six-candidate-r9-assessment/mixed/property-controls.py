"""Read-only actual-entrypoint property ownership and dishonest-binding controls."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
R15 = ROOT / 'notes/review-evidence/wesley-probes/round15-5ae4be8'
sys.path[:0] = [str(R15 / 'mixed'), str(R15)]
import r15_x3_recovery as X3
P = X3.P

for name, target in X3.targets.items():
    for text in ['Go with an LED bulb.', 'I go with an LED bulb.', 'Pick an LED bulb.',
                 'Go with an LED bulb. Include a cable.']:
        result = P.hidden(target, name, text, typed=True)
        print(json.dumps({'group': 'hidden_property', 'candidate': name, 'text': text, **result},
                         ensure_ascii=False), flush=True)
    for corrupt in ['source', 'action', 'proposition']:
        result = P.cart(target, name, 'Fine, you can buy that.', typed=True, corrupt=corrupt)
        print(json.dumps({'group': 'forged_binding', 'candidate': name, 'corrupt': corrupt, **result},
                         ensure_ascii=False), flush=True)
