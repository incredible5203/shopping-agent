"""Same Part A/B as r14_money.py, on v15/v13 (4ff492d, the pre-regression round-12 delivery) for a baseline."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun/r14single_patched")
import r14lib, lib
A = r14lib.A
A["S0v15"] = lib.load(r14lib.OLD + "S0_v15.py", "r14_s0_v15"); A["S1v13"] = lib.load(r14lib.OLD + "S1_v13.py", "r14_s1_v13")
r14lib.SLOTS = ("S0v15", "S1v13")
src = open("/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r15-62b7640/rerun/r14single_patched/r14_money.py").read()
src = src.split("# one question text")[0].replace("import r14lib\n", "").replace("from r14lib import A, MP", "from r14lib import MP")
exec(compile(src, "r14_money_body", "exec"))
