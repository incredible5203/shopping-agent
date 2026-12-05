"""Final recorded-TF6 gate, retaining the earlier successful phase separately."""
from pathlib import Path
import family_gate as F

paths=[Path(__file__).resolve(),F.ROOT/'tests/test_r3_recorded_tf6.py',F.ROOT/'tests/r3_tf6_world.py']
before=[F.bound(p) for p in paths]
F.write(F.OUT/'tf6-final-v3-fixture-before.json',before)
F.run('source-fourth-tf6',['tests/test_r3_recorded_tf6.py','-k','multi_optimizer'])
after=[F.bound(p) for p in paths]
F.write(F.OUT/'tf6-final-v3-fixture-after.json',{'inputs_stable':before==after,'after':after})
assert before==after
