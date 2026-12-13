import sys
sys.dont_write_bytecode = True
sys.path.insert(0, '/tmp/claude-1001/s/316611170844/scratchpad/v16wf/remaining/fixtures')
import endgame_v16 as X
fx = getattr(X, sys.argv[1]); left = int(sys.argv[2])
for p in sys.argv[3:]:
    fx(p, left, True)
