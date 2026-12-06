"""R14 loader: current S0/S1 from miners/ (via lib13) plus v16/v14 (11fa34d) from scratch copies. No repo writes."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r13-11fa34d/review-single/probes")
import lib13, lib
from lib13 import A, MP
OLD = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r14-5963aa9/review-single/old/"
A["S0old"] = lib.load(OLD + "S0_v16.py", "r14_s0_v16")
A["S1old"] = lib.load(OLD + "S1_v14.py", "r14_s1_v14")
assert A["S0"].IMPLEMENTATION_ID.endswith("v17") and A["S1"].IMPLEMENTATION_ID.endswith("v15")
assert A["S0old"].IMPLEMENTATION_ID.endswith("v16") and A["S1old"].IMPLEMENTATION_ID.endswith("v14")
SLOTS = ("S0old", "S0", "S1old", "S1")
