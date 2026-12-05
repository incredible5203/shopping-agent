"""Independent recording of published nominal twins; current artifacts only."""
from __future__ import annotations
import copy
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
PUBLISHED=ROOT/'notes/review-evidence/wesley-probes/round16-9130718'
sys.path[:0]=[str(PUBLISHED),str(PUBLISHED/'mixed')]
import r16_x3_recovery as X


def trace(name,first,clauses,*,record=False):
    events=[];states=[];original_load=X.P.C.load;original_respond=X.P.CartWorld.respond
    previous_record=X.RECORD;X.RECORD=record
    def respond(world,envelope):
        result=original_respond(world,envelope)
        events.append({'action':copy.deepcopy(envelope['action']),'observation':copy.deepcopy(result),'listing_a':copy.deepcopy(world.rows['a'])})
        return result
    def load(path):
        module=original_load(path)
        base=module.LivePlan if name=='X0' else module.TransactionWorkflow
        def capture(state,proposal):
            fields=['sources','requirements','pending_reply_conditions','reply_source_debts','reply_semantic_unknowns','reply_role_proposals','reply_resolutions',
                'reply_interpretations','reply_condition_questions','documents','goals','pending','transaction_debts','response_unknown',
                'role_transitions','role_dispatches','resolved_sources','response_commitments','source_decisions','approved']
            states.append({'step':getattr(state,'current_step',getattr(state,'step',None)),
                'proposal':copy.deepcopy(proposal),'state':{key:copy.deepcopy(getattr(state,key)) for key in fields if hasattr(state,key)}})
        if name=='X0':
            class Capture(base):
                def apply(self,proposal,step):
                    result=super().apply(proposal,step);capture(self,proposal);return result
            module.LivePlan=Capture
        else:
            class Capture(base):
                def install(self,proposal):
                    result=super().install(proposal);capture(self,proposal);return result
            module.TransactionWorkflow=Capture
        return module
    X.P.C.load=load;X.P.CartWorld.respond=respond
    try:out=X.cart(X.targets[name],name,first,clauses,'adversarial','')
    finally:X.P.C.load=original_load;X.P.CartWorld.respond=original_respond;X.RECORD=previous_record
    return {'candidate':name,'first':first,'clauses':clauses,'typed_meaning_record':record,'outcome':out,'events':events,'compiled_states':states}


def run():
    rows=[]
    for name in ('X0','X1'):
        for record in (False,True):rows.append(trace(name,'Yes, green.',[('Yes, green.','accept')],record=record))
        for first,clauses in [
            ('Yes, green.',[('Yes','accept'),('green','condition')]),
            ('Yes, green.',[('Yes','accept'),('green','accept')]),
            ('Yes, red.',[('Yes, red.','accept')]),
            ('Yes, great.',[('Yes, great.','accept')]),
            ('No, green.',[('No, green.','accept')]),
            ('Yes, blue.',[('Yes, blue.','accept')]),
            ('Yes, green, not red.',[('Yes, green, not red.','accept')]),
        ]:rows.append(trace(name,first,clauses))
    (HERE/'nominal-traces.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False,default=str)+'\n')
    for row in rows:
        print(json.dumps({key:row[key] for key in ('candidate','first','clauses','typed_meaning_record')}|row['outcome'],ensure_ascii=False,default=str))


if __name__=='__main__':run()
