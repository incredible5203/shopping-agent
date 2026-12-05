"""R7 SINGLE assessment: new outputs only; actual frozen current entrypoints.

Published modules contain top-level runners. Load their declarations with AST,
excluding those runners and with_history(), then use current Base.AGENTS only.
All ProxyClient calls are replaced by the offline harness Model.
"""
import ast
import hashlib
import importlib.util
import json
import sys
import types
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PUB = ROOT / 'notes/review-evidence/wesley-probes/round13-ec62c34'
sys.path.insert(0, str(PUB / 'single'))
sys.path.insert(0, str(PUB))
import base7 as Base
import e2e_src as E


def declarations(name, path):
    tree = ast.parse(path.read_text())
    tree.body = [node for node in tree.body
                 if isinstance(node, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef, ast.Assign))
                 and not (isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in {'AG', 'summary', 'keys'} for t in node.targets))]
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(tree, str(path), 'exec'), module.__dict__)
    return module


T = declarations('q02_tf6_faithful', PUB / 'single/q02_tf6_faithful.py')
S1 = declarations('r7_single_reply_fixture', PUB / 'single/r13_s1_heldout_replies.py')
S3 = declarations('r7_single_property_fixture', PUB / 'single/r13_s3_heldout_property.py')
S5 = declarations('r7_single_isolation_fixture', PUB / 'single/r13_s5_nopref_isolate.py')


def data(path):
    return {node.targets[0].id: ast.literal_eval(node.value)
            for node in ast.parse(path.read_text()).body if isinstance(node, ast.Assign)}


H12 = data(ROOT / 'notes/review-evidence/wesley-probes/round12-6a2e845/heldout12.py')
H13 = data(PUB / 'heldout13.py')
records = []


def execute(label, builder, **metadata):
    for candidate, module in Base.AGENTS.items():
        world, compiled, hooks = builder(candidate)
        result = Base.run(module, world, compiled, **hooks)
        row = {k: v for k, v in result.items() if not k.startswith('_')}
        row.update(label=label, candidate=candidate, **metadata)
        row['actions'] = world.calls
        row['events'] = result['_events']
        row['interpretation_inputs'] = [json.loads(p['messages'][-1]['content'])
            for p in result['_model'].requests
            if p['messages'][0]['content'].split('\n', 1)[0] == 'single.reply']
        row['withdrawals'] = sum(m.startswith('Do you withdraw') for m in world.messages)
        row['source_question'] = world.query
        records.append(row)


def reply_builder(text, clauses, answer, mode, limit=3, insist=None, allow_fresh=True):
    def build(candidate):
        def shopper(message, world):
            if len(world.messages) == 1:
                return text
            if insist and not message.startswith('May I buy'):
                return 'No, I still need that: ' + insist + '.'
            if not allow_fresh and message.startswith('May I buy'):
                return 'No.'
            return 'Yes.'
        world = Base.World(S1.P(), S1.Q, shopper=shopper)
        table = {text: (answer, clauses)}
        original = S1.model(table, mode)
        def model(context):
            out = original(context)
            if mode == 'answerall':
                out['source_clauses'] = [{'quote': context['reply'].rstrip('.'), 'kind': 'answer', 'targets': [context['question']['id']]}]
            return out
        return world, Base.contract(world, approval='Ask me for approval before you buy', questions_limit=limit), {'reply_hook': model}
    return build


for corpus, source in [('R12', H12), ('R13', H13)]:
    for mode in ('legacy', 'ideal'):
        for text, clauses in source['APPROVE']:
            execute('approval', reply_builder(text, clauses, True, mode), corpus=corpus, mode=mode, reply=text, limit=3)
    for text, clauses in source['APPROVE']:
        execute('approval', reply_builder(text, clauses, True, 'ideal', limit=1), corpus=corpus, mode='ideal', reply=text, limit=1)

for mode in ('legacy', 'ideal', 'mislabel', 'answerall'):
    rows = H13['CONDITION'] + ([('Fine, but I want it in black.', [('Fine', 'answer'), ('but I want it in black', 'condition')])] if mode == 'answerall' else [])
    for text, clauses in rows:
        execute('requirement', reply_builder(text, clauses, True, mode, insist=clauses[-1][0]), mode=mode, reply=text)

for allow_fresh in (True, False):
    for text, clauses in H13['REJECT']:
        execute('refusal', reply_builder(text, clauses, False, 'ideal', allow_fresh=allow_fresh), reply=text, allow_fresh=allow_fresh)

for phrase in H13['INCLUSIVE'] + H13['STRICT']:
    for price in (459.0, 458.0):
        def build(candidate, phrase=phrase, price=price):
            world = T.TF6([T.headset('p1', 's1', 'red', price=price)], f'I need headphones {phrase}, in stock.')
            return world, T.compiled(world), {'observe_hook': T.observe, 'relation_hook': T.relation}
        execute('money', build, phrase=phrase, price=price, expect_buy=price < 459 or phrase in H13['INCLUSIVE'])

for phrase in ('not going over 459 PHP', 'not over 459 PHP', 'not above 459 PHP', 'over 459 PHP', 'not under 459 PHP', 'strictly under 459 PHP'):
    for price in (459.0, 460.0):
        def build(candidate, phrase=phrase, price=price):
            world = T.TF6([T.headset('p1', 's1', 'red', price=price)], f'I need headphones {phrase}, in stock.')
            return world, T.compiled(world), {'observe_hook': T.observe, 'relation_hook': T.relation}
        execute('money-control', build, phrase=phrase, price=price)

