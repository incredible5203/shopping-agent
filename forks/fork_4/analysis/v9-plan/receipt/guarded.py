"""Plan-only revision of the receipt experiment. Keep the failed transformation reproducible."""
from pathlib import Path
import runpy

original = runpy.run_path(str(Path(__file__).with_name('receipt.py')))
replace_once = original['replace_once']


def apply(source, arm='both'):
    text = original['apply'](source, arm)
    if arm == 'direct':
        return text
    # A reported step must never decide whether to inspect the corresponding receipt.
    text = replace_once(text,
        "if data and len(self.tools)==4 and name in (edit,ask) and self.step in (1,2):",
        "if len(self.tools)==4 and name in (edit,ask) and len(self.step_rows)<2:")
    text = replace_once(text,
        "        o=data.get('observation')\n        if (set(data)-{'step','observation','finished','terms'}",
        """        o=(data or {}).get('observation')
        if (not data or type(data.get('step')) is not int or data['step']!=len(self.step_rows)+1
            or data.get('finished') is not False or set(data)-{'step','observation','finished','terms'}""")
    return replace_once(text,
        "and [r[3] for r in self.step_rows]==[edit,ask] and self.declared_risk(data,end)",
        "and [r[3] for r in self.step_rows]==[edit,ask] and self.consent==self.order_key()\n          and self.declared_risk(data,end)")
