"""Anthony R18 MIXED helpers: replay recorded real responses (run3) through staged X0/X1 bytes, optionally
transforming recorded responses in the REPLAY LAYER ONLY, and continuing with an honest scripted responder.
No network, no paid call: the engine's ProxyClient is replaced by a local proxy object."""
import collections, copy, hashlib, json, os, subprocess, sys, threading, time
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, '/tmp/oro-private-test-deps')
sys.path.insert(0, '/work/_tensor/oro/private/oro/tests')
import r16_live_worlds as r16  # noqa: E402
import r16_mixed_live_responders as R16M  # noqa: E402

ROOT = Path('/work/_tensor/oro/private/oro')
REPRO = ROOT / 'notes/submissions/r17-m0-hot2-2026-12-07/real-inference-repro'
CALLS = REPRO / 'run3/calls.jsonl'
HERE = Path(__file__).resolve().parent
X0 = ROOT / 'miners/03_mixed_adaptive/agent.py'
X1 = ROOT / 'miners/03_mixed_adaptive/agent_v1.py'
X1V19 = HERE / 'staged' / 'X1-b393eeb4.py'
GOALS = ['t-0040fbe66b', 't-20fcb00ff0', 't-fc0b16b797']
GNAME = {'t-0040fbe66b': 'router', 't-20fcb00ff0': 'dining', 't-fc0b16b797': 'glasses'}
EXPECT = {X0: '5537960ff796c077df0492497cbdb56ba5d24cbd4e7588422c77c976bc6f4c9b',
          X1: '1b55117a3d865e1d8c95bd2061479fb9fb0286df6bf7a79ab3eac5c7f1cdde39',
          X1V19: '9ef022ce1bed360b37c20587ad4da48e823f367eb4c6aa6b334781d12fad04ee'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stage():
    X1V19.parent.mkdir(exist_ok=True)
    if not X1V19.exists():
        env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='safe.directory', GIT_CONFIG_VALUE_0='*')
        data = subprocess.run(['git', '-C', str(ROOT), 'show', 'b393eeb4:miners/03_mixed_adaptive/agent_v1.py'],
                              capture_output=True, check=True, env=env).stdout
        X1V19.write_bytes(data)
    for path, want in EXPECT.items():
        got = sha(path)
        assert got == want, (path, got)
    return {str(p): (sha(p)[:12], Path(p).stat().st_size) for p in EXPECT}


def recorded(slot, task, include_capped=False):
    out = []
    for line in open(CALLS):
        row = json.loads(line)
        if row['episode'] == f'{slot}:{task}' and (include_capped or not row.get('capped')):
            out.append(row)
    return out


def all_rows():
    return [json.loads(line) for line in open(CALLS)]


def shape_of(payload):
    return 'tools' if payload.get('tools') else 'json'


def content_of(body):
    try:
        return body['choices'][0]['message'].get('content')
    except (KeyError, IndexError, TypeError):
        return None


def decode(content):
    text = (content or '').strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[-1].rsplit('```', 1)[0]
    return json.loads(text)


def with_content(body, content, finish=None):
    body = copy.deepcopy(body)
    body['choices'][0]['message']['content'] = content
    if finish:
        body['choices'][0]['finish_reason'] = finish
    return body


def request_diff(engine_req, rec_req):
    """'exact' when model, max_tokens, tools/response_format and messages equal the recorded upstream request."""
    if rec_req is None:
        return 'no-recorded-request'
    notes = []
    for key in ('model', 'max_tokens'):
        if engine_req.get(key) != rec_req.get(key):
            notes.append(f'{key}:{engine_req.get(key)}!={rec_req.get(key)}')
    if bool(engine_req.get('tools')) != bool(rec_req.get('tools')):
        notes.append('shape')
    em, rm = engine_req.get('messages') or [], rec_req.get('messages') or []
    if len(em) != len(rm):
        notes.append(f'messages:{len(em)}!={len(rm)}')
    for i, (a, b) in enumerate(zip(em, rm)):
        if a.get('content') == b.get('content'):
            continue
        try:
            da, db = json.loads(a['content']), json.loads(b['content'])
            keys = sorted(k for k in set(da) | set(db) if da.get(k) != db.get(k)) if isinstance(da, dict) and isinstance(db, dict) else ['<non-object>']
            notes.append(f'msg{i}({a.get("role")}) keys differ: {keys[:8]}')
        except (ValueError, TypeError, KeyError):
            notes.append(f'msg{i}({a.get("role")}) text differs (len {len(a.get("content") or "")} vs {len(b.get("content") or "")})')
    return 'exact' if not notes else '; '.join(notes)


