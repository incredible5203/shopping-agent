from pathlib import Path
R=Path(__file__).resolve().parents[3]
p=R/'implementations/multi_optimizer/agent.py';s=p.read_text()
s=s.replace("        t=re.sub(r\"\\b(i|that|it)'m\\b\",r'\\1 am',t)", "        t=re.sub(r\"\\b(i|that|it)'m\\b\",r'\\1 am',t)\n        t=re.sub(r\"\\blet's\\b\",'let us',t)",1)
s=s.replace("                    literal_unit=value['unit'];operand=", "                    literal_unit=value['unit']\n                    if self.budget and literal_unit!=self.budget['unit'] and normalized(literal_unit)==normalized(self.budget['unit']) and not any(offer.currency==literal_unit for offer in self.offers.values() if offer.opened):raise ValueError('case-only currency alias lacks an exact observed unit')\n                    operand=",1)
p.write_text(s)
p=R/'implementations/multi_optimizer/alternate.py';s=p.read_text()
s=s.replace("        source=re.sub(r\"\\bi'm\\b\",'i am',source)", "        source=re.sub(r\"\\bi'm\\b\",'i am',source)\n        source=re.sub(r\"\\blet's\\b\",'let us',source)",1)
s=s.replace("                    spelling=re.search", "                    if isinstance(currency,str) and self.budget and currency!=self.budget['unit'] and words(currency)==words(self.budget['unit']) and not any(offer['currency']==currency for offer in self.offers.values() if offer['ready']):raise ValueError('currency alias differs from the observed literal')\n                    spelling=re.search",1)
p.write_text(s)
