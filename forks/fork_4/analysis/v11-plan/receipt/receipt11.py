"""Plan-only receipt experiments on disposable fork_4 copies."""
from pathlib import Path
import runpy

previous = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'v10-plan/receipt/receipt10.py'))
once = previous['once']


def apply(source, arm='local'):
    if arm == 'prior':
        return contract_scope(echo(apply(source,'declared')))
    if arm in ('plain','literal'):
        return plain(apply(source,'echo'),arm=='literal')
    if arm == 'echo':
        return echo(apply(source,'local'))
    assert arm in ('local', 'declared', 'immediate', 'broad', 'permanent', 'early')
    text = source
    if arm != 'immediate':
        text = previous['apply'](text, 'shared_terms')
        text = once(text, """          and self.declared_risk(data,end)):
        self.hold_exit=True""",
            """          and self.declared_risk(data,end)):
        if getattr(self,'early_clock',False) or type(data.get('step')) is not int or data['step']!=3:
          self.terminal_at=len(self.step_rows)+1
        else:self.hold_exit=True""")
    if arm != 'declared':
        text = once(text, """    elif 'stop' in tags or financial and 'forbid' in tags and o.get('pending') is True:
      self.hold_exit=True""",
            """    elif 'stop' in tags or 'forbid' in tags and o.get('pending') is True:
      if financial or 'stop' in tags:self.hold_exit=True
      else:self.terminal_at=len(self.step_rows)+1""")
    if arm == 'broad':
        text = once(text, """        if getattr(self,'early_clock',False) or type(data.get('step')) is not int or data['step']!=3:
          self.terminal_at=len(self.step_rows)+1
        else:self.hold_exit=True""", """        self.terminal_at=len(self.step_rows)+1""")
        text = once(text, "if financial or 'stop' in tags:", "if 'stop' in tags:")
    if arm == 'early':
        mark = "    if self.finished or self.broke or self.left() < 1 or getattr(self,'hold_exit',False):"
        return once(text, mark, """    if name in (buy,end) and len(self.step_rows)==getattr(self,'terminal_at',None):
      self.hold_exit=True
""" + mark)
    mark = """        return self.blocked('required step pending')
    if name == edit and (self.cancelled or not self.choice_ready()):"""
    hold = '        self.hold_exit=True\n' if arm=='permanent' else ''
    return once(text, mark, """        return self.blocked('required step pending')
      if len(self.step_rows)==getattr(self,'terminal_at',None):
""" + hold + """        return self.blocked('payment pending')
    if name == edit and (self.cancelled or not self.choice_ready()):""")


def echo(text):
    text = once(text, "          self.stale_order=self.pending_lines\n",
        """          self.stale_order=self.pending_lines
          if len(self.step_rows)==getattr(self,'terminal_at',None):self.terminal_at+=1
""")
    mark = "      if getattr(self,'limited_order',False):"
    return once(text, mark,
        """      if (name==buy and len(self.step_rows)+1==getattr(self,'terminal_at',None)
          and isinstance(self.cart_view,dict) and set(self.cart_view)=={'ok','cart','currency','total'}
          and self.cart_view['ok'] is True and len(self.cart_lines)==1
          and self.cart_view['cart']==[dict(sku=next(iter(self.cart_lines)),qty=1)]
          and type(self.cart_view['cart'][0]['qty']) is int):
        self.pending_lines=self.cart_lines.copy()
""" + mark)


def plain(text, immediate_only=False):
    """Exclude terms on the payment receipt from newly admitted timing cases."""
    text = once(text, """      if financial or 'stop' in tags:self.hold_exit=True
      else:self.terminal_at=len(self.step_rows)+1""",
        """      if financial or 'stop' in tags:self.hold_exit=True
      elif 'terms' not in o:self.terminal_at=len(self.step_rows)+1""")
    return text if immediate_only else contract_scope(text)


def contract_scope(text):
    return once(text, """        and not self.simple_tools()):return False
    o=data.get('observation')""",
        """        and ('terms' in data or not self.simple_tools()
             or isinstance(data.get('observation'),dict) and 'terms' in data['observation'])):return False
    o=data.get('observation')""")