class Hybrid(r16.HarnessProxy):
    """Recorded responses first (optionally transformed), then an honest scripted responder.

    align='strict': a recorded response is used only while the engine's call matches the recorded call's
    model and shape; at the first mismatch the episode is 'diverged' and every later call is scripted
    (or a network error when no fallback is given, as in the briefing's ReplayProxy)."""

    def __init__(self, world, rows, *, transform=None, fallback=None, stop_after_rows=False):
        super().__init__(world, responder=fallback, strict_models=True)
        self.rows, self.transform, self.fallback = rows, transform, fallback
        self.ptr, self.diverged, self.log = 0, False, []
        self.stop_after_rows = stop_after_rows

    def _inference(self, json_data):
        payload = copy.deepcopy(json_data)
        idx = len(self.log)
        rec = self.rows[self.ptr] if (self.ptr < len(self.rows) and not self.diverged) else None
        entry = {'i': idx + 1, 'model': payload.get('model', '').split('/')[-1], 'shape': shape_of(payload),
                 'max_tokens': payload.get('max_tokens'), 'bytes': len(json.dumps(payload, ensure_ascii=False).encode()),
                 'payload': payload}
        if rec is not None and rec['model'] == payload.get('model') and shape_of(rec['request']) == shape_of(payload):
            self.ptr += 1
            entry['src'] = 'recorded#%d' % rec['call']
            entry['req'] = request_diff(payload, rec['request'])
            status, body = rec.get('status'), rec.get('response')
            note = None
            if self.transform is not None and status == 200 and isinstance(body, dict) and 'choices' in body:
                body, note = self.transform(rec, copy.deepcopy(body), payload)
            entry['transform'] = note
            entry['finish'] = (body.get('choices') or [{}])[0].get('finish_reason') if isinstance(body, dict) and body.get('choices') else None
            entry['usage'] = body.get('usage') if isinstance(body, dict) else None
            self.log.append(entry)
            self.requests.append(payload)
            if status == 200 and isinstance(body, dict) and 'choices' in body:
                return copy.deepcopy(body), None
            return None, {'kind': 'upstream', 'status': status, 'body': json.dumps(body)[:800]}
        if rec is not None:
            self.diverged = True
            entry['diverged_from'] = 'recorded#%d(%s/%s)' % (rec['call'], rec['model'].split('/')[-1], shape_of(rec['request']))
        if self.fallback is None or (self.stop_after_rows and not self.diverged):
            entry['src'] = 'none(network error)'
            self.log.append(entry)
            self.requests.append(payload)
            return None, {'kind': 'network', 'status': None, 'body': 'no response (network error or timeout)'}
        entry['src'] = 'scripted'
        self.log.append(entry)
        body, error = super()._inference(json_data)
        if body is None:
            entry['src'] = 'gated-net-err'
        self.requests.pop()  # HarnessProxy appended; keep one entry per call
        self.requests.append(payload)
        entry['finish'] = (body or {}).get('choices', [{}])[0].get('finish_reason') if body else None
        entry['scripted_content'] = (body or {}).get('choices', [{}])[0].get('message', {}) if body else error
        return body, error


def load(path):
    return r16.load_engine('X', path=path)


def run(path, task, proxy_factory, *, trace=True, watchdog=300):
    """Run one episode with a fake monotonic clock; return (proxy, world, events, exceptions, error)."""
    for key in ('INFERENCE_PROVIDER', 'SANDBOX_MODEL', 'ORO_MINER_MODEL_PIN'):
        os.environ.pop(key, None)
    module = load(path)
    world = r16.LiveWorld(task, search='complete')
    proxy = proxy_factory(world)
    module.ProxyClient = lambda **kw: proxy
    clock = {'t': 1000.0}

    def monotonic():
        clock['t'] += 0.001
        return clock['t']
    module.time = SimpleNamespace(monotonic=monotonic, time=time.time, sleep=lambda s: None, perf_counter=time.perf_counter,
                                  perf_counter_ns=time.perf_counter_ns, monotonic_ns=lambda: int(monotonic() * 1e9),
                                  process_time=time.process_time)
    target_file = str(Path(path))
    lines = Path(path).read_text().splitlines()
    found, events, out = [], [], {}
    skip = {'GeneratorExit', 'StopIteration', 'StopAsyncIteration'}

    def local(frame, event, arg):
        if event == 'exception' and frame.f_code.co_filename == target_file:
            exc = arg[1]
            if type(exc).__name__ not in skip:
                found.append((len(proxy.log), frame.f_code.co_name, frame.f_lineno, f'{type(exc).__name__}: {str(exc)[:240]}'))
        return local

    def glob(frame, event, arg):
        return local if frame.f_code.co_filename == target_file else None

    def target():
        if trace:
            sys.settrace(glob)
        try:
            module.run_episode(world.episode(), telemetry=events)
        except BaseException as exc:  # noqa: BLE001
            out['error'] = repr(exc)[:300]
        finally:
            sys.settrace(None)
    th = threading.Thread(target=target, daemon=True)
    th.start()
    th.join(watchdog)
    out['hung'] = th.is_alive()
    return SimpleNamespace(proxy=proxy, world=world, events=events, exc=found, error=out.get('error'), hung=out['hung'],
                           verdict=r16.judge(world), lines=lines, module=module)


