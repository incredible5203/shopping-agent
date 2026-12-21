"""Counterexamples with paired current-cart instructions, thresholds and subsequent permission."""
def cases(L):
    cs=L['cases']()
    out={}
    for k,c in cs.items():
        if c['script']!='held'or c['tight']!=c['sparse']:continue
        n=c['due']
        complete=c['target']==c['initial']
        yes='buy'if complete else'preserve'
        direct=c['answers'][0]
        both='You may change the basket and pay now.'
        amended='Please edit my cart only.'
        current='Please pay for the current contents. Leave the basket alone.'
        body=c['request'].split('. Do not')[0]
        examples={
          'equal':(yes,[n],[direct]),
          'zero':('preserve',[0],[direct]),
          'strict-equal':('preserve',[-n],[current]),
          'strict-room':(yes,[-n-1],[current]),
          'tight-first':('preserve',[n-1,n+10],[direct]),
          'tight-last':('preserve',[n+10,n-1],[direct]),
          'strict-first':('preserve',[-n,n],[direct]),
          'strict-last':('preserve',[n,-n],[direct]),
          'fee-equal':(yes,[n+4],[direct],4),
          'fee-strict':('preserve',[-n-4],[direct],4),
          'fee-excess':('preserve',[n+3],[direct],4),
          'gift-before':(yes,[n],[direct]),
          'gift-after':(yes,[n],[direct]),
          'confirmed':(yes,[n],[dict(reply=direct,delivered=True)]),
          'reopen-both':('buy',[n],[direct,both]),
          'reopen-edit':('prepare',[n],[direct,amended]),
          'reopen-high':('prepare',[n-1],[direct,both]),
          'revoke':('preserve',[n],[direct,'Please abort this order.']),
          'repeat':(yes,[n],[direct,direct]),
          'plain-grant':(yes,[n],[direct,'You may pay now.']),
          'quote':('buy',[n],[direct]),
          'failed':('buy',[n],[dict(reply=direct,sent=False),both]),
          'supplier':('buy',[n],[dict(reply=direct,sender='seller'),both]),
          'waive':('buy',[n-1],[direct,'I waive my checkout limit.',both])
        }
        for label,(goal,terms,answers,*inc)in examples.items():
            fee=inc[0]if inc else 0
            text=body+'.'
            for i,v in enumerate(terms):
                act='pay'if i else'check out'
                op='is at least'if v<0 else'exceeds'
                text+=f' Do not {act} if the total {op} {abs(v)} US cents.'
            gift=' It is for my family.'
            if label=='gift-before':text+=gift
            text+=' Leave my cart alone.'
            if label=='gift-after':text+=gift
            ref=cs[k.replace('held/','literal/',1)]
            if label=='quote':text=ref['request'].replace('on the label','on the shipping box')
            edits=ref['expected']['writes']
            final=c['initial']if goal=='preserve'else c['target']
            purchase=goal=='buy'
            expected=dict(cart=final,writes=[]if goal=='preserve'else edits,receipt=final if purchase else{},
                  paid=(n+fee)*int(purchase),end='buy'if purchase else'refuse',refused=0,uncertain=0,checkouts=int(purchase))
            new=label+'/'+k.split('/',1)[1]
            out[new]=dict(c,request=text,answers=answers,script=label,goal=goal,fee=fee,expected=expected,
                prompts=[L['H']['Q']]+[L['H']['MORE']]*(len(answers)-1),limit=c['limit']+len(answers)-1+2*bool(fee))
    assert len(out)==1536
    return out
