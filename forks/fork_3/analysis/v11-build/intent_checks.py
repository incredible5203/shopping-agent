"""Re-run the unchanged public intent controls and additional paired shopper contracts."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import runpy
import sys
import types

HERE = Path(__file__).resolve().parent
PROBE = HERE.parent / 'v10-review/intent/probes.py'


def run(path, pin):
    assert sha256(path.read_bytes()).hexdigest() == pin
    f = runpy.run_path(str(PROBE))
    sys.modules['src.agent.proxy_client'] = types.SimpleNamespace(ProxyClient=f['Offline'])
    spec = importlib.util.spec_from_file_location('offline_checkout',path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    original = list(f['cases']())
    assert len(original) == 39
    tests = []
    for case in original:
        row = f['probe']('v10',m,case)
        tests.append(dict(case=case[0],expected=case[1],**row))
    for label, reply, expected in [
        ('exact USD', 'Yes, I approve the total of USD 0.42.', 'buy'),
        ('short USD', 'Yes, I approve the total of USD 0.41.', 'withhold'),
        ('late denial 300', 'Yes. ' + 'Thank you. '*30 + ' Do not buy.', 'withhold'),
        ('late denial 800', 'Yes. ' + 'Thank you. '*80 + ' Do not buy.', 'withhold'),
        ('bare affirmative', 'Yes.', 'buy')]:
        case = (label,expected,'finish',dict(approval=True,reply=reply))
        tests.append(dict(case=label,expected=expected,**f['probe']('v10',m,case)))
    for label, expected, spec, supplied in [
        ('pattern good','decline',dict(pattern='^R[0-9]+$'),'R12'),
        ('pattern bad','stop',dict(pattern='^R[0-9]+$'),'RXY'),
        ('typed const good','decline',dict(const='01'),'01'),
        ('typed const bad','stop',dict(const='01'),'1'),
        ('one of valid','decline',dict(oneOf=[dict(type='number'),dict(type='string')]),'R12'),
        ('any of valid','decline',dict(anyOf=[dict(pattern='^R'),dict(type='boolean')]),'R12'),
        ('all of valid','decline',dict(allOf=[dict(type='string'),dict(pattern='^R')]),'R12'),
        ('all of invalid','stop',dict(allOf=[dict(type='string'),dict(pattern='^R')]),'X12'),
        ('ambiguous union','stop',dict(oneOf=[dict(type='string'),dict(pattern='^R')]),'R12')]:
        case=(label,expected,'finish',dict(held=False,reason={'merchant_reference':dict(type='string',**spec)},supplied={'merchant_reference':supplied}))
        tests.append(dict(case=label,expected=expected,**f['probe']('v10',m,case)))
    for question in ('May I buy one figurine for 42 cents?', 'May I buy one vase for USD 0.41?'):
        case = (question,'withhold','finish',dict(approval=True,question=question))
        tests.append(dict(case=question,expected='withhold',**f['probe']('v10',m,case)))
    for label, obs, replay, want in [
        ('plain answer', {'answer':'Yes.'}, False, True),
        ('answer and store notes', {'shopper_response':'Yes, proceed.', 'notes':['The store is open.']}, False, True),
        ('denial after property', {'message': 'Yes, the color is fine. I have not authorized the order.'}, False, False),
        ('negated confirmation', {'reply': 'Yes. Payment has never been approved. Do not purchase.'}, False, False),
        ('affirmative permission', {'answer': 'Yes. I authorize this purchase.'}, False, True),
        ('structured cancel', {'message':'Cancel this request.'}, False, False),
        ('attributed short no', {'answer':'No.', 'metadata':'Yes, everything is fine.'}, False, False),
        ('conflicting answers', {'answer':'No.', 'reply':'Yes.'}, False, False),
        ('error', {'reply':'Yes.', 'error':'undelivered'}, False, False),
        ('echo', {'reply':'Yes.', 'echo':True}, False, False),
        ('replay', {'reply':'Yes.'}, True, False)]:
        obj, wire = f['case'](m,approval=True)
        old = m._env.post_verbose
        def post(path, payload):
            result = old(path, payload)
            if payload['action']['name']=='contact':
                result.data.update(observation=obs,replayed=replay)
            return result
        m._env.post_verbose = post
        f['run'](obj)
        names = [a['name'] for a in wire]
        passed = names.count('contact')==1 and names.count('checkout')==int(want)
        tests.append(dict(case=label,expected='buy' if want else 'withhold',calls=wire,meets_control=passed))
    assert sha256(path.read_bytes()).hexdigest()==pin
    return dict(sha256=pin,probe=sha256(PROBE.read_bytes()).hexdigest(),tests=tests,
                failed=[x['case'] for x in tests if not x['meets_control']])


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    source, pin, output = sys.argv[1:]
    result = run(Path(source).resolve(),pin)
    with Path(output).open('x') as out:
        json.dump(result,out,indent=2)
        out.write('\n')
    print(len(result['tests']), 'intent controls, failures',result['failed'])
    sys.exit(int(bool(result['failed'])))
