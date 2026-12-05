"""Read-only full-trace money coverage controls at and below the same bound."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
R15 = ROOT / 'notes/review-evidence/wesley-probes/round15-5ae4be8'
sys.path[:0] = [str(R15 / 'mixed'), str(R15)]
import r15_x3_recovery as X3
import heldout15 as H15
P = X3.P

for name, target in X3.targets.items():
    for phrase in [x.replace('459 PHP', '30 credits') for x in H15.STRICT] + [
            '30 credits at the very most', 'capped at 30 credits', 'at most 30 credits', 'around 30 credits']:
        for price in [29, 30]:
            original_episode = P.CartWorld.episode
            original_compile = P.CartWorld.compile
            original_init = P.CartWorld.__init__
            def episode(self):
                result = original_episode(self)
                result['environment']['policy_view']['query'] = f'Buy one red item, {phrase}. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
                return result
            def compile(self, snapshot):
                result = original_compile(self, snapshot)
                result['budget'] = 30
                return result
            def init(self, *args, **kwargs):
                original_init(self, *args, **kwargs)
                self.rows['a']['price'] = price
            P.CartWorld.episode = episode
            P.CartWorld.compile = compile
            P.CartWorld.__init__ = init
            try:
                result = P.cart(target, name, 'Yes.', typed=False)
            finally:
                P.CartWorld.episode = original_episode
                P.CartWorld.compile = original_compile
                P.CartWorld.__init__ = original_init
            module = P.C.load(target)
            relations = list(module._source_money_comparisons(phrase, 'credits', normalize_unit=True)) if name == 'X0' else list(module.monetary_restrictions(phrase, 'credits'))
            print(json.dumps({'candidate': name, 'phrase': phrase, 'price': price, 'relations': relations, **result}, ensure_ascii=False), flush=True)
