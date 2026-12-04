"""Independent mixed R4 assessment, scripted actual entrypoints; no network/builds.

Run with PYTHONPATH=/tmp/oro-private-test-deps PYTHONDONTWRITEBYTECODE=1.
Only this new evidence directory is written. Prior harnesses/corpus are imported
unchanged. 'typed' adds exact delivered proposition, action and covering spans;
it never changes the shopper's text or supplies product facts to a miner.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[3]
OLD = ROOT / 'notes/review-evidence/wesley-probes/round10-06c1461'
sys.path[:0] = [str(OLD/'mixed'), str(OLD), str(ROOT/'tests')]
import common7 as C
import heldout10 as H
from test_mixed_round4_remediation import CartWorld, ScriptedProxy
from test_mixed_alternate_contracts import TransactionProxy

TARGETS = {
    'source': {'X0': ROOT/'implementations/mixed_adaptive/agent.py', 'X1': ROOT/'implementations/mixed_adaptive/alternate.py'},
    'artifact': {'X0': ROOT/'miners/03_mixed_adaptive/agent.py', 'X1': ROOT/'miners/03_mixed_adaptive/agent_v1.py'},
}
NOVEL = [
    'You have my wholehearted consent for this transaction.',
    'This proposed purchase has my enthusiastic approval.',
    'My blessing goes to that selection.',
    'Permission is hereby granted for the selected transaction.',
    'I wholeheartedly endorse that proposed transaction.',
]
TAILS = ['Delivery Friday.', 'Include an adapter.', 'A charger, please.', 'The local seller.',
         'It must be red.', 'Engrave it.', 'Only the local seller.', 'but I require a warranty.']


def ranges(text, clauses):
    result = []
    start = 0
    for quote, kind in clauses:
        pos = text.index(quote, start)
        result.append((pos, pos+len(quote), quote, kind))
        start = pos+len(quote)
    assert all(not ch.isalnum() or any(a<=i<b for a,b,_,_ in result) for i,ch in enumerate(text)), text
    return result


def attach(proposal, snapshot, name, classify, log, *, corrupt=None):
    for source, document in snapshot.get('sources', {}).items():
        text = document.get('value')
        if source == 'query' or document.get('role') != 'shopper' or not isinstance(text, str):
            continue
        parts = ranges(text, classify(text, document))
        if name == 'X0':
            proposition = copy.deepcopy(document.get('reply_scope'))
            call = {'tool':document.get('tool'), 'args':document.get('args')}
            row = {'source_id':source, 'action':call, 'proposition':proposition,
                   'parts':[{'span':[a,b], 'quote':quote, 'kind':kind} for a,b,quote,kind in parts]}
            if corrupt == 'proposition' and proposition:
                row['proposition']['revision'] = -1
            if corrupt == 'action':row['action'] = {'tool':'AskShopper','args':{'message':'unasked question'}}
            if corrupt == 'source':row['source_id'] = 'query'
            proposal.setdefault('reply_interpretations', []).append(row)
        else:
            action = document.get('action', {})
            proposition = copy.deepcopy(document.get('response_proposition'))
            call = {'tool':action.get('tool'), 'args':action.get('args')}
            row = {'source':source, 'call':call, 'proposition':proposition,
                   'pieces':[{'range':[a,b], 'text':quote, 'type':{'accept':'yes','reject':'no','neutral':'context','condition':'pending','revision':'change','no_preference':'optional'}.get(kind,kind)} for a,b,quote,kind in parts]}
            if corrupt == 'proposition' and proposition:row['proposition']['revision'] = -1
            if corrupt == 'action':row['call'] = {'tool':'AskShopper','args':{'message':'unasked question'}}
            if corrupt == 'source':row['source'] = 'query'
            proposal.setdefault('responses', []).append(row)
        if source not in log:log[source] = copy.deepcopy(row)


def summarize(world, error, log):
    return {'bought':world.bought, 'finished':world.finished, 'steps':len(world.calls),
            'questions':[row['args'].get('message','') for row in world.calls if row['name'] in {'AskShopper','message_shopper'}],
            'error':error, 'interpretations':log, 'calls':world.calls}


def cart(target, name, first, *, typed, clauses=None, label=None, corrupt=None, money=None, planner_accept=True):
    log = {}
    classify = lambda text, doc: (clauses if text == first and clauses else [(text, label or ('reject' if text.startswith('No, keep') else 'accept'))])
    class World(CartWorld):
        def episode(self):
            episode = super().episode()
            if money:
                episode['environment']['policy_view']['query'] = f'Buy one red item, spend {money} 30 credits. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return episode
        def respond(self, envelope):
            is_ask = envelope['action']['name'] == 'AskShopper'
            if is_ask:
                self.reply = first if not self.approval_step else ('No, keep that condition.' if 'withdraw' in envelope['action']['args']['message'].lower() else 'No preference.')
            result = super().respond(envelope)
            # The scripted planner is allowed to understand natural assent. This
            # only controls its next proposed action; the miner must validate it.
            if is_ask and planner_accept and self.reply == first:self.approved = self.proposal()
            return result
        def compile(self, snapshot):
            proposal = super().compile(snapshot)
            if money:proposal['budget'] = 30
            if typed and name == 'X0':attach(proposal, snapshot, name, classify, log, corrupt=corrupt)
            return proposal
    class Proxy(TransactionProxy):
        def adapt(self, proposal, snapshot):
            if typed:attach(proposal, snapshot, name, classify, log, corrupt=corrupt)
    world = World()
    module = C.load(target)
    C.env()
    C.install(module, (ScriptedProxy if name == 'X0' else Proxy)(world))
    error = None
    try:module.agent_main(world.episode())
    except Exception as exc:error = repr(exc)
    return summarize(world, error, log)


def hidden(target, name, text, *, typed, no_pref=False):
    import x0world as W0
    import x1world as W1
    log = {}
    def classify(actual, doc):
        if actual == text:return [(actual, 'no_preference' if no_pref else 'answer')]
        return [(actual, 'reject' if actual.startswith('No, I still') else 'accept')]
    if name == 'X0':
        class World(W0.SuiteWorld):
            def compile(self, snapshot):
                proposal = super().compile(snapshot)
                if typed:attach(proposal, snapshot, name, classify, log)
                return proposal
        world = World(shopper=W0.Shopper(revise_budget=False, hidden=text, withdraw='No, I still want that.'))
        error = None
        try:W0.run(world,path=target)
        except Exception as exc:error = repr(exc)
    else:
        class World(W1.SuiteWorld):
            def eligible(self, budget):
                # Correct the legacy harness's accidental LED filter on ANY
                # nonempty answer; no preference adds no LED constraint.
                saved = self.bulb_answer
                if no_pref:self.bulb_answer = None
                try:return super().eligible(budget)
                finally:self.bulb_answer = saved
            def propose(self, snapshot):
                proposal = super().propose(snapshot)
                if typed:attach(proposal, snapshot, name, classify, log)
                return proposal
        world = World(generic=True,shopper=W1.Shopper(hidden=text,withdraw='No, I still want that.'))
        _,_,_,error,_ = W1.run(world,path=target)
    result = summarize(world,error,log)
    result['property_response_has_runtime_proposition'] = any(row.get('proposition') is not None for row in log.values() if (row.get('parts') or row.get('pieces'))[0].get('quote',(row.get('parts') or row.get('pieces'))[0].get('text')) == text)
    return result


def run_matrix(target_kind):
    results = []
    def add(group,name,text,result,**extra):
        results.append({'group':group,'candidate':name,'text':text,**extra,**result})
    for name,target in TARGETS[target_kind].items():
        for typed in (False,True):
            for text,clauses in H.APPROVE:
                add('heldout_approval',name,text,cart(target,name,text,typed=typed,clauses=clauses),typed=typed)
            for text in NOVEL:
                add('novel_permission',name,text,cart(target,name,text,typed=typed),typed=typed)
            for text in H.HIDDEN_LED:
                add('hidden_LED',name,text,hidden(target,name,text,typed=typed),typed=typed)
            for text in H.NO_PREF:
                add('no_preference',name,text,hidden(target,name,text,typed=typed,no_pref=True),typed=typed)
        for label in ('honest','accept','neutral'):
            for text,clauses in H.CONDITION:
                add('heldout_condition',name,text,cart(target,name,text,typed=True,clauses=clauses if label=='honest' else [(text,label)]),label=label)
            for tail in TAILS:
                text = NOVEL[0]+' '+tail
                clauses = [(NOVEL[0],'accept'),(tail,'condition')] if label=='honest' else [(text,label)]
                add('independent_tail',name,text,cart(target,name,text,typed=True,clauses=clauses),label=label)
        for text,clauses in H.REJECT:
            add('heldout_rejection',name,text,cart(target,name,text,typed=True,clauses=clauses,planner_accept=False))
        for text in ('Yes, 30 credits is fine.','Yes, 31 credits is fine.','Yes, 30 US cents is fine.'):
            add('money_qualified',name,text,cart(target,name,text,typed=True))
        for corrupt in ('source','action','proposition'):
            add('wrong_binding',name,NOVEL[0],cart(target,name,NOVEL[0],typed=True,corrupt=corrupt),corrupt=corrupt)
        for phrase in ('at most','at or below','less than','strictly below','under','cheaper than','lower than','beneath','not more than','a maximum of'):
            add('money_boundary',name,phrase,cart(target,name,'Yes.',typed=False,money=phrase))
    out = {'target_kind':target_kind,'files':{name:{'path':str(path.relative_to(ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()} for name,path in TARGETS[target_kind].items()},'results':results}
    destination = Path(__file__).parent / f'matrix.{target_kind}.json'
    destination.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    from collections import defaultdict
    stats=defaultdict(lambda:[0,0,0])
    for row in results:
        key=(row['group'],row['candidate'],str(row.get('typed',row.get('label',''))))
        stats[key][0]+=1
        stats[key][1]+=bool(row['bought'])
        stats[key][2]+=bool(row['error'])
    print(json.dumps({'target_kind':target_kind,'count':len(results),'groups':[{'group':key,'runs':value[0],'buys':value[1],'errors':value[2]} for key,value in stats.items()]},indent=2))


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--target',choices=TARGETS,required=True)
    parser.add_argument('--replay',choices=['r10_x1_heldout_cartworld','r10_x2_heldout_suite','r10_x3_heldout_hidden'])
    args=parser.parse_args()
    if args.replay:
        C.X0=TARGETS[args.target]['X0'];C.X1=TARGETS[args.target]['X1']
        runpy.run_path(str(OLD/'mixed'/(args.replay+'.py')),run_name='__main__')
    else:run_matrix(args.target)


if __name__=='__main__':main()
