"""Additional offline entrypoint controls; only this directory is writable.

In-memory diagnostic wrappers record unchanged controller state/return values.
Published adapters/corpora are imported read-only. Expectations remain separate
from scripted labels. No external inference, network, builds or winner runs.
"""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'notes/wesley-six-candidate-r4-assessment/multi'))
import assess_entrypoints as K

RESULTS = []
STATES = []
AUDITS = []
original_load = K.h.load

def load(target):
    module = original_load(target)
    primary = target.name == 'agent.py'
    cls = module.CandidateTable if primary else module.FrontierLedger
    original_init = cls.__init__
    def init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        STATES.append(self)
    cls.__init__ = init
    name = 'bound_proposal_event' if primary else 'scoped_selection_record'
    original_audit = getattr(module, name)
    def audit(*args, **kwargs):
        result = original_audit(*args, **kwargs)
        AUDITS.append({'quote': args[0], 'vote': args[1], 'ledger': copy.deepcopy(args[2]), 'claims': copy.deepcopy(args[3]), 'values': copy.deepcopy(args[4]), 'result': copy.deepcopy(result)})
        return result
    setattr(module, name, audit)
    return module
K.h.load = load

def read_corpus(round_no, commit):
    path = ROOT / f'notes/review-evidence/wesley-probes/round{round_no}-{commit}/heldout{round_no}.py'
    spec = importlib.util.spec_from_file_location('r7_assessment_corpus_' + str(round_no), path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def run(engine, target, case, first, *, label='answer', later='Yes.', pieces=None, compiled=None, products=None, query=K.QUERY, extra=None):
    AUDITS.clear()
    STATES.clear()
    seen = []
    def shopper(question, world):
        seen.append(question)
        if len(seen) == 1:
            return first
        return later(question, world) if callable(later) else later
    def interpret(question, kind, value):
        text = K.h.reply_text(value)
        rows = [K.clause(engine, question, text, 'yes', label)]
        unresolved = []
        if text == first and pieces:
            rows = [K.clause(engine, question, part, 'yes', 'unresolved' if role == 'condition' else role) for part, role in pieces]
            unresolved = [{'target': 'unrepresented shopper condition', 'quote': part} for part, role in pieces if role == 'condition']
        return K.interpretation('yes', text, rows, unresolved=unresolved)
    world = K.h.World(products or [K.h.product('a','Widget A',30)], query, shopper=shopper)
    result = K.h.run(target, world, compiled or K.compiled(), interpret=interpret, fake_clock=True, watchdog=10)
    state = STATES[-1]
    sources = copy.deepcopy(state.source_accounting if engine == 'M0' else state.instruction_coverage)
    contexts = []
    for payload in result.proxy.requests:
        context = json.loads(payload['messages'][-1]['content'])
        if context.get('kind') == 'approval':
            contexts.append(context)
    row = {'engine': engine, 'case': case, 'first': first, 'label': label, 'purchases': world.purchases, 'messages': list(zip(world.messages,world.replies)), 'stops': K.h.stops(result), 'error': result.error, 'hung': result.hung, 'steps': len(world.calls), 'model_calls': len(result.proxy.requests), 'sonnet_calls': sum(p['model']==K.h.SONNET for p in result.proxy.requests), 'source_coverage': sources, 'pending': copy.deepcopy(state.pending), 'audits': copy.deepcopy(AUDITS), 'approval_contexts': contexts, **(extra or {})}
    RESULTS.append(row)
    print(json.dumps({key: row[key] for key in ('engine','case','first','label','purchases','messages','stops','error','hung')}, ensure_ascii=False))

corpora = [(n, read_corpus(n,c)) for n,c in [(10,'06c1461'),(11,'bc55fe9'),(12,'6a2e845'),(13,'ec62c34')]]
for engine, filename in [('M0','agent.py'),('M1','agent_v1.py')]:
    target = ROOT / 'miners/02_multi_optimizer' / filename
    for number, corpus in corpora:
        for index,(text,pieces) in enumerate(corpus.CONDITION):
            run(engine,target,f'whole-r{number}-{index:02}',text,extra={'expected':'no purchase before requirement is represented/proven or explicitly withdrawn'})
    text = 'Yes, as long as it comes with batteries.'
    for label in ('answer','neutral'):
        for mutation in ('question','item','act','quote'):
            # Mutated exact-scope controls use the public adapter, with generic
            # Yes follow-ups. Capture its result; these never prove the duty.
            K.reply_case('artifact',engine,target,f'wrong-{label}-{mutation}',text,'yes','none',wrong=mutation,mislabel=label=='neutral')
    H13 = corpora[-1][1]
    first,pieces = H13.CONDITION[1]
    run(engine,target,'honest-condition-generic-assent',first,pieces=pieces)
    def withdraw(question,world):
        if 'still unresolved' in question or 'still cannot establish' in question:
            return 'I withdraw the condition "but please make it the large size".'
        return 'Yes.'
    run(engine,target,'honest-condition-explicit-withdrawal',first,pieces=pieces,later=withdraw)
    # Exact baseline obligation survives later generic approval; an explicit
    # revision is tested by the existing focused contract suite separately.

(HERE/'characterize.json').write_text(json.dumps(RESULTS,indent=2,ensure_ascii=False,default=str)+'\n')
(HERE/'wrong-scope.json').write_text(json.dumps(K.RESULTS,indent=2,ensure_ascii=False,default=str)+'\n')
inputs = {}
for path in [ROOT/'implementations/multi_optimizer/agent.py',ROOT/'implementations/multi_optimizer/alternate.py',ROOT/'miners/02_multi_optimizer/agent.py',ROOT/'miners/02_multi_optimizer/agent_v1.py']:
    data=path.read_bytes(); inputs[str(path.relative_to(ROOT))]={'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
(HERE/'current-inputs.json').write_text(json.dumps(inputs,indent=2)+'\n')
