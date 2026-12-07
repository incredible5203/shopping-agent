"""R21-M6: does the new bounded money question recover a fresh money phrase? Mirrors Kevin's
tests/test_multi_r10_remediation.test_ordinary_compilation_money_gap_uses_existing_bounded_diagnostic (honest compile
retry returning money_uncertainty {quote}), with the round-21 money phrases ('459 PHP' -> '30 credits') and four shopper
answers to the money question: a natural statement of the relation, the bare relation ('minimal'), Kevin's 'Replace "<source>" with ...' form, and
'Yes.'. The shopper answers 'Yes.' to every purchase question and the chosen answer to any other question (the
first version answered the first question whatever it was; its output is kept as .first.out). Widget A costs 30 (inclusive phrases) or 29 (strict). Correct: purchase after a truthful answer; none after 'Yes.'.
MULTI_TARGET_DIR (optional) points at other agent.py / agent_v1.py files."""
import copy, json, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(Path(__file__).resolve().parents[1])); sys.path.insert(0, str(ROOT / 'tests'))
import test_multi_r10_remediation as MR
import heldout21 as H21
base = Path(os.environ.get('MULTI_TARGET_DIR') or ROOT / 'miners/02_multi_optimizer')
totals = {}
for name in ('agent.py', 'agent_v1.py'):
    target = base / name
    for phrase in H21.INCLUSIVE + H21.STRICT:
        strict = phrase in H21.STRICT
        source = phrase.replace('459 PHP', '30 credits')
        natural = 'It is an upper limit: under 30 credits, so exactly 30 is too much.' if strict else 'It is an upper limit: at most 30 credits, and exactly 30 is fine.'
        replace = 'Replace "' + source + '" with ' + ('under 30 credits.' if strict else 'at most 30 credits.')
        minimal = ('Under' if strict else 'At most') + ' 30 credits.'
        for kind, answer in (('natural', natural), ('minimal', minimal), ('replace', replace), ('bare_yes', 'Yes.')):
            c = MR.compiled(); c['budget'] = {'value': 30, 'unit': 'credits', 'quote': '30 credits'}
            question = MR.QUERY.replace('within 100 credits', source)
            world = MR.h.World([MR.h.product('a', 'Widget A', 29 if strict else 30)], question,
                               shopper=lambda q, w, answer=answer: 'Yes.' if q.startswith('May I buy') else answer)
            seen = []
            def retry(index, payload, proxy, c=c, source=source, seen=seen):
                if proxy.purpose(payload) != 'compile': return NotImplemented
                data = json.loads(payload['messages'][-1]['content']); repair = data.get('repair', {})
                diagnostic = repair.get('monetary_diagnostic') or repair.get('spending_diagnostic')
                if not diagnostic: return NotImplemented
                seen.append(1); fixed = copy.deepcopy(c); fixed['money_uncertainty'] = {'quote': source}
                return {'model': payload['model'], 'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(fixed)}}], 'usage': {'cost': 0.001, 'prompt_tokens': 10, 'completion_tokens': 5}}
            err = None
            try: MR.execute(target, world, c, reject=retry)
            except AssertionError as exc: err = repr(exc)[:160]
            bought = bool(world.purchases)
            ok = bought if kind != 'bare_yes' else not bought
            totals.setdefault((name, kind), []).append(ok)
            print(json.dumps({'target': name, 'source': source, 'answer_kind': kind, 'answer': answer, 'bought': bought, 'diagnostic_seen': bool(seen), 'messages': [m[:120] for m in world.messages], 'error': err}, ensure_ascii=False), flush=True)
for (name, kind), oks in totals.items():
    print(f'SUMMARY {name} {kind}: correct {sum(oks)} of {len(oks)}')
