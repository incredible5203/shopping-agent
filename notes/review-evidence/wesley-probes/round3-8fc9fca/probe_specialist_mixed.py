import sys, io, contextlib
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
with contextlib.redirect_stdout(io.StringIO()):
    import probe_routing_mixed as R
B = R.load('mixed_adaptive')
p = B.InferenceModelPolicy()
print('before any call, plan_repair candidates:', p.candidates('plan_repair', finishing=False))
p.account(p.LIGHT, None)                                  # a 503/timeout: no response body, so no usage
print('after one failed light call (no body): cost_unknown_calls =', p.cost_unknown_calls, '| plan_repair candidates:', p.candidates('plan_repair', finishing=False))
p2 = B.InferenceModelPolicy()
p2.account(p2.LIGHT, {"error": {"code": 429, "message": "rate limited"}})
print('after one 429 error envelope: cost_unknown_calls =', p2.cost_unknown_calls, '| interpretation candidates:', p2.candidates('interpretation', finishing=False))
