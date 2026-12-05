"""X0 on public TF6 search shape (no complete/total): plain red purchase and recorded stockout; plus ack-only message."""
import io, contextlib, sys
import common, exp_tf6
common.AGENT = '/work/_tensor/oro/private/oro/miners/03_mixed_adaptive/agent.py'
for mode, rs, so in (('normal', True, False), ('stockout', True, False), ('normal', False, True), ('stockout', True, True)):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        w = exp_tf6.run(mode, real_search=rs, sent_only=so, verbose=True)
    out = buf.getvalue().splitlines()
    print(out[0]); print(out[1][:600])
    fb = [l for l in out if 'last guard feedback' in l]
    if fb: print('  ', fb[-1][:400])
    for m in w.messages: print('    msg>', m[:160].replace('\n', ' '))
