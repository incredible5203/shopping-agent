"""Historical Q03 chronology and current fabricated-owner controls, offline."""
import ast
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT/'notes/review-evidence/wesley-probes/round12-6a2e845/single'))
import base7 as Base

path = ROOT/'notes/review-evidence/wesley-probes/round10-06c1461/single/q03_new_condition.py'
tree = ast.parse(path.read_text())
tree.body = [n for n in tree.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call))]
ns = {'__file__': str(path), '__name__': 'r6_q03_history'}
exec(compile(tree, str(path), 'exec'), ns)
records, identities = [], {}


def save(label, candidate, module, world, contract, hooks, **metadata):
    result = Base.run(module, world, contract, **hooks)
    assert result['exception'] is None
    record = {k: v for k, v in result.items() if not k.startswith('_')}
    record.update(label=label, candidate=candidate, actions=world.calls, **metadata)
    records.append(record)


with tempfile.TemporaryDirectory(prefix='oro-r6-single-history-') as temporary:
    for rev in ('06c1461', 'bc55fe9'):
        modules = {}
        for candidate, source in [('S0', 'agent.py'), ('S1', 'alternate.py')]:
            name = 'implementations/single_precision/'+source
            data = subprocess.check_output(['git', 'show', rev+':'+name], cwd=ROOT)
            target = Path(temporary)/(candidate+rev+'.py'); target.write_bytes(data)
            spec = importlib.util.spec_from_file_location('r6_hist_'+candidate+rev, target)
            module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
            modules[candidate] = module
            identities[rev+':'+name] = {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data), 'implementation_id': module.IMPLEMENTATION_ID}
        for cheapest in (False, True):
            for spelling in ('Wi-Fi 6', 'WiFi 6'):
                def both(label, builder, **unused):
                    for candidate, module in modules.items():
                        world, contract, hooks = builder(candidate)
                        save('historical-q03', candidate, module, world, contract, hooks, revision=rev, cheapest=cheapest, spelling=spelling)
                ns['both'] = both
                ns['task']('historical Q03', cheapest=cheapest, global_scope=False, said=spelling)

Q = 'Buy one red widget under 100 credits. Ask me for approval before you buy.'
for text, allowed in [('Buy it.', True), ('Buy it. Solar powered.', False),
                      ('Buy it, a matching fuse in the box.', False),
                      ('Buy it. Two of them, actually.', False),
                      ('Buy it. I need it by tomorrow.', False)]:
    for candidate, module in Base.AGENTS.items():
        def shopper(message, world):
            return text if len(world.messages) == 1 else 'No, keep that condition.' if message.startswith('Do you withdraw') else 'Yes.'
        world = Base.World([Base.product('w1', 'Red widget', 30)], Q, shopper=shopper)
        def reply(context):
            actual = context['reply']; question = context['question']
            return {'answers': [{'id': question['id'], 'answer': actual.startswith('Buy') or actual == 'Yes.', 'quote': actual}],
                    'changes': [], 'conditions': [], 'conditions_accounted': True, 'no_preference': False,
                    'source_clauses': [{'quote': actual.rstrip('.'), 'kind': 'answer', 'targets': [question['id']],
                        'owner': {'question_id': question['id'], 'role': 'response'}}]}
        save('fabricated-whole-source-owner', candidate, module, world, Base.contract(world, approval='Ask me for approval before you buy', questions_limit=3), {'reply_hook': reply}, reply=text, expected_purchase=allowed)

payload = {'scope': 'Prior private Git sources and current run_episode with local scripted proxies only; no archived winners.', 'historical_sources': identities, 'records': records}
(HERE/'history-and-guards.json').write_text(json.dumps(payload, indent=2)+'\n')
for row in records:
    print(row['label'], row['candidate'], row.get('revision'), row.get('cheapest'), row.get('spelling'), row.get('reply'), '->', row['outcome'], 'questions=', row['questions'])
print('Actual-entrypoint episodes:', len(records))
