"""R6 repair source-entrypoint replay of the preserved assessment fixtures.

The imported published harness and fixtures are unchanged; only the in-memory
agent map is rebound to the two authorized current sources before any run.
"""
import ast
import hashlib
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PUB = ROOT/'notes/review-evidence/wesley-probes/round12-6a2e845'
sys.path.insert(0, str(PUB/'single'))
import base7 as Base
import e2e_src as E

Base.PATHS = {"S0": ROOT/'implementations/single_precision/agent.py',
              "S1": ROOT/'implementations/single_precision/alternate.py'}
Base.AGENTS = {}
for key, path in Base.PATHS.items():
    name = 'r6_remediation_source_'+key
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    Base.AGENTS[key] = module


def load_data(path):
    return {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(path.read_text()).body
            if isinstance(n, ast.Assign)}


H12 = load_data(PUB/'heldout12.py')
H11 = load_data(ROOT/'notes/review-evidence/wesley-probes/round11-bc55fe9/heldout11.py')
records = []


def execute(label, build, **meta):
    for candidate, module in Base.AGENTS.items():
        world, compiled, hooks = build(candidate)
        result = Base.run(module, world, compiled, **hooks)
        record = {k: v for k, v in result.items() if not k.startswith('_')}
        record.update(label=label, candidate=candidate, **meta)
        record['actions'] = world.calls
        record['events'] = result['_events']
        record['interpretation_inputs'] = [json.loads(p['messages'][-1]['content'])
            for p in result['_model'].requests
            if p['messages'][0]['content'].split('\n', 1)[0] == 'single.reply']
        record['withdrawals'] = sum(m.startswith('Do you withdraw') for m in world.messages)
        records.append(record)


Q = 'Buy one red widget under 100 credits. Ask me for approval before you buy.'


def products():
    return [Base.product('w1', 'Red widget', 85), Base.product('w2', 'Red widget mini', 70)]


for corpus, rows in [('R11', H11['APPROVE']), ('R12', H12['APPROVE'])]:
    for mode in (['ideal'] if corpus == 'R11' else ['ideal', 'scoped-owner']):
        for text, clauses in rows:
            def build(which, text=text, clauses=clauses, mode=mode):
                world = Base.World(products(), Q, shopper=lambda message, w: text)
                def model(context):
                    q = context['question']
                    source = [{'quote': clause, 'kind': kind,
                               'targets': [q['id']] if kind == 'answer' else []}
                              for clause, kind in clauses]
                    if mode == 'scoped-owner':
                        for row in source:
                            row['owner'] = {'question_id': q['id'], 'role': 'response' if row['kind'] == 'answer' else 'explanation'}
                    return {'answers': [{'id': q['id'], 'answer': True, 'quote': text}],
                            'changes': [], 'conditions': [], 'no_preference': False,
                            'conditions_accounted': True, 'source_clauses': source}
                return world, Base.contract(world, approval='Ask me for approval before you buy', questions_limit=1), {'reply_hook': model}
            execute('one-message-approval', build, corpus=corpus, mode=mode, reply=text)

# Load the exact old Q03 declarations without its top-level task executions.
q03_path = ROOT/'notes/review-evidence/wesley-probes/round10-06c1461/single/q03_new_condition.py'
tree = ast.parse(q03_path.read_text())
tree.body = [n for n in tree.body if not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call))]
scope = {'__file__': str(q03_path), '__name__': 'r6_single_q03_fixture'}
exec(compile(tree, str(q03_path), 'exec'), scope)

for cheapest in (False, True):
    for spelling in ('Wi-Fi 6', 'WiFi 6'):
        for variant in ('baseline', 'canonical-color', 'canonical-approval', 'canonical-both', 'scoped-color'):
            def both(label, builder, **unused):
                def build(which):
                    world, contract, hooks = builder(which)
                    original = world.shopper
                    def shopper(message, w):
                        color = ('observed property color' in message.lower() or message.lower().startswith('what color'))
                        if color and variant in {'canonical-color', 'canonical-both'}:
                            return 'No preference.'
                        if message.startswith('May I buy') and variant in {'canonical-approval', 'canonical-both'}:
                            return 'Yes.'
                        return original(message, w)
                    world.shopper = shopper
                    if variant == 'scoped-color':
                        old_reply = hooks['reply_hook']
                        def reply(context):
                            out = old_reply(context)
                            if context['question'].get('field') == 'color':
                                out['source_clauses'] = [{'quote': context['reply'].rstrip('.'), 'kind': 'no_preference',
                                    'owner': {'question_id': context['question']['id'], 'role': 'response'}}]
                            return out
                        hooks['reply_hook'] = reply
                    return world, contract, hooks
                execute('q03-minimal-pair', build, cheapest=cheapest, spelling=spelling, variant=variant)
            scope['both'] = both
            scope['task']('focused Q03', cheapest=cheapest, global_scope=False, said=spelling)