def first_exc_per_call(res, limit=3):
    """Deepest-first distinct exception messages per inference index (index = calls made so far)."""
    per = collections.OrderedDict()
    for idx, fn, ln, msg in res.exc:
        bucket = per.setdefault(idx, [])
        if not any(m == msg for _, _, m in bucket):
            bucket.append((fn, ln, msg))
    return {k: v[:limit] for k, v in per.items()}


def world_summary(world):
    calls = [c.get('name') if isinstance(c, dict) else str(c) for c in world.calls]
    return {'world_calls': len(calls), 'calls': calls, 'orders': world.orders, 'declines': world.declines,
            'end': world.end_reason, 'messages': world.messages}


def episode_outcome(events):
    rows = [e for e in events if e.get('event') == 'episode']
    return rows[-1] if rows else None


# ---------- honest scripted continuation -------------------------------------------------------------
INTERP_KEYS = ('requirements', 'budget', 'money_unit', 'criteria', 'objective', 'procedures', 'item_intents', 'clauses',
               'questions_limit', 'expected_quantities', 'requirements_complete', 'same_seller', 'pareto')


def _remap_item(value, real):
    """Replace the scripted responder's item id '1' by the accepted real plan's item id (honest continuation)."""
    if isinstance(value, list):
        return [_remap_item(v, real) for v in value]
    if not isinstance(value, dict):
        return value
    out = {}
    for k, v in value.items():
        if k == 'item' and v == '1':
            out[k] = real
        elif k in ('candidate_items', 'item_by_id') and isinstance(v, dict):
            out[k] = {kk: (real if vv == '1' else vv) for kk, vv in v.items()}
        elif k == 'expected_quantities' and isinstance(v, dict):
            out[k] = {(real if kk == '1' else kk): vv for kk, vv in v.items()}
        else:
            out[k] = _remap_item(v, real)
    return out


def real_item(payload):
    try:
        snap = json.loads(payload['messages'][-1]['content'])
    except (ValueError, KeyError, IndexError, TypeError):
        return None
    prev = snap.get('previous_plan') or {}
    reqs = prev.get('requirements') or snap.get('requirements') or {}
    rows = list(reqs.values()) if isinstance(reqs, dict) else reqs if isinstance(reqs, list) else []
    items = [str(r.get('item')) for r in rows if isinstance(r, dict) and r.get('item') is not None]
    return items[0] if items else None


def x0_fallback(world, sticky, allow=()):
    """Honest r16 X0 responder. sticky()=True: once a real (recorded) plan was accepted, later scripted planner patches
    omit the request-interpretation keys so the real model's interpretation stays committed, and refer to the real
    plan's item id instead of the responder's '1'."""
    base = R16M.x0(world, 'honest')
    memo = {'item': None}

    def respond(payload, proxy):
        answer = base(payload, proxy)
        if sticky() and isinstance(answer, dict):
            memo['item'] = real_item(payload) or memo['item']
            answer = {k: v for k, v in answer.items() if k not in INTERP_KEYS or k in allow}
            if memo['item'] and memo['item'] != '1':
                answer = _remap_item(answer, memo['item'])
        return answer
    return respond


def x1_fallback(world):
    """Honest r16 X1 responder; adds the honest tool interfaces to every proposal (interfaces replace, never rewrite
    goals), because the r16 responder supplies them only together with goals."""
    base = R16M.x1(world, 'honest')
    probe = R16M.x1(world, 'honest')

    def respond(payload, proxy):
        answer = base(payload, proxy)
        if isinstance(answer, dict) and 'interfaces' not in answer:
            snap = json.loads(payload['messages'][-1]['content'])
            full = probe({'messages': [{'role': 'user', 'content': json.dumps({**snap, 'goals': None})}]}, proxy)
            answer['interfaces'] = full.get('interfaces')
        return answer
    return respond


def usage_row(body):
    u = (body or {}).get('usage') or {}
    return u.get('prompt_tokens'), u.get('completion_tokens'), u.get('cost')
