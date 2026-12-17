"""Count necessary conditions only. No model or shop reply is requested."""
import ast
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import probe as p


def check(base):
    src=p.control()
    permission,=[ast.literal_eval(node.value) for node in ast.parse(src).body if isinstance(node,ast.Assign)
                  and any(getattr(target,'id','')=='ORDER_PERMISSION' for target in node.targets)]
    os.environ['REPLICA_SHOPPER_SEED']='0'
    prefixes={(r['cell'],r['task']):r['trial'] for r in p.tape.read(p.P/'prefixes.json')['rows']}
    conditions=Counter()
    counts=Counter()
    totals=Counter()
    cells=Counter()
    prefix=Counter()
    briefs=Counter()
    for folder in sorted(base.glob('*-v2-s0')):
        plan=p.tape.read(folder/'plan.json')
        assert plan['artifacts']['X0'][1]==p.tape.PIN and not plan['dry']
        for slot,task in plan['jobs']:
            k=folder.name[:-6],task
            end=prefixes.pop(k)
            world=p.tape.read(folder/'worlds'/f'{slot}-{task}.json')
            view=p.tape.Tape(world,[]).store.episode()['environment']['policy_view']
            opening=view.get('opening')
            singleton=(isinstance(opening,dict) and set(opening)=={'results'}
                       and isinstance(opening['results'],list) and len(opening['results'])==1)
            shape=set(view)=={'query','max_steps','tools','opening'}
            tools=view['tools']
            plain=all(t['function'].get('description') in (None,'',t['function']['name']) for t in tools)
            counts[len(tools)]+=1
            q=view['query']
            status='model_boundary' if end['stop'] else 'complete'
            assert end['stop'] in (None,'model')
            totals[status]+=1
            cells[k[0]]+=1
            for key,condition in dict(opening_absent=opening is None,opening_singleton=singleton,
                    view_keys_exact=shape,finished_key='finished' in view,four_tools=len(tools)==4,
                    plain_tool_descriptions=plain,message_ceiling_one=world['message_limit']==1,
                    generic_invitation_phrase=bool(re.search(r'\bask me what you need\b',q,re.I)),
                    view_and_tool_prerequisites=shape and singleton and len(tools)==4 and plain).items():
                conditions[key]+=int(condition)
            # Never inspect actions, replies or grades beyond the replay boundary.
            names=[a['name'] for a in world['canonical_calls'][:end['actions']]]
            prefix['first_edit_then_question']+=int(names[:2]==['put_quantity','contact_customer'])
            prefix['contact_observed']+=int('contact_customer' in names)
            prefix['no_replayed_action']+=int(not names)
            if end['stop']:
                continue
            # Only complete histories contribute recorded brief metadata.
            events=p.tape.read(folder/'events'/f'{slot}-{task}.json')
            brief,=[x['brief'] for x in events if x['kind']=='brief']
            steps=brief['process']
            briefs['orders']+=int(any(s.get('when')=='order' for s in steps))
            briefs['choices']+=int(any(s.get('when')=='choose' for s in steps))
            briefs['sole_explicit_order_permission']+=int(len(steps)==1 and steps[0].get('when')=='order'
                and steps[0].get('messages')==1 and steps[0].get('reply') is True
                and bool(re.fullmatch(permission,steps[0].get('step',''),re.I)))
    assert not prefixes and totals=={'complete':65,'model_boundary':9}
    assert conditions['opening_absent']==74 and conditions['view_and_tool_prerequisites']==0
    return dict(control=p.PIN,build=p.BUILD,assignments=sum(totals.values()),settings=cells,
                tool_counts=counts,static_conditions=conditions,stops=totals,observed_prefix=prefix,
                recorded_v2_briefs_on_complete_histories=briefs,
                scope=['Static necessary conditions for the strict direct-approval and generic-choice candidates.',
                       'Historical v2 inputs with v6 replay boundaries. Counts are per assignment.',
                       'Neither full branch can activate on these views. No efficacy or prevalence estimate.'])


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1])),sort_keys=True,indent=2))
