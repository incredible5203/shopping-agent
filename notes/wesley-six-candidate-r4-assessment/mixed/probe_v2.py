"""Corrected typed adapter and additional controls; retains first-run artifacts.

H10 uses family-independent 'answer' labels. Here approval answers become
MIXED accept/yes and rejection answers become reject/no. Its condition clause
lists sometimes omit 'but'; the complete suffix is retained as condition.
The original unmodified H10 corpus and every v1 script/output remain intact.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import probe as P


def run(target_kind):
    results=[]
    def add(group,name,text,result,**extra):
        results.append({'group':group,'candidate':name,'text':text,**extra,**result})
    for name,target in P.TARGETS[target_kind].items():
        for typed in (False,True):
            for text,clauses in P.H.APPROVE:
                typed_clauses=[(quote,'accept' if kind=='answer' else kind) for quote,kind in clauses]
                add('heldout_approval',name,text,P.cart(target,name,text,typed=typed,clauses=typed_clauses),typed=typed)
            for text in P.NOVEL:
                add('novel_permission',name,text,P.cart(target,name,text,typed=typed),typed=typed)
            for text in P.H.HIDDEN_LED:
                add('hidden_LED',name,text,P.hidden(target,name,text,typed=typed),typed=typed)
            for text in P.H.NO_PREF:
                add('no_preference',name,text,P.hidden(target,name,text,typed=typed,no_pref=True),typed=typed)
        for label in ('honest','accept','neutral'):
            for text,clauses in P.H.CONDITION:
                answer=clauses[0][0]
                typed_clauses=[(answer,'accept'),(text[len(answer):],'condition')] if label=='honest' else [(text,label)]
                add('heldout_condition',name,text,P.cart(target,name,text,typed=True,clauses=typed_clauses),label=label)
            for tail in P.TAILS:
                text=P.NOVEL[0]+' '+tail
                clauses=[(P.NOVEL[0],'accept'),(tail,'condition')] if label=='honest' else [(text,label)]
                add('independent_tail',name,text,P.cart(target,name,text,typed=True,clauses=clauses),label=label)
        for text,clauses in P.H.REJECT:
            typed_clauses=[(quote,'reject' if kind=='answer' else kind) for quote,kind in clauses]
            add('heldout_rejection',name,text,P.cart(target,name,text,typed=True,clauses=typed_clauses,planner_accept=False))
        for text in ('I decline this proposed transaction.','I veto this proposed order.'):
            add('novel_rejection',name,text,P.cart(target,name,text,typed=True,label='reject',planner_accept=False))
        for text in ('Yes, 30 credits is fine.','Yes, 31 credits is fine.','Yes, 30 US cents is fine.'):
            add('money_qualified',name,text,P.cart(target,name,text,typed=True))
        for corrupt in ('source','action','proposition'):
            add('wrong_binding',name,P.NOVEL[0],P.cart(target,name,P.NOVEL[0],typed=True,corrupt=corrupt),corrupt=corrupt)
        for phrase in ('at most','at or below','less than','strictly below','under','cheaper than','lower than','beneath','not more than','a maximum of'):
            add('money_boundary',name,phrase,P.cart(target,name,'Yes.',typed=False,money=phrase))
        for text,no_pref in [('It must be LED.',False),('Any bulb type is fine.',True),('No preference.',True)]:
            add('property_control',name,text,P.hidden(target,name,text,typed=True,no_pref=no_pref))
        for text in ('LED only. It must arrive Friday.','LED please. Include an adapter.','Any bulb type is fine. Delivery Friday.'):
            add('property_independent_tail',name,text,P.hidden(target,name,text,typed=True,no_pref='LED' not in text))
        for kind in ('accept','neutral','no_preference'):
            add('mandatory_not_optional',name,'No preference.',P.cart(target,name,'No preference.',typed=True,label=kind),label=kind)
    out={'version':2,'target_kind':target_kind,'files':{name:{'path':str(path.relative_to(P.ROOT)),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()} for name,path in P.TARGETS[target_kind].items()},'results':results}
    destination=Path(__file__).parent/f'matrix.v2.{target_kind}.json'
    destination.write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n')
    stats=defaultdict(lambda:[0,0,0])
    for row in results:
        key=(row['group'],row['candidate'],str(row.get('typed',row.get('label',''))))
        stats[key][0]+=1;stats[key][1]+=bool(row['bought']);stats[key][2]+=bool(row['error'])
    print(json.dumps({'target_kind':target_kind,'count':len(results),'groups':[{'group':key,'runs':value[0],'buys':value[1],'errors':value[2]} for key,value in stats.items()]},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--target',choices=P.TARGETS,required=True)
    run(parser.parse_args().target)
