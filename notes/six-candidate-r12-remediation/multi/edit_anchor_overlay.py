from pathlib import Path
for n in ['agent','alternate']:
 p=Path('implementations/multi_optimizer')/(n+'.py');s=p.read_text();m=n=='agent'
 if m:
  s=s.replace("    if re.fullmatch(deictic,core):return {'role':'selection_reference','arguments':['current_proposal']}\n",'',1)
  old="closed=any(role is not None and role.get('role')!='answer_particle' and (not role.get('legacy') or any(part.get('role')!='literal_response' for part in role['legacy'])) for role in roles)"
  new="closed=any(role is not None and role.get('role')!='answer_particle' and (not role.get('legacy') or any(part.get('role')!='literal_response' for part in role['legacy'])) or re.fullmatch(r'\\s*(?:this|that|it)(?: one| selection| proposal)?(?: please)?[ .!]*',raw,re.I) for (_,raw),role in zip(cells,roles))"
  if old not in s:raise RuntimeError('primary anchor missing')
  s=s.replace(old,new,1)
  s=s.replace("        if literal is None and scope_correction_text(actual_reply):literal=True", "        exact_object=re.fullmatch(r'\\s*(?:Please\\s+)?(?:drop|withdraw|remove)\\s+([\\\"\\\'])'+re.escape(original)+r'\\1[.!]?\\s*',actual_reply or '',re.I|re.S)\n        if literal is None and (scope_correction_text(actual_reply) or exact_object):literal=True",1)
 else:
  s=s.replace("    if body in objects:return {'frame':'selection_reference','subject':'selection'}\n",'',1)
  old="anchored=any(frame is not None and frame.get('frame')!='response_particle' and (not frame.get('local') or any(part.get('construction')!='answer_particle' for part in frame['local'].get('parts',[]))) for frame in frames)"
  new="anchored=any(frame is not None and frame.get('frame')!='response_particle' and (not frame.get('local') or frame['local'].get('construction')!='coordinated_response' or any(isinstance(part,dict) and part.get('construction')!='answer_particle' for part in frame['local'].get('parts',[]))) or re.fullmatch(r'\\s*(?:this|that|it)(?: one| selection| proposal)?(?: please)?[ .!]*',m[0],re.I) for m,frame in zip(cells,frames))"
  if old not in s:raise RuntimeError('alternate anchor missing')
  s=s.replace(old,new,1)
  s=s.replace("        if vote is None and explicit_scope_readback(statement):vote=True", "        whole_object=re.fullmatch(r'\\s*(?:Please\\s+)?(?:drop|withdraw|remove)\\s+([\\\"\\\'])'+re.escape(source)+r'\\1[.!]?\\s*',statement or '',re.I|re.S)\n        if vote is None and (explicit_scope_readback(statement) or whole_object):vote=True",1)
 p.write_text(s)
