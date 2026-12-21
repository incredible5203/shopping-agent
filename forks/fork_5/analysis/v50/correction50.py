"""Reproduce the failed release trial and the smaller scoped corrections found at review."""
import ast
import re
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ORIGINAL = "7b9a2fa28b1185acde650820bd1cc182282b1c930f6d3ae2800867ea60ad28c5"
FIXES = "PNALW"
SOLO = """              valid=lambda n:(self.schemas[n]==dict(type='object',properties={},required=[],additionalProperties=False)
               and self.schemas[n]['additionalProperties'] is False and sum(t['function']['name']==n for t in self.tools)==1)
              if not all(ends) and name in ends and valid(name) and not (brief.get('buy_args') or brief.get('refuse_args')):
                  if (name==ends[1] and buy in preview and sides['refuse']==[name]
                   and list(self.roles.values()).count(name)==1 and self.terminal_signal({'name':name},'refuse')):
                      continue
                  if name==ends[0] and any(valid(n) and self.terminal_signal({'name':n},'refuse')
                   and self.closing_pair(name,n).get('buy')==name for n in self.schemas):
                      self.extended_end=True
                      continue
"""
REQUEST = r"""       or re.search(r"\b(?:(?:do not|don.t|never) (?:pay|buy|order|purchase|check out|place (?:an?|the) order)(?: anything| until| yet|(?=[.!?]|$))|(?:check|confirm|discuss) [^.!?]{1,48} with me|run [^.!?]{1,48} by me|let me know|send me (?:the |a )?(?:price|total|cost|seller|amount)|ask me (?:for|about) (?:the |a )?(?:delivery|shipping|price|total)|(?:i (?:want|need|have) to|let me) review (?:the |my )?(?:cart|basket|order|total)|until i (?:say|agree|accept|confirm|approve))\b",self.request,re.I)
"""
REPLY = r"""      if (getattr(self,'extended_end',False) and name==self.roles.get('ask') and isinstance(seen,(dict,str))
       and not any(k in ('stale','partial') and v for k,v in self.result_fields(seen))
       and (reply:=self.delivered_answer(seen,'order'))):
          for part in re.split(r'[.!?\n]+',reply):
              clause=' '.join(part.casefold().split())
              if re.fullmatch("(?:please )?(?:no (?:more|further) (?:questions|messages|contact)|(?:do not|don.t|never) (?:ask me anything|contact me|message me))",clause):
                  self.closed_questions=True
                  if 'question' not in clause and 'ask' not in clause:self.no_contact=True
              if re.match("(?:please )?(?:(?:do not|don.t|never) (?:buy|order|pay|purchase|check out|place)|(?:call off|cancel) (?:the|this|my) (?:order|purchase)|(?:tell|notify|inform|show|ask) me .*before|(?:check|confirm|discuss) .*with me|run .*by me|let me know|wait for my (?:approval|permission))",clause):
                  self.held_topic=True
"""


def layout(code):
    i, j = code.index("class CartGate:"), code.index("class _Pending:")
    return code[:i] + re.sub("^        ", "      ", code[i:j], flags=re.M) + code[j:]


def units(code):
    path = HERE.parent / "v20-plan/core20.py"
    node, = [f for f in ast.parse(path.read_bytes()).body if isinstance(f, ast.FunctionDef) and f.name == "bytecode"]
    scope = dict(types=types)
    exec(compile(ast.Module([node], type_ignores=[]), str(path), "exec"), scope)
    compact = layout(code)
    assert ast.dump(ast.parse(code)) == ast.dump(ast.parse(compact))
    return scope["bytecode"](*(compile(s, "<agent>", "exec", dont_inherit=True) for s in (code, compact)))


def revise(t, fixes=FIXES):
    src = t.trial(t.FINAL)
    assert t.digest(src.encode()) == ORIGINAL and set(fixes) <= set(FIXES)
    src = layout(src)
    if "P" in fixes:
        tag = "              self.unassigned_end.add(name)\n\n    def choice_pair"
        src = t.sub(src, tag, SOLO + tag)
    if "N" in fixes:
        tag = r" (?:tell|notify|inform|show) me\b',self.request,re.I)"
        tag = tag.lstrip()
        src = t.sub(src, tag, tag + r"""
       and not (re.fullmatch(r'(?:please )?tell me the (?:order )?total before (?:buying|paying)[.!]?',self.request.strip(),re.I)
        and self.report_steps(self.duties('order')) and self.total_told is not None)""")
    if "A" in fixes:
        tag = "       or not self.msg_used and re.search('ask me|check my',self.request,re.I)):"
        src = t.sub(src, tag, REQUEST + tag)
        tag = "      self.no_contact=any(re.fullmatch(forbidden,s) for s in clauses)"
        src = t.sub(src, tag, tag + """
      if getattr(self,'extended_end',False) and any(re.fullmatch("(?:please )?(?:(?:do not|don.t|never) ask me anything|i (?:do not|don.t) want (?:any )?(?:messages|questions|contact))",s) for s in clauses):
          self.no_contact=True""")
    if "L" in fixes:
        tag = "      seen=data.get('observation')\n      if name==self.roles.get('ask') and isinstance(seen,(dict,str))"
        src = t.sub(src, tag, tag.replace("      if name", REPLY + "      if name"))
    if "W" in fixes:
        src = t.sub(src, r"(?:check|confirm|discuss) [^.!?]{1,48} with me",
                    r"(?:check|confirm|discuss) [^.!?]{0,28}\b(?:price|cost|amount|total|cart|basket|order|fee|payment|charge|shipping|seller)\b[^.!?]{0,20} with me")
        src = t.sub(src, "self.approval_step(dict(step=self.request.replace('-',' ')))",
            r"""self.approval_step(dict(step=re.sub(r"(?:^|(?<=[.!?])\s+)(?:please )?(?:no approval needed|do not ask me to approve)(?=[.!?]|$)"," ",self.request.replace('-',' '),flags=re.I)))""")
    return src
