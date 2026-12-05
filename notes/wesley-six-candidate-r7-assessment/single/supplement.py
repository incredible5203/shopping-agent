"""Supplementary Q03, richer field-bound indifference and static history evidence."""
import ast
import json
import re
import subprocess
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / 'notes/review-evidence/wesley-probes/round13-ec62c34'))
sys.path.insert(0, str(HERE.parents[2] / 'notes/review-evidence/wesley-probes/round13-ec62c34/single'))
path = HERE / 'assess_entrypoints.py'
tree = ast.parse(path.read_text())
tree.body = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.Assign))
             and not (isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in {'summary', 'identity_paths', 'identities'} for t in n.targets))]
scope = {'__file__': str(path), '__name__': 'r7_single_supplement_definitions'}
exec(compile(tree, str(path), 'exec'), scope)
Base, E, execute = scope['Base'], scope['E'], scope['execute']
ROOT, PUB = scope['ROOT'], scope['PUB']
Q03 = scope['declarations']('r7_single_q03_fixture', ROOT / 'notes/review-evidence/wesley-probes/round10-06c1461/single/q03_new_condition.py')

for cheapest in (False, True):
    for spelling in ('Wi-Fi 6', 'WiFi 6'):
        def capture(label, builder, **unused):
            execute('q03', builder, cheapest=cheapest, spelling=spelling)
        Q03.both = capture
        Q03.task('Q03 frozen published fixture', cheapest=cheapest, global_scope=False, said=spelling)

for corpus, source in [('R12', scope['H12']), ('R13', scope['H13'])]:
    for text in source['NO_PREF']:
        def build(candidate, text=text):
            original_shopper = scope['S5'].shopper_factory('heldout_nopref')
            def shopper(message, world):
                if 'observed property color' in message.lower() or message.lower().startswith('what color'):
                    return text
                return original_shopper(message, world)
            world = Base.World(E.catalog(), E.CHEAP + E.BASE, max_steps=38, shopper=shopper)
            original_reply = scope['S5'].reply_factory('heldout_nopref')
            def reply(context):
                if context['reply'] != text: return original_reply(context)
                key = context['question']['id']
                return {'answers': [], 'changes': [], 'conditions': [], 'no_preference': True, 'conditions_accounted': True,
                        'source_clauses': [{'quote': text.rstrip('.'), 'kind': 'no_preference', 'targets': [key],
                            'owner': {'question_id': key, 'role': 'response'},
                            'speech': {'question_id': key, 'role': 'indifference', 'referent': 'asked_field', 'value': None, 'residual': []}}]}
            return world, E.compiled(E.CHEAP + E.BASE, cheapest=True, global_scope=False), {'observe_hook': E.observe, 'relation_hook': E.relation, 'reply_hook': reply}
        execute('field-bound-indifference', build, corpus=corpus, reply=text)

static = {}
for name in ('agent', 'alternate'):
    relative = 'implementations/single_precision/' + name + '.py'
    versions = {}
    for revision in ('6a2e845', 'HEAD'):
        source = subprocess.run(['git', 'show', revision + ':' + relative], check=True, capture_output=True, text=True).stdout
        sets = [node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.Set)
                and all(isinstance(v, ast.Constant) and isinstance(v.value, str) for v in node.elts)]
        node = next(node for node in sets if len(ast.literal_eval(node)) > 6 and {'preference', 'feelings', 'matter', 'indifferent', 'neutral', 'easy'} <= ast.literal_eval(node))
        versions[revision] = {'line': node.lineno, 'count': len(ast.literal_eval(node)), 'terms': sorted(ast.literal_eval(node))}
    static[name] = versions
assert static['agent']['HEAD']['terms'] == static['alternate']['HEAD']['terms']
assert static['agent']['HEAD']['terms'] == static['agent']['6a2e845']['terms']
assert static['alternate']['HEAD']['terms'] == static['alternate']['6a2e845']['terms']
records = scope['records']
summary = {'episodes': len(records), 'static_indifference_sets': static,
    'cases': [{k: r[k] for k in ('label', 'candidate', 'cheapest', 'spelling', 'corpus', 'reply', 'outcome', 'questions', 'withdrawals') if k in r} for r in records]}
assert all(r['exception'] is None for r in records)
(HERE / 'supplement.json').write_text(json.dumps({'summary': summary, 'records': records}, indent=2, default=str) + '\n')
print(json.dumps(summary, indent=2))
