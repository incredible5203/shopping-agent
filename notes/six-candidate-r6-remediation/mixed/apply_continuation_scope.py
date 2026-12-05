from pathlib import Path
p=Path('implementations/mixed_adaptive/agent.py');s=p.read_text()
s=s.replace("if field is None and directive and directive[1] not in {'go','do','get','buy','order','purchase','proceed','place','submit','approve','authorize','accept','refuse','reject','decline','take'}:return True", "if field is None and directive and directive[1] not in {'go','do','get','buy','order','purchase','proceed','place','submit','approve','authorize','accept','refuse','reject','decline','take'}:\n                attached=index>0 and re.match(r'^go (?:ahead|on)(?: then)?\\s*,',normalized) and not re.search(r'[.!?;]',normalized)\n                if not attached:return True")
p.write_text(s)
p=Path('implementations/mixed_adaptive/alternate.py');s=p.read_text()
s=s.replace("if property_field is None and directive and directive[1] not in {'go','do','get','buy','order','purchase','proceed','place','submit','approve','authorize','accept','refuse','reject','decline','take'}:return False", "if property_field is None and directive and directive[1] not in {'go','do','get','buy','order','purchase','proceed','place','submit','approve','authorize','accept','refuse','reject','decline','take'}:\n                attached=clause!=clauses[0] and re.match(r'^go (?:ahead|on)(?: then)?\\s*,',text) and not re.search(r'[.!?;]',text)\n                if not attached:return False")
p.write_text(s)