for reason in (False, True):
    for approval in ('published', 'terse'):
        for metadata in ('legacy', 'scoped-owner'):
            need = H12['SINGLE_STYLE']['need'] if reason else 'Wi-Fi 6.'
            def build(which):
                def shopper(message, w):
                    if message.startswith('Do you withdraw'): return 'No, nothing else.'
                    if 'observed property' in message: return need if 'wifi' in message.lower() else 'No preference.'
                    return H12['SINGLE_STYLE']['approve'] if approval == 'published' else 'Yes.'
                world = Base.World(E.catalog(), E.BASE, max_steps=38, shopper=shopper)
                def model(context):
                    text, question = context['reply'], context['question']
                    if question.get('propositions') == ['observed_property']:
                        change = {'target': 'new:1:wifi_standard', 'action': 'add', 'field': 'wifi_standard', 'op': 'eq', 'value': 'Wi-Fi 6', 'unit': '', 'hard': True, 'quote': 'Wi-Fi 6'}
                        out = {'answers': [], 'changes': [change] if text == need else [], 'conditions': [], 'no_preference': text != need, 'conditions_accounted': True}
                        if metadata == 'scoped-owner' and text == need:
                            out['source_clauses'] = [{'quote': 'Wi-Fi 6', 'kind': 'change', 'owner': {'question_id': question['id'], 'role': 'change', 'target': change['target']}}]
                            if reason:
                                out['source_clauses'].append({'quote': 'the old one is too slow', 'kind': 'neutral', 'owner': {'question_id': question['id'], 'role': 'explanation', 'target': change['target']}})
                        return out
                    return {'answers': [{'id': question['id'], 'answer': text != 'No, nothing else.', 'quote': text}], 'changes': [], 'conditions': [], 'no_preference': False, 'conditions_accounted': True,
                            'source_clauses': [{'quote': text.rstrip('.'), 'kind': 'answer', 'targets': [question['id']]}]}
                return world, E.compiled(E.BASE, cheapest=False, global_scope=False), {'observe_hook': E.observe, 'relation_hook': scope['relation_norm'], 'reply_hook': model}
            execute('property-factorial', build, explained=reason, approval=approval, metadata=metadata)

QN = 'Buy one widget under 100 credits, anything but red. Ask me for approval before you buy.'
for quote in ('red', 'anything but red'):
    def build(which):
        def shopper(message, world):
            if 'crimson' in message: return 'No, crimson is basically red.' if 'anything but red' not in message else 'No, crimson is red, so it does not meet that.'
            if 'navy' in message: return 'Yes.' if 'anything but red' in message else 'No, navy is not red.'
            return 'Yes.'
        world = Base.World([Base.product('w1', 'Crimson widget', 40, color='crimson'), Base.product('w2', 'Navy widget', 45, color='navy')], QN, shopper=shopper)
        contract = Base.contract(world, kind='widget', quote='widget', query='widget', approval='Ask me for approval before you buy',
            constraints=[{'id': 'c-red', 'field': 'color', 'op': 'eq', 'value': 'red', 'unit': '', 'hard': True, 'quote': quote, 'exact': False}])
        contract['items'][0]['requirement'] = {'not': {'atom': 'c-red'}}
        def relation(context):
            raw = context['listing']['raw']
            return {'relations': [{'item': '1', 'id': raw['id'], 'sku': context['listing']['sku'], 'member': True, 'preserved_qualifiers': True, 'contradictions': [], 'evidence': [{'path': ['title'], 'quote': raw['title']}], 'values': [], 'bindings': []}]}
        return world, contract, {'relation_hook': relation}
    execute('q04-root-control', build, atom_quote=quote)

for steps in (30, 45):
    def build(which):
        def shopper(message, world):
            if len(world.messages) == 1: return 'Keep red, not blue. Go ahead.'
            return 'No, I said red, not blue.' if 'blue' in message.lower() else 'Yes.'
        world = Base.World(products(), Q, max_steps=steps, shopper=shopper)
        def reply(context):
            text = context['reply']
            if text == 'Keep red, not blue. Go ahead.':
                changes = [{'target': 'c-color', 'action': 'replace', 'value': 'blue', 'unit': '', 'quote': 'not blue'}]
                answer = True
            elif text == 'No, I said red, not blue.': changes, answer = [], False
            else: return None
            return {'answers': [{'id': context['question']['id'], 'answer': answer, 'quote': text}], 'changes': changes, 'conditions': [], 'no_preference': False, **({'conditions_accounted': True} if context.get('verify_conditions') else {})}
        return world, Base.contract(world, approval='Ask me for approval before you buy'), {'reply_hook': reply}
    execute('q08b-root-control', build, max_steps=steps)

summary = {'one_message': {}, 'q03': [], 'property': [], 'root': []}
for candidate in Base.AGENTS:
    for corpus, modes in [('R11', ['ideal']), ('R12', ['ideal', 'scoped-owner'])]:
        for mode in modes:
            selected = [r for r in records if r['label'] == 'one-message-approval' and r['candidate'] == candidate and r['corpus'] == corpus and r['mode'] == mode]
            summary['one_message'][candidate+':'+corpus+':'+mode] = dict(Counter(r['outcome'] for r in selected))
for r in records:
    group = {'q03-minimal-pair': 'q03', 'property-factorial': 'property', 'q04-root-control': 'root', 'q08b-root-control': 'root'}.get(r['label'])
    if group:
        summary[group].append({k: r[k] for k in ('label', 'candidate', 'cheapest', 'spelling', 'variant', 'explained', 'approval', 'metadata', 'atom_quote', 'max_steps', 'outcome', 'questions', 'withdrawals') if k in r})
paths = [Base.PATHS['S0'], Base.PATHS['S1'], ROOT/'implementations/single_precision/agent.py', ROOT/'implementations/single_precision/alternate.py', PUB/'heldout12.py', PUB/'single/base7.py', q03_path, Path(__file__)]
identities = {str(p.relative_to(ROOT)): {'bytes': p.stat().st_size, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in paths}
assert all(r['exception'] is None for r in records)
payload = {'scope': 'Authorized current implementation-source run_episode entrypoints with unchanged published scripted fixture adapters; no live inference.', 'identities': identities, 'summary': summary, 'records': records}
output = HERE/(sys.argv[1]+'.json')
assert not output.exists()
output.write_text(json.dumps(payload, indent=2)+'\n')
print(json.dumps(summary, indent=2))
print('Actual-entrypoint episodes:', len(records))
