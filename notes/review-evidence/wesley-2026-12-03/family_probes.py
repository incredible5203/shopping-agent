"""Offline Wesley audit observations; current behavior is not a regression specification."""
import ast, copy, hashlib, json, re, sys
from pathlib import Path
ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'mining_runtime.py').is_file())
sys.path[:0] = [str(ROOT / 'tests'), str(ROOT)]
from test_mining_runtime import TOOLS, QUERY, tool, plan, record, observe, runtime
from profile_support import ToolCatalog
from strategy_engine import StrategyEngine, CartLine
from clarification import ClarificationLedger
families = tuple(runtime.FAMILY_SETTINGS)
report = {'W12': [], 'W13': [], 'family_policy': [], 'shared_review_sections': {}}
for description in ['Returns the final checkout total including shipping.', 'Returns the final total including shipping.', 'Checkout the current basket and end the episode.', 'View the current cart.']:
    quote = tool('GetQuote', description, {'id': {'type': 'string'}}, ['id'])
    tools = copy.deepcopy(TOOLS) + [quote]
    for family in families:
        state = runtime.LivePlan(QUERY, tools, family)
        state.apply(plan(roles=plan()['roles'] + [{'tool': 'GetQuote', 'role': 'offer'}]), 0)
        report['W12'].append({'description': description, 'family': family, 'catalog': state.catalog.roles['GetQuote'], 'guard': state.guard('GetQuote', {'id': 'a'}, steps_left=12)})
for family in families:
    for fields in [['@title'], ['@description'], ['color']]:
        state = runtime.LivePlan(QUERY, copy.deepcopy(TOOLS), family)
        state.apply(plan(), 0)
        observe(state, record(title='Observed family widget', description='A widget used for ordinary household tasks.'))
        state.apply({'labels': [{'id': 'a', 'label': 'observed widget class', 'evidence_fields': fields}]}, 1)
        installed = state.profile.products['a'].profile_label
        direct = state.profile.set_label('a', 'observed widget class', fields)
        report['W13'].append({'family': family, 'fields': fields, 'via_apply': installed, 'direct': direct, 'direct_evidence': state.profile.products['a'].profile_evidence})
    tasks = [{'kind': kind} for kind in ['retrieve', 'question', 'compare', 'refresh', 'verify']]
    order = [w['kind'] for w in StrategyEngine(family).prioritize_work(tasks)]
    aged = [w['kind'] for w in StrategyEngine(family).prioritize_work([{**w, **({'age': 3} if w['kind'] == 'question' else {})} for w in tasks])]
    ledger = ClarificationLedger(family)
    ledger.register('popular', '1', 'A', [{'A': 'x'}, {'A': 'y'}])
    ledger.register('objective', '1', 'B', [{'B': 'x'}], comparison_related=True)
    report['family_policy'].append({'family': family, 'settings': runtime.FAMILY_SETTINGS[family], 'order': order, 'aged': aged, 'question_first': ledger.ranked()[0].identifier})
# Compare every shared W section across all three independent review files.
reviews = sorted((ROOT / 'miners').glob('*/REVIEW_Wesley.md'))
for i in range(1,17):
    bodies=[]
    for path in reviews:
        content=path.read_text()
        match=re.search(r'^### W' + str(i) + r'\..*?(?=^### W|^## 4\.)', content, re.M | re.S)
        bodies.append(match.group(0).strip() if match else '')
    report['shared_review_sections'][f'W{i}'] = {'identical': len(set(bodies)) == 1, 'present': all(bodies)}
# The immutable archive is not read/imported/executed; only current submissions parsed.
normalized=[]
for path in sorted((ROOT/'miners').glob('*/agent.py')):
    tree=ast.parse(path.read_text())
    assignments=[]
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t,ast.Name) and t.id=='BUILD_FAMILY' for t in node.targets):
            assignments.append((node.lineno,ast.literal_eval(node.value)))
            node.value=ast.Constant('normalized')
    normalized.append(ast.dump(tree, include_attributes=False))
    report.setdefault('bundles',[]).append({'family_dir':path.parent.name, 'bytes':path.stat().st_size, 'sha256':hashlib.sha256(path.read_bytes()).hexdigest(), 'build_assignments':assignments})
report['bundles_ast_equal_except_BUILD_FAMILY'] = len(set(normalized)) == 1
print(json.dumps(report,indent=2))
