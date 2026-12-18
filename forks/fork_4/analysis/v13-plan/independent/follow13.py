"""Optional experiment applied after L. Count only uninterrupted acknowledged edits."""


def apply(text):
    before = """      if (name==buy and order and data and data.get('finished') is False
          and self.step < self.max_steps==len(self.step_rows)+1==self.env.count and count==len(self.step_rows)
          and [r[3] for r in self.step_rows]==[edit,ask] and len(self.tools)==4
          and all(r[0]==j and r[6]==1 for j,r in enumerate(self.step_rows,1))):
        self.order_budget_spent=True"""
    after = """      if (name in (buy,edit) and data and data.get('finished') is False
          and self.step < len(self.step_rows)+1==self.env.count and count==len(self.step_rows)
          and (name==buy and order and [r[3] for r in self.step_rows]==[edit,ask] and len(self.tools)==4
               and all(r[0]==j and r[6]==1 for j,r in enumerate(self.step_rows,1))
               or name==edit and getattr(self,'delayed_order_step',None)==count)):
        self.delayed_order_step=self.env.count
        if self.env.count==self.max_steps:self.order_budget_spent=True"""
    assert text.count(before)==1
    return text.replace(before,after)
