"""R12-X2: method-level minimal pairs. Each round-11 corpus sentence (now development evidence) is paired with a one-word
or one-phrase variant. Calls X0 _bound_speech_act / _property_disposition, M0 local_stance and M1 response_attitude directly
on the current artifacts. Accepted = 'yes'/'no' vote (or True) for its kind; None/False = not recognised."""
import importlib.util, os, sys
from pathlib import Path
ROOT = Path(os.environ.get('ORO_PRIVATE_ROOT') or Path(__file__).resolve().parents[5])
sys.path.insert(0, str(ROOT.parents[1] / 'public' / 'oro'))
def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
X0 = load(ROOT / 'miners/03_mixed_adaptive/agent.py', 'x0v8')
M0 = load(ROOT / 'miners/02_multi_optimizer/agent.py', 'm0v8')
M1 = load(ROOT / 'miners/02_multi_optimizer/agent_v1.py', 'm1v8')
PAIRS = [  # (kind, round-11 sentence, minimal variant)
    ('approve', "Okay, sounds like a plan.", "Okay, sounds like a good plan."),
    ('approve', "Yes, I'm good with that.", "Yes, I'm okay with that."),
    ('approve', "Yes, happy to proceed.", "Yes, glad to proceed."),
    ('approve', "Go on then, get it.", "Go on then, grab it."),
    ('approve', "Yes, that'll do nicely.", "Yes, that'll do just fine."),
    ('approve', "Sure, I'm happy with that.", "Sure, I'm happy with that one."),
    ('reject', "No, I'd rather keep looking.", "No, I'd rather look elsewhere."),
    ('reject', "Hmm, I'll skip it.", "Hmm, I'll give it a miss."),
    ('nopref', "Whatever is fine.", "Whatever is fine by me."),
    ('nopref', "I don't mind either way.", "I really don't mind either way."),
    ('nopref', "Not fussed about the bulb.", "Not too fussed about the bulb."),
    ('nopref', "Any of them would do.", "Any of them will do."),
    ('nopref', "No preference.", "No preference at all."),
]
def x0(kind, text):
    if kind == 'nopref':
        return bool(X0._property_disposition(text, 'bulb type'))
    v = X0._bound_speech_act(text)
    return v == ('yes' if kind == 'approve' else 'no')
def m0(kind, text):
    return bool(M0.local_stance(text)) if kind != 'nopref' else None
def m1(kind, text):
    return bool(M1.response_attitude(text.lower().strip(' .!'))) if kind != 'nopref' else None   # M1's speech-act gate (backed by selection_expression)
print('%-8s %-36s %-36s | X0 r11/variant | M0 r11/variant | M1 r11/variant' % ('kind', 'round-11 sentence', 'variant'))
for kind, a, b in PAIRS:
    print('%-8s %-36s %-36s | %s/%s | %s/%s | %s/%s' % (kind, a, b, x0(kind, a), x0(kind, b), m0(kind, a), m0(kind, b), m1(kind, a), m1(kind, b)))
