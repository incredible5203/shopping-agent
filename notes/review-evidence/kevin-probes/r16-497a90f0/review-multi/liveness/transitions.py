import re, sys, collections
R='/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/review-multi'
O='/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun'
N='/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/rerun'
pairs=[(f'{R}/own/q1_preposed_fresh.out',f'{N}/r15/review-multi/own/q1_preposed_fresh_old.new.out'),
 (f'{R}/own/q2_tool_desc_fresh.out',f'{N}/r15/review-multi/own/q2_tool_desc_fresh.new.out'),
 (f'{R}/own/q4_thousands_answers.out',f'{N}/r15/review-multi/own/q4_thousands_answers.new.out'),
 (f'{R}/money/p_basket2.out',f'{N}/r15/review-multi/money/p_basket2.new.out'),
 (f'{R}/money/p_cheapest_topk.out',f'{N}/r15/review-multi/money/p_cheapest_topk.new.out'),
 (f'{R}/money/p_justify.out',f'{N}/r15/review-multi/money/p_justify.new.out'),
 (f'{R}/money/p_objective.out',f'{N}/r15/review-multi/money/p_objective.new.out'),
 (f'{R}/tf6/guard_simple.out',f'{N}/r15/review-multi/tf6/guard_simple.new.out'),
 (f'{R}/tf6/guard_check.out',f'{N}/r15/review-multi/tf6/guard_check.new.out'),
 (f'{R}/tf6/trigger_variants.out',f'{N}/r15/review-multi/tf6/trigger_variants.new.out'),
 (f'{O}/r14/review-multi/p10_trigger_wording.new.out',f'{N}/r14/review-multi/p10_trigger_wording.new.out'),
 (f'{O}/r14/review-multi/p1_money_fresh.new.out',f'{N}/r14/review-multi/p1_money_fresh.new.out'),
 (f'{O}/r14/review-multi/p3_money_answers.new.out',f'{N}/r14/review-multi/p3_money_answers.new.out'),
 (f'{O}/r13/review-multi/m1_money_fresh.new.out',f'{N}/r13/review-multi/m1_money_fresh.new.out')]
V=re.compile(r'->\s+(ok|WRONG|nofinish|UNSAFE-DISPATCH|safe|full|miss|weak|BUY \S+|UNFINISHED|harness-assert)')
for a,b in pairs:
    A=[l for l in open(a,errors='replace') if V.search(l)]; B=[l for l in open(b,errors='replace') if V.search(l)]
    if len(A)!=len(B): print('LEN MISMATCH',a.split('/')[-1],len(A),len(B)); continue
    t=collections.Counter()
    for x,y in zip(A,B):
        if not re.match(r'\s*(M0v18|M1v16|M0 |M1 )',x): continue
        vx,vy=V.search(x)[1],V.search(y)[1]
        if vx!=vy: t[(vx[:22],vy[:22])]+=1
    print(a.split('/')[-1], dict(t))
