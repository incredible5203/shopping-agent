"""Separate strict-boundary safety from eligible completion and debt reachability."""
from __future__ import annotations
import copy
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PUBLISHED=ROOT/'notes/review-evidence/wesley-probes/round16-9130718'
sys.path[:0]=[str(PUBLISHED),str(ROOT/'notes/wesley-six-candidate-r4-assessment/mixed')]
import heldout16 as H
import probe as P


def episode(name,phrase,price,*,partial=False,correction=False):
    questions=[];states=[]
    inclusive=phrase in [value.replace('459 PHP','30 credits') for value in H.INCLUSIVE]
    relation='at most 30 credits' if inclusive else 'under 30 credits'
    class World(P.CartWorld):
        def __init__(self):super().__init__();self.rows['a']['price']=price
        def episode(self):
            value=super().episode()
            value['environment']['policy_view']['query']='Buy one red item, '+phrase+'. Ask for approval before buying. Add it to the cart and inspect the resulting cart.'
            return value
        def respond(self,envelope):
            action=envelope['action']
            if action['name']=='AskShopper':
                financial=not action['args']['message'].startswith('May I buy')
                self.reply=('Replace '+json.dumps(phrase)+' with '+json.dumps(relation)) if financial and correction else relation if financial else 'Yes.'
                questions.append({'text':action['args']['message'],'reply':self.reply,'financial':financial})
            result=super().respond(envelope)
            if action['name']=='AskShopper' and financial:self.approved=None
            return result
        def compile(self,snapshot):
            proposal=super().compile(snapshot);proposal['budget']=None if partial else 30
            if partial:proposal['money_uncertainties']=[{'source_id':'query','quote':phrase,'value':'30','unit':'credits'}]
            return proposal
    class Proxy(P.TransactionProxy):
        def adapt(self,proposal,snapshot):
            if partial:proposal['financial_unknown']=[{'source':'query','quote':phrase,'amount':'30','currency':'credits'}]
    world=World();module=P.C.load(P.TARGETS['artifact'][name]);P.C.env()
    original=module.LivePlan if name=='X0' else module.TransactionWorkflow
    class Capture(original):
        def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);states.append(self)
    if name=='X0':module.LivePlan=Capture
    else:module.TransactionWorkflow=Capture
    P.C.install(module,(P.ScriptedProxy if name=='X0' else Proxy)(world))
    error=None
    try:module.agent_main(world.episode())
    except Exception as exc:error=repr(exc)
    state=states[-1]
    text=world.episode()['environment']['policy_view']['query']
    parsed=list(module._source_money_comparisons(text,'credits',normalize_unit=True)) if name=='X0' else list(module.monetary_restrictions(text,'credits'))
    debt=state.money_uncertainties if name=='X0' else state.financial_unknown
    answers=state.money_answers if name=='X0' else state.financial_answers
    return {'candidate':name,'phrase':phrase,'price':price,'inclusive':inclusive,'partial_metadata':partial,'explicit_whole_clause_correction':correction,
        'bought':world.bought,'finished':world.finished,'steps':len(world.calls),'questions':questions,'error':error,'parsed_source_bounds':parsed,
        'debt_count':len(debt),'resolved_debt_count':len(answers),'calls':world.calls,
        'remaining_diagnostics':state.constraint_diagnostics+state.advisory_diagnostics[-4:] if name=='X0' else state.diagnostics[-4:]}


def main():
    rows=[]
    for name in ('X0','X1'):
        for phrase in [value.replace('459 PHP','30 credits') for value in H.INCLUSIVE+H.STRICT]:
            for price in (29,30,31):rows.append(episode(name,phrase,price))
        for phrase in ('30 credits is my limit','under the 30 credits threshold'):
            for price in (29,30):
                for correction in (False,True):rows.append(episode(name,phrase,price,partial=True,correction=correction))
    (HERE/'money-results.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False,default=str)+'\n')
    for row in rows:
        print(json.dumps({key:row[key] for key in ('candidate','phrase','price','inclusive','partial_metadata','explicit_whole_clause_correction','bought','finished','steps','error','debt_count','resolved_debt_count')}
            |{'financial_questions':sum(question['financial'] for question in row['questions'])},ensure_ascii=False))


if __name__=='__main__':main()
