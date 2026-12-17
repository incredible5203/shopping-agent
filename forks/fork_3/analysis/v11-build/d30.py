"""Rebind only the source identity of the historical independent D30 reader."""
from hashlib import sha256
import json
from pathlib import Path
import sys

reader = Path(__file__).resolve().parents[1] / 'v10-build/d30/checkout.py'
raw = reader.read_bytes()
assert __debug__ and sha256(raw).hexdigest() == 'd91f34fea06fc8f916445470959b1b36e9b5434ab3155680c12e19eefc453d82'
path = Path(sys.argv[1])
data = path.read_bytes()
assert len(data)<900000 and sha256(data).hexdigest()==sys.argv[2]
text = raw.decode()
assert text.count('== 899700')==1
state = dict(__file__=str(reader),__name__='v11_read')
exec(compile(text.replace('== 899700','== '+str(len(data))),str(reader),'exec'),state)
state['VALIDATED'] = sys.argv[2]
result = state['run'](str(path))
assert path.read_bytes()==data
print(json.dumps(result, indent=2))
