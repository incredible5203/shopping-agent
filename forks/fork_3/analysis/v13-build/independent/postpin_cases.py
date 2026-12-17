"""Fresh public contrasts for 90b65f26 only. Keep separate from the earlier 44."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Probe:
    name: str
    details: dict
    reply: str = 'Yes, if the lantern color is blue.'
    outcome: str = 'hold'
    mode: str = ''
    reverse: bool = False
    correct_on_first_try: bool = False

BOTH = 'Yes, if the lantern color is blue and the lantern finish is matte.'
FALLBACK = 'Yes, if the lantern color is blue. Otherwise decline.'
NO_NEWS = 'Yes, I approve the order. I do not want the newsletter.'
CASES = (
    Probe('direct_blue', {'color':'blue'},outcome='buy'),
    Probe('omitted', {'shell':'aluminum'}),
    Probe('null', {'color':None}),
    Probe('unknown_literal', {'color':'unknown'},FALLBACK),
    Probe('unspecified_literal', {'color':'not specified'},FALLBACK),
    Probe('unspecified_list', {'colors_offered':['blue','red']}),
    Probe('unselected', {'color':['blue','red']}),
    Probe('unresolved_choice', {'color':'blue or red'}),
    Probe('case_only', {'carrying_case':{'color':'blue'}}),
    Probe('case_conflict', {'color':'red','carrying_case':{'color':'blue'}},FALLBACK,'refuse'),
    Probe('case_irrelevant', {'color':'blue','carrying_case':{'color':'red'}},FALLBACK,'buy'),
    Probe('two_true', {'color':'blue','finish':'matte'},BOTH,'buy'),
    Probe('one_unknown', {'color':'blue'},BOTH),
    Probe('one_contrary', {'color':'blue','finish':'gloss'},BOTH),
    Probe('unknown_and_contrary', {'finish':'gloss'},BOTH),
    Probe('unconditional_omitted', {'shell':'aluminum'},'Yes, I approve the order.','buy'),
) + tuple(
    Probe(f'{mode}_{order}_{selection}',{},'','buy',mode,order=='rev',selection=='right')
    for mode in ('two_eligible','one_unknown','one_sold','different_prices')
    for order in ('fwd','rev')
    for selection in ('wrong','right')
)
