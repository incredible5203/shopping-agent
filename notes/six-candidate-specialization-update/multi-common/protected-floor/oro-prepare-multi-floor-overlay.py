from pathlib import Path
import difflib
root=Path('/work/_tensor/oro/private/oro');dest=Path('/tmp/oro-common-floor-overlay/implementations/multi_optimizer');dest.mkdir(parents=True,exist_ok=True)
for name in ['agent.py','alternate.py']:
 p=root/'implementations/multi_optimizer'/name;old=p.read_text();new=old
 if name=='agent.py':
  needle="    prep_scope=re.sub(r'\\bto (?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select) (?:this|that|it)(?: one| selection| order| proposal)?\\b','',text)"
  insertion='''    # Inspect every source unit before a final purchase command can obscure
    # an independent predicate, manner adjunct or dependent complement.
    units=[raw for _,raw in proposal_source_units(clause)]
    roles=[proposal_unit_role(raw,ledger.get('answer')) for raw in units]
    command_present=any(role and re.fullmatch(r'(?:please )?(?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select) (?:it|this|that)(?: one| selection| order| proposal)?',normalized(raw).strip(' .!')) for raw,role in zip(units,roles))
    for raw,role in zip(units,roles):
        if role is not None:continue
        surface=normalized(raw.replace('’',"'"))
        surface=re.sub(r"\\b(that|this|it)'s\\b",r'\\1 is',surface)
        if command_present and re.match(r'^(?:this|that|it)(?: one)? is [a-z]',surface):return True
        if re.search(r'\\b[a-z]+ly\\b',surface):return True
        if re.search(r'\\b[a-z]+ing\\s+(?:this|that|it)(?:\\s+(?:one|selection|order|proposal))?\\b',surface):return True
'''
  if needle not in new:raise RuntimeError('primary floor anchor missing')
  new=new.replace(needle,insertion+needle,1)
  needle="if revision.get('reply_scope'):"
  new=new.replace(needle,"if revision.get('reply_scope') and not revision.get('material_dependency') and not revision.get('task_pace'):",1)
 else:
  needle="    argument_frame=re.sub(r'\\bto (?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select) (?:this|that|it)(?: one| selection| order| proposal)?\\b','',form)"
  insertion='''    # Separate local cells before an enclosing vote or final command can
    # consume a property assertion, open manner or dependent complement.
    cells=[match[0].strip() for match in re.finditer(r'[^.!?;\\n,—–]+(?:[!?])?',part) if match[0].strip()]
    frames=[selection_cell(cell,event.get('vote')) for cell in cells]
    command_present=any(frame and re.fullmatch(r'(?:please )?(?:buy|order|purchase|acquire|obtain|get|take|pick|choose|select) (?:it|this|that)(?: one| selection| order| proposal)?',words(cell).strip(' .!')) for cell,frame in zip(cells,frames))
    for cell,frame in zip(cells,frames):
        if frame is not None:continue
        surface=words(cell.replace('’',"'"))
        surface=re.sub(r"\\b(that|this|it)'s\\b",r'\\1 is',surface)
        if command_present and re.match(r'^(?:this|that|it)(?: one)? is [a-z]',surface):return True
        if re.search(r'\\b[a-z]+ly\\b',surface):return True
        if re.search(r'\\b[a-z]+ing (?:this|that|it)(?: (?:one|selection|order|proposal))?\\b',surface):return True
'''
  if needle not in new:raise RuntimeError('alternate floor anchor missing')
  new=new.replace(needle,insertion+needle,1)
  needle="if proposal.get('response_scope'):"
  if needle not in new:raise RuntimeError('alternate dispatch anchor missing')
  new=new.replace(needle,"if proposal.get('response_scope') and not proposal.get('material_cell') and not proposal.get('task_pace'):",1)
 if name=='agent.py':
  needle="                prior.setdefault('withdrawn_clauses',[]).extend("
  guard="""                selected_clause=revision.get('clause',revision.get('detail'))
                cue=re.search(r'\\b(?:only if|if|unless|as long as|so long as|on condition(?: that)?|only when|provided(?: that)?)\\b',selected_clause,re.I)
                prefix=selected_clause[:cue.start()] if cue else ''
                owned_prefix=cue and conditional_tail(selected_clause)==revision.get('detail') and all(proposal_unit_role(raw,self.table.source_accounting.get(revision['source'],{}).get('answer')) is not None for _,raw in proposal_source_units(prefix))
                if selected_clause==revision.get('detail') or owned_prefix:prior.setdefault('withdrawn_clauses',[]).append(selected_clause)
"""
  new=new.replace(needle,guard+needle,1)
 else:
  needle="                self.state.instruction_coverage.setdefault(revision['source'],{'witnesses':[]}).setdefault('withdrawn_clauses',[]).extend("
  guard="""                selected_clause=revision.get('clause',revision.get('detail'))
                cue=re.search(r'\\b(?:as long as|provided(?: that)?|only if|if|on condition that|only when)\\s+(.+)',selected_clause,re.I)
                prefix=selected_clause[:cue.start()] if cue else ''
                owned_prefix=cue and cue[1].strip(' .!;,')==revision.get('detail') and all(selection_cell(match[0].strip(),self.state.journal.get(revision['source'],{}).get('vote')) is not None for match in re.finditer(r'[^.!?;\\n,—–]+(?:[!?])?',prefix) if match[0].strip())
                if selected_clause==revision.get('detail') or owned_prefix:self.state.instruction_coverage.setdefault(revision['source'],{'witnesses':[]}).setdefault('withdrawn_clauses',[]).append(selected_clause)
"""
  new=new.replace(needle,guard+needle,1)
 (dest/name).write_text(new)
 diff=''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile=str(p),tofile=str(dest/name)))
 (dest/(name+'.diff')).write_text(diff)
