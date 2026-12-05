from pathlib import Path
for name in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(name+'.py');s=p.read_text()
 primary=name=='agent'
 s=s.replace('constraint_table.v15','constraint_table.v16').replace('basket_frontier.v13','basket_frontier.v14')
 if primary:
  s=s.replace("fence=re.fullmatch", "if not isinstance(content,str):return body\n    fence=re.fullmatch",1)
  s=s.replace("    decoded=json.loads(fence[1])\n    if not isinstance(decoded,dict):return body\n",'')
  s=s.replace("closed=any(role and re.search(r'\\b'+purchase+r'\\b',raw,re.I) for (_,raw),role in zip(cells,roles))","closed=any(role is not None for role in roles)")
  s=s.replace("principal=re.split", "description=re.sub(r'^\\s*(?:(?:use|uses) this tool to |(?:this tool )?(?:lets|allows|enables) you to? ?)', '', description, flags=re.I)\n        principal=re.split",1)
  s=s.replace("(?:send|ask|tell|contact|reply|message|chat|talk)\\b", "(?:sends?|asks?|tells?|contacts?|repl(?:y|ies)|messages?|chats?|talks?|posts?)\\b",1)
  s=s.replace("if self.model.pin or getattr(self,'terminal_cause',None)","if getattr(self,'terminal_cause',None)",1)
  s=s.replace('reserve,_=self.reserve(optional_change=True)','reserve,messages=self.reserve(optional_change=True)')
  s=s.replace('if self.maximum-self.step<=reserve+1:return False\n        action=self.table.action',"if self.maximum-self.step<=reserve+1 or self.table.question_limit and self.table.questions>=self.table.question_limit['value']-messages:return False\n        action=self.table.action",1)
  start=s.index("        prompt='Do you withdraw only these unresolved additional selection arguments '")
  end=s.index('\n        concrete=',start)
  s=s[:start]+'''        prompt='Do you withdraw only these unresolved additional selection arguments '+canonical([r['quote'] for r in arguments])+' from your reply '+canonical(original)+'? Other requirements stay. If required, state its property and value. This is a withdrawal question, not a meaning question or purchase permission.' '''.rstrip()+s[end:]
 else:
  s=s.replace("if not match or not isinstance(json.loads(match[1]),dict):return envelope","if not match:return envelope")
  s=s.replace("anchored=any(frame and re.search(r'\\b'+verbs+r'\\b',m[0],re.I) for m,frame in zip(cells,frames))","anchored=any(frame is not None for frame in frames)")
  s=s.replace("(?:message|send|ask|talk|chat|contact)\\b", "(?:messages?|sends?|asks?|talks?|chats?|contacts?|posts?)\\b",1).replace("(?:shopper|customer|buyer)\\b',desc,re.I):return 'message'","(?:shopper|customer|buyer|user)\\b',desc,re.I):return 'message'",1)
  s=s.replace("if self.policy.pin or getattr(self,'route_stop',None)","if getattr(self,'route_stop',None)",1)
  start=s.index("        question='Do you withdraw these exact unresolved selection cells '");end=s.index('\n        action=',start)
  s=s[:start]+'''        question='Do you withdraw these exact unresolved selection cells '+stable([c['quote'] for c in cells])+' from '+stable(source)+'? Earlier requirements stay. If required, state its property and value. This explicitly asks for withdrawal, not the meaning of your approval. It is not consent to order.' '''.rstrip()+s[end:]
 p.write_text(s)
