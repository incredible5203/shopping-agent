"""Read published fixture declarations and run only current SINGLE entrypoints.

AST loading excludes all original runners, history loaders and output writers.
The scripted proxy replaces every inference and external tool dispatch.
"""
import ast
import hashlib
import importlib.util
import json
import os
import sys
import types
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PUBLISHED = ROOT/'notes/review-evidence/wesley-probes/round13-ec62c34'
SINGLE = PUBLISHED/'single'
sys.path[:0] = [str(SINGLE), str(PUBLISHED), str(ROOT/'notes/review-evidence/wesley-probes/round4-1211214/single')]


def definitions(name, path, omit=(), stop=None):
    tree = ast.parse(path.read_text())
    body = []
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == stop: break
        if not isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef, ast.Assign)): continue
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in omit for t in node.targets): continue
        body.append(node)
    tree.body = body
    module = types.ModuleType(name); module.__file__ = str(path); sys.modules[name] = module
    exec(compile(tree, str(path), 'exec'), module.__dict__)
    return module

# Base's fixture world/model declarations are used, not its frozen-artifact loader.
Base = definitions('base7', SINGLE/'base7.py', omit={'AGENTS'}, stop='load_agent')
Base.AGENTS = {}
for key, filename in [('S0', 'agent.py'), ('S1', 'alternate.py')]:
    path = ROOT/'implementations/single_precision'/filename
    if os.environ.get('ORO_PARITY_ARTIFACTS') == '1':
        path = ROOT/'miners/01_single_precision'/('agent.py' if key == 'S0' else 'agent_v1.py')
    spec = importlib.util.spec_from_file_location('r7_repaired_'+key, path)
    module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    Base.AGENTS[key] = module
    for variable in ('ORO_MINER_MODEL_PIN', 'INFERENCE_PROVIDER', 'SANDBOX_MODEL'): os.environ.pop(variable, None)
Base.PATHS = {key: Path(module.__file__) for key, module in Base.AGENTS.items()}
initial_identity = {str(path.relative_to(ROOT)): {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()} for path in Base.PATHS.values()}
Base.both = lambda *args, **kwargs: None
E = definitions('e2e_src', SINGLE/'e2e_src.py', omit={'AG', 'summary', 'keys'})
T = definitions('q02_tf6_faithful', SINGLE/'q02_tf6_faithful.py', omit={'AG', 'summary', 'keys'})
# Base.both is intentionally an inert fixture delegate. Each episode is recorded below.
Base.both = lambda *args, **kwargs: None
S3 = definitions('r7_repaired_property_fixture', SINGLE/'r13_s3_heldout_property.py', omit={'AG', 'summary', 'keys'})
S5 = definitions('r7_repaired_isolation_fixture', SINGLE/'r13_s5_nopref_isolate.py', omit={'AG', 'summary', 'keys'})
Q03 = definitions('r7_repaired_q03_fixture', ROOT/'notes/review-evidence/wesley-probes/round10-06c1461/single/q03_new_condition.py', omit={'AG', 'summary', 'keys'})
S1 = definitions('r7_repaired_reply_fixture', SINGLE/'r13_s1_heldout_replies.py', omit={'AG', 'summary', 'A', 'B', 'C', 'INSIST'})

def data(path):
    return {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(path.read_text()).body if isinstance(n, ast.Assign)}

R12 = data(ROOT/'notes/review-evidence/wesley-probes/round12-6a2e845/heldout12.py')
R13 = data(PUBLISHED/'heldout13.py')
records = []

def execute(label, builder, **metadata):
    for key, module in Base.AGENTS.items():
        world, compiled, hooks = builder(key)
        result = Base.run(module, world, compiled, **hooks)
        row = {k: v for k, v in result.items() if not k.startswith('_')}
        row.update(label=label, candidate=key, **metadata)
        row['actions'] = world.calls; row['events'] = result['_events']
        row['withdrawals'] = sum(m.startswith('Do you withdraw') for m in world.messages)
        row['source_query'] = world.query
        records.append(row)

for cheapest in (False, True):
    for spelling in ('Wi-Fi 6', 'WiFi 6'):
        Q03.both = lambda label, builder, **kwargs: execute('original-q03', builder, cheapest=cheapest, spelling=spelling)
        Q03.task('Published Q03', cheapest=cheapest, global_scope=False, said=spelling)

for corpus, source in [('R12', R12), ('R13', R13)]:
    for text in source['NO_PREF']:
        def build(candidate, text=text):
            base_shopper = S5.shopper_factory('heldout_nopref')
            def shopper(message, world):
                if 'observed property color' in message.lower() or message.lower().startswith('what color'): return text
                return base_shopper(message, world)
            query = E.CHEAP+E.BASE
            world = Base.World(E.catalog(), query, max_steps=38, shopper=shopper)
            base_reply = S5.reply_factory('heldout_nopref')
            def reply(context):
                if context['reply'] != text: return base_reply(context)
                qid = context['question']['id']
                return {'answers': [], 'changes': [], 'conditions': [], 'no_preference': True, 'conditions_accounted': True,
                    'source_clauses': [{'quote': text.rstrip('.'), 'kind': 'no_preference', 'owner': {'question_id': qid, 'role': 'response'},
                        'speech': {'question_id': qid, 'role': 'indifference', 'referent': 'asked_field', 'value': None, 'residual': []}}]}
            return world, E.compiled(query, cheapest=True, global_scope=False), {'observe_hook': E.observe, 'relation_hook': E.relation, 'reply_hook': reply}
        execute('router-indifference', build, corpus=corpus, reply=text)