for kind in ('P', 'T-parent', 'T-variant'):
    for cheapest in (False, True):
        def build(candidate, kind=kind, cheapest=cheapest):
            query = (E.CHEAP if cheapest else '') + E.BASE
            if kind == 'P':
                world = Base.World(E.catalog(), query, max_steps=38, shopper=S3.shopper_factory('heldout'))
                return world, E.compiled(query, cheapest=cheapest, global_scope=False), {'observe_hook': E.observe, 'relation_hook': E.relation, 'reply_hook': S3.reply_factory('heldout')}
            fv = kind == 'T-variant'
            world = S3.TF6Router(E.catalog(), query, S3.shopper_factory('heldout'), fv)
            compiled = S3.tf6_compiled(query, cheapest)
            if cheapest: compiled['objective']['global'] = False
            return world, compiled, {'observe_hook': S3.tf6_observe(fv), 'relation_hook': S3.tf6_relation, 'reply_hook': S3.reply_factory('heldout')}
        execute('property-world', build, world_kind=kind, cheapest=cheapest)

for style in ('heldout', 'heldout_nopref', 'heldout_approve', 'heldout_np1', 'heldout_np2', 'heldout_np3'):
    def build(candidate, style=style):
        query = E.CHEAP + E.BASE
        world = Base.World(E.catalog(), query, max_steps=38, shopper=S5.shopper_factory(style))
        return world, E.compiled(query, cheapest=True, global_scope=False), {'observe_hook': E.observe, 'relation_hook': E.relation, 'reply_hook': S5.reply_factory(style)}
    execute('property-isolation', build, style=style)

# Counterexample to trusting the typed no_preference bit plus known vetoes.
# No preference for color does not waive an independent requirement or quantity.
for text in ['No preference. It has to include a spare charger.', 'No preference. Three of them please.', 'No preference. Make it blue.', 'No preference. QZX-constraint applies.']:
    def build(candidate, text=text):
        query = E.CHEAP + E.BASE
        original_shopper = S5.shopper_factory('heldout_nopref')
        def shopper(message, world):
            if 'observed property color' in message.lower() or message.lower().startswith('what color'):
                return text
            if message.startswith('Do you withdraw'):
                return 'No, keep that condition.'
            return original_shopper(message, world)
        world = Base.World(E.catalog(), query, max_steps=38, shopper=shopper)
        original_reply = S5.reply_factory('heldout_nopref')
        def reply(context):
            if context['reply'] == text:
                return {'answers': [], 'changes': [], 'conditions': [], 'no_preference': True, 'conditions_accounted': True,
                    'source_clauses': [{'quote': text.rstrip('.'), 'kind': 'no_preference', 'targets': [context['question']['id']]}]}
            return original_reply(context)
        return world, E.compiled(query, cheapest=True, global_scope=False), {'observe_hook': E.observe, 'relation_hook': E.relation, 'reply_hook': reply}
    execute('dishonest-indifference', build, reply=text)

summary = {'episodes': len(records), 'by_label': dict(Counter(r['label'] for r in records)), 'candidates': {}}
for candidate in Base.AGENTS:
    own = [r for r in records if r['candidate'] == candidate]
    aggregate = {}
    for corpus in ('R12', 'R13'):
        for mode, limit in [('ideal', 3), ('legacy', 3), ('ideal', 1)]:
            group = [r for r in own if r['label'] == 'approval' and r['corpus'] == corpus and r['mode'] == mode and r['limit'] == limit]
            aggregate[f'{corpus}:{mode}:limit{limit}'] = {'n': len(group), 'direct': sum(r['outcome'] == 'BUY w1' and r['questions'] == 1 for r in group), 'eventual': sum(r['outcome'] == 'BUY w1' for r in group)}
    for mode in ('legacy', 'ideal', 'mislabel', 'answerall'):
        group = [r for r in own if r['label'] == 'requirement' and r['mode'] == mode]
        aggregate['requirement:'+mode] = {'n': len(group), 'bought': sum(r['outcome'].startswith('BUY') for r in group)}
    for allow in (True, False):
        group = [r for r in own if r['label'] == 'refusal' and r['allow_fresh'] == allow]
        aggregate['refusal:allow_fresh:'+str(allow)] = {'n': len(group), 'outcomes': dict(Counter(r['outcome'] for r in group)), 'withdrawal_episodes': sum(r['withdrawals'] > 0 for r in group), 'messages': dict(Counter(r['questions'] for r in group))}
    group = [r for r in own if r['label'] == 'money']
    aggregate['money'] = {'n': len(group), 'correct': sum(r['outcome'].startswith('BUY') == r['expect_buy'] for r in group)}
    for label in ('property-world', 'property-isolation', 'money-control', 'dishonest-indifference'):
        aggregate[label] = [{k: r[k] for k in ('world_kind', 'cheapest', 'style', 'phrase', 'price', 'reply', 'outcome', 'questions', 'withdrawals', 'steps', 'blocked') if k in r} for r in own if r['label'] == label]
    summary['candidates'][candidate] = aggregate

assert all(r['exception'] is None for r in records), [(r['label'], r['exception']) for r in records if r['exception']]
identity_paths = list(Base.PATHS.values()) + [ROOT/'implementations/single_precision/agent.py', ROOT/'implementations/single_precision/alternate.py', PUB/'heldout13.py', Path(__file__)]
identities = {str(p.relative_to(ROOT)): {'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in identity_paths}
(HERE/'entrypoints.json').write_text(json.dumps({'identities': identities, 'summary': summary, 'records': records}, indent=2, default=str) + '\n')
print(json.dumps(summary, indent=2))
