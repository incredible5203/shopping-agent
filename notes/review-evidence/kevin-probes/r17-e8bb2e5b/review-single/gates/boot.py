"""Make r16 probe modules use lib17 (S0prev=v19@13ac3680, S1prev=v17@1bd69388, S0/S1=current)."""
import sys
sys.dont_write_bytecode = True
HERE = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r17-e8bb2e5b/review-single/gates"
R16 = "/work/_tensor/oro/private/oro/notes/review-evidence/kevin-probes/r16-497a90f0/review-single"
sys.path[:0] = [HERE, R16, R16 + "/probes"]
import lib17
sys.modules["lib16"] = lib17
_argv = sys.argv; sys.argv = [_argv[0], "none"]
import r16_gates as G
sys.argv = _argv
