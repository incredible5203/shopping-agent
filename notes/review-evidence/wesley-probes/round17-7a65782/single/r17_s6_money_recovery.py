"""R17-S6: does the new bounded money question recover a fresh money phrase? Uses Kevin's own harness function
tests/test_single_r10_remediation.money_case (honest compile retry: on the native monetary diagnostic the scripted model
returns the partial request with money_debts). Only the source phrase (round-17 money phrases, '459 PHP' -> '100 credits')
and the shopper's answer to the money question differ from his tests. Price 100 for inclusive phrases, 99 for strict
ones, so every row's correct outcome after a truthful answer is a purchase; a bare 'Yes.' must not complete.
Answers: natural restatement (what the question asks for), the bare restated relation ('minimal'), Kevin's 'Replace "<source>" with ...' form, and 'Yes.'.
SINGLE_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import importlib.util, json, os, sys
from pathlib import Path
import pytest
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(ROOT / 'tests')); sys.path.insert(0, str(ROOT.parents[1] / 'public' / 'oro')); sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import test_single_r10_remediation as SR
import heldout17 as H17
base = Path(os.environ.get('SINGLE_TARGET_DIR') or ROOT / 'miners/01_single_precision')
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
totals = {}
for name in ('agent.py', 'agent_v1.py'):
    module = load(base / name, 'r17_s6_' + name.replace('.', '_'))
    for phrase in H17.INCLUSIVE + H17.STRICT:
        strict = phrase in H17.STRICT
        source = phrase.replace('459 PHP', '100 credits'); source = source[0].upper() + source[1:]
        natural = 'Under 100 credits; 100 itself is too much.' if strict else 'At most 100 credits — exactly 100 is fine.'
        replace = 'Replace ' + json.dumps(source) + ' with ' + ('Below' if strict else 'At most') + ' 100 credits.'
        minimal = ('Below' if strict else 'At most') + ' 100 credits.'
        for kind, answer in (('natural', natural), ('minimal', minimal), ('replace', replace), ('bare_yes', 'Yes.')):
            mp = pytest.MonkeyPatch()
            try:
                world, client, events = SR.money_case(module, mp, source=source, price=99 if strict else 100, strict=strict, response=answer)
            except Exception as exc:
                world, events = None, []; err = repr(exc)[:160]
            else:
                err = None
            finally:
                mp.undo()
            bought = bool(world and world.purchases)
            questions = [c['args'].get('message', '')[:120] for c in (world.calls if world else []) if c['name'] == 'AskShopper']
            ok = bought if kind != 'bare_yes' else not bought
            totals.setdefault((name, kind), []).append(ok)
            print(json.dumps({'target': name, 'source': source, 'answer_kind': kind, 'answer': answer, 'bought': bought, 'questions': questions, 'error': err}, ensure_ascii=False), flush=True)
for (name, kind), oks in totals.items():
    print(f'SUMMARY {name} {kind}: correct {sum(oks)} of {len(oks)}')
