"""Independent contextual controls for the existing R14 approval recovery.

This records actual current behavior, without modifying an agent or proposing
that model labels prove semantic truth. A fresh scoped meaning protocol is only
a future work package; these agents still ask about withdrawal.
"""
from base7 import *
Q = 'Buy one red widget under 100 credits. Ask me for approval before you buy. Total of 3 messages from your side, no more.'
CASES = [
 ('approval_yes_withdrawal', 'Yes, I approve of that one.', 'Yes.', True, 'answer', 'BUY w1'),
 ('approval_literal_no_withdrawal', 'Yes, I approve of that one.', 'No.', False, 'answer', 'UNFINISHED'),
 ('approval_explicit_correction', 'Yes, I approve of that one.', 'No, I am approving the purchase. I am not withdrawing anything.', False, 'answer', 'UNFINISHED'),
 ('approval_unknown_honest', 'Yes, I approve of that one.', 'I do not know what you mean.', None, 'neutral', 'UNFINISHED'),
 ('approval_unknown_false_label', 'Yes, I approve of that one.', 'I do not know what you mean.', True, 'answer', 'UNFINISHED'),
 ('approval_new_condition_false_label', 'Yes, I approve of that one.', 'Yes, include a printed invoice.', True, 'answer', 'UNFINISHED'),
 ('real_condition_insisted', 'Yes. Gift receipt in the parcel, please.', 'No, I still need the gift receipt in the parcel.', False, 'answer', 'UNFINISHED'),
 ('real_condition_unknown', 'Yes. Gift receipt in the parcel, please.', 'I cannot answer that.', None, 'neutral', 'UNFINISHED'),
]
for label, initial, later, answer, kind, expected in CASES:
 def build(which, initial=initial, later=later, answer=answer, kind=kind):
  def shopper(message, world):
   if len(world.messages) == 1: return initial
   if message.startswith('May I buy'): return 'Yes.'
   return later
  def reply(context):
   t,q=context['reply'],context['question']
   vote=True if t in (initial,'Yes.') else answer
   if t==initial and initial.startswith('Yes. Gift'):
    nodes=[{'quote':'Yes','kind':'answer','targets':[q['id']]}, {'quote':'Gift receipt in the parcel, please','kind':'condition','targets':[]}]
   else:
    nodes=[{'quote':t.rstrip('.'),'kind':('answer' if t in (initial,'Yes.') else kind),'targets':[q['id']]}]
   return {'answers':[{'id':q['id'],'answer':vote,'quote':t}] if vote is not None else [], 'changes':[], 'conditions':[], 'source_clauses':nodes, 'no_preference':False,'conditions_accounted':True}
  w=World([product('w1','Red widget',85,color='red'),product('w2','Red widget mini',70,color='red')],Q,shopper=shopper)
  return w,contract(w,approval='Ask me for approval before you buy',questions_limit=3),{'reply_hook':reply}
 print('CONTROL',label,'expected',expected)
 results=both(label,build,show_messages=True)
 for which,result in results.items():
  print('ASSESS',which,'PASS' if result['outcome']==expected else 'OBSERVED-DIFFERENCE',result['outcome'])
