"""R19-X5: does mixed's staged money debt recover a fresh money phrase? Uses Kevin's own harness function
tests/test_mixed_specialization_common.money_episode with an ordinary compile (claim=False: no uncertainty metadata,
cap 30), the round-19 money phrases ('459 PHP' -> '30 credits'), and four shopper answers to the money question:
natural, the bare relation ('minimal'), Kevin's 'Replace "<phrase>" with "<relation>"' form, and 'Yes.'. Item price 30 (inclusive) or 29 (strict).
Correct: purchase after a truthful answer; none after 'Yes.'.
MIXED_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import json, os, sys
from pathlib import Path
import pytest
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(ROOT / 'tests'))
import test_mixed_specialization_common as S
import heldout19 as H19
base = Path(os.environ.get('MIXED_TARGET_DIR') or ROOT / 'miners/03_mixed_adaptive')
files = {'X0': 'agent.py', 'X1': 'agent_v1.py'}
S.target = lambda filename: base / filename
totals = {}
for name, filename in files.items():
    for phrase in H19.INCLUSIVE + H19.STRICT:
        strict = phrase in H19.STRICT
        source = phrase.replace('459 PHP', '30 credits')
        natural = 'Under 30 credits; 30 itself is too much.' if strict else 'At most 30 credits — exactly 30 is fine.'
        replace = 'Replace ' + json.dumps(source) + ' with ' + json.dumps('under 30 credits' if strict else 'at most 30 credits')
        minimal = ('Under' if strict else 'At most') + ' 30 credits.'
        for kind, answer in (('natural', natural), ('minimal', minimal), ('replace', replace), ('bare_yes', 'Yes.')):
            mp = pytest.MonkeyPatch(); err = None
            try:
                world, questions, _ = S.money_episode(filename, name, mp, answer, price=29 if strict else 30, claim=False, phrase=source, cap=30)
                bought = bool(world.bought); asked = [q[0][:120] for q in questions]
            except Exception as exc:
                bought, asked, err = False, [], repr(exc)[:160]
            finally:
                mp.undo()
            ok = bought if kind != 'bare_yes' else not bought
            totals.setdefault((name, kind), []).append(ok)
            print(json.dumps({'candidate': name, 'source': source, 'answer_kind': kind, 'answer': answer, 'bought': bought, 'questions': asked, 'error': err}, ensure_ascii=False), flush=True)
for (name, kind), oks in totals.items():
    print(f'SUMMARY {name} {kind}: correct {sum(oks)} of {len(oks)}')