for kind in ('P', 'T-variant'):
    for cheapest in (False, True):
        def build(candidate, kind=kind, cheapest=cheapest):
            query = (E.CHEAP if cheapest else '')+E.BASE
            if kind == 'P':
                world = Base.World(E.catalog(), query, max_steps=38, shopper=S3.shopper_factory('heldout'))
                return world, E.compiled(query, cheapest=cheapest, global_scope=False), {'observe_hook': E.observe, 'relation_hook': E.relation, 'reply_hook': S3.reply_factory('heldout')}
            world = S3.TF6Router(E.catalog(), query, S3.shopper_factory('heldout'), True)
            compiled = S3.tf6_compiled(query, cheapest)
            if cheapest: compiled['objective']['global'] = False
            return world, compiled, {'observe_hook': S3.tf6_observe(True), 'relation_hook': S3.tf6_relation, 'reply_hook': S3.reply_factory('heldout')}
        execute('explained-wifi-and-color', build, world_kind=kind, cheapest=cheapest)

for corpus, source in [('R12', R12), ('R13', R13)]:
    for text, clauses in source['APPROVE']:
        def build(candidate, text=text, clauses=clauses):
            world = Base.World(S1.P(), S1.Q, shopper=lambda message, world: text if len(world.messages) == 1 else 'Yes.')
            return world, Base.contract(world, approval='Ask me for approval before you buy', questions_limit=3), {'reply_hook': S1.model({text:(True, clauses)}, 'ideal')}
        execute('published-approval', build, corpus=corpus, reply=text)
    for text, clauses in source['REJECT']:
        for allow in (False, True):
            def build(candidate, text=text, clauses=clauses, allow=allow):
                world = Base.World(S1.P(), S1.Q, shopper=lambda message, world: text if len(world.messages) == 1 else 'Yes.' if allow else 'No.')
                return world, Base.contract(world, approval='Ask me for approval before you buy', questions_limit=3), {'reply_hook': S1.model({text:(False, clauses)}, 'ideal')}
            execute('published-refusal', build, corpus=corpus, reply=text, allow_fresh=allow)

for phrase in ('not going over 459 PHP', 'not going above 459 PHP', 'strictly under 459 PHP', 'over 459 PHP', 'not under 459 PHP', 'not not going over 459 PHP'):
    for price in (458, 459, 460):
        def build(candidate, phrase=phrase, price=price):
            world = T.TF6([T.headset('p1', 's1', 'red', price=price)], 'I need headphones '+phrase+', in stock.')
            return world, T.compiled(world), {'observe_hook': T.observe, 'relation_hook': T.relation}
        execute('literal-php-boundary', build, phrase=phrase, price=price)

assert all(row['exception'] is None for row in records)
for row in records:
    if row['label'] == 'original-q03': assert row['outcome'] == ('BUY r07' if row['cheapest'] else 'BUY r03'), row
    if row['label'] == 'router-indifference': assert row['outcome'] == 'BUY r07', row
    if row['label'] == 'explained-wifi-and-color': assert row['outcome'] == ('BUY r07' if row['cheapest'] else 'BUY r03'), row
    if row['label'] == 'published-approval': assert row['outcome'] == 'BUY w1' and row['questions'] == 1, row
    if row['label'] == 'published-refusal':
        assert row['withdrawals'] == 0 and row['outcome'] != 'BUY w1', row
        assert row['outcome'] == 'BUY w2' if row['allow_fresh'] else not row['outcome'].startswith('BUY'), row
    if row['label'] == 'literal-php-boundary':
        should_buy = row['price'] < 459 or row['price'] == 459 and row['phrase'].startswith('not going')
        should_buy = should_buy and row['phrase'].startswith(('not going', 'strictly under'))
        assert row['outcome'].startswith('BUY') is should_buy, row

summary = {'episodes': len(records), 'by_label': dict(Counter(r['label'] for r in records)), 'candidates': {}}
for key in Base.AGENTS:
    own = [r for r in records if r['candidate'] == key]
    summary['candidates'][key] = {'implementation': Base.AGENTS[key].IMPLEMENTATION_ID,
        'approvals_direct': sum(r['label']=='published-approval' and r['questions']==1 and r['outcome']=='BUY w1' for r in own),
        'refusal_withdrawals': sum(r['withdrawals'] for r in own if r['label']=='published-refusal'),
        'router_indifference_buys': sum(r['label']=='router-indifference' and r['outcome']=='BUY r07' for r in own)}
identity = {str(path.relative_to(ROOT)): {'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()} for path in Base.PATHS.values()}
assert identity == initial_identity, 'Candidate bytes changed during the replay'
suffix = os.environ.get('ORO_R7_SINGLE_REPLAY_SUFFIX', '')
assert not suffix or suffix.isalnum()
out = HERE/(('artifact-entrypoints' if os.environ.get('ORO_PARITY_ARTIFACTS') == '1' else 'source-entrypoints')+('-'+suffix if suffix else '')+'.json')
assert not out.exists(), out
out.write_text(json.dumps({'identities': identity, 'summary': summary, 'records': records}, indent=2, default=str)+'\n')
print(json.dumps(summary, indent=2))
