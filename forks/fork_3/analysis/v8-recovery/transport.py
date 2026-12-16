"""Common step delivery and shared ending discriminators for repaired fork_3 v8."""


def patch(src: str) -> str:
    def swap(before, after, count=1):
        nonlocal src
        assert src.count(before) == count, (before, src.count(before))
        src = src.replace(before, after)

    # Admit each physical attempt at the step boundary. The proxy uses its
    # max_retries as the total number of sends, including the first one.
    swap('ProxyClient(timeout=95, max_retries=3, retry_delay=1)',
         'ProxyClient(timeout=95, max_retries=1, retry_delay=1)', 2)
    swap('class Cairn:', '''def _store_call(obj, client, name, args):
    if obj.finished or obj.left() <= 0 or getattr(obj, 'delivery', None):
        return
    step = obj.step + 1
    payload = dict(obj.binding, step=step, action=dict(name=name, args=args))
    for attempt in range(4):
        if attempt:
            time.sleep(min(2 ** (attempt - 1), max(0, TASK_SECONDS - obj.clock() - 1)))
        room = TASK_SECONDS - obj.clock() - .5
        if room <= 0:
            break
        client.timeout = min(95, room)
        obj.delivery = payload
        began = time.monotonic()
        try:
            result = client.post_verbose('/environment/call', payload)
        except Exception:
            obj.broke = True
            raise
        finally:
            obj.env_spent += time.monotonic() - began
            obj.env_count += 1
        data = result.data
        if (result.error or {}).get('status') in (400, 401, 402, 403, 404, 409, 422):
            break
        if not (isinstance(data, dict) and type(data.get('step')) is int and data['step'] == step
                and type(data.get('finished')) is bool and data.get('observation') is not None
                and type(data.get('replayed', False)) is bool and not result.error):
            continue
        seen = data['observation']
        obj.step = step
        obj.finished = data['finished']
        obj.dialogue.append({'role': 'assistant', 'content': '', 'tool_call': {'name': name, 'arguments': _dump(args)}, 'environment_result': {'observation': seen, 'finished': obj.finished, 'step': step}})
        if not obj.finished and name in (obj.roles.get('buy'), obj.roles.get('refuse')):
            if not isinstance(seen, dict):
                break
            reasons = seen.get('refusal')
            refused = isinstance(reasons, list) and reasons and all(isinstance(r, str) and r.strip() for r in reasons)
            rejected = seen == {'issue': 'nothing selected'} or seen.get('error') in ('invalid_arguments', 'unknown_tool', 'tool_budget_exceeded')
            if not (refused or rejected or seen.get('status') == 'refused'):
                break
        obj.delivery = None
        return data
    obj.broke = True


class Cairn:''')

    # Use the same delivery boundary in Cairn and the interviewer. Keep their
    # different downstream observation transforms and the interviewer's lock.
    for client, method in [('_env', 'act'), ('_km_env', 'act_now')]:
        start = src.index('    def ' + method + '(self, name: str, args: dict[str, Any])')
        end = src.index('\n    def unspelled(', start)
        body = src[start:end]
        before = body[body.index('        payload = dict(self.binding)'):body.index("                if name != self.roles.get('ask'):")]
        if client == '_env':
            leading = before[before.index('        rest = '):before.index('        for _ in range(4):')]
            condition = "name not in (self.roles.get('buy'), self.roles.get('refuse')) or self.ending(name, args)"
        else:
            leading = '        self.pace()\n'
            condition = "name not in (self.roles.get('buy'), self.roles.get('refuse'), self.roles.get('cart'))"
        body = body.replace(before, leading + f'''        if {condition}:
            data = _store_call(self, {client}, name, args)
            if data is not None:
''')
        body = body[:body.index('            error = result.error or {}')] + '        return None\n'
        swap(src[start:end], body)

    # Resolve the shared mode on the declared enum, including nested fields.
    # A model's reversed fixed arguments must not turn a purchase into a decline.
    start = src.index('    def is_buy(self, name:')
    end = src.index('    def offered(', start)
    swap(src[start:end], '''    def ending_args(self, role, mode_only=False):
        fixed = dict(self.brief.get(role + '_args') or {})
        name = self.roles.get('buy')
        if not name or name != self.roles.get('refuse'):
            return fixed

        def modes(schema):
            props = schema.get('properties') or {}
            out = {}
            for key, prop in props.items():
                if not isinstance(prop, dict):
                    continue
                purchase = _words(key) in ('buy', 'purchase', 'checkout', 'check out', 'place order', 'submit order')
                yes = [x for x in prop.get('enum', []) if _words(x) in ('buy', 'purchase', 'checkout', 'check out', 'place order', 'submit order', 'submit purchase', 'order', 'commit') or purchase and _words(x) == 'yes']
                no = [x for x in prop.get('enum', []) if _words(x) in ('decline', 'no order', 'end without buying', 'refuse', 'cancel', 'no purchase', 'no buy', 'stand down', 'pass') or purchase and _words(x) == 'no']
                if len(yes) == len(no) == 1:
                    out[key] = (yes if role == 'buy' else no)[0]
                elif prop.get('type') == 'boolean' and purchase:
                    out[key] = role == 'buy'
                elif nested := modes(prop):
                    out[key] = nested
            return out

        if not mode_only:
            for args in (fixed, self.brief.get('refuse_args' if role == 'buy' else 'buy_args')):
                if args and self.ending(name, args) == role:
                    return dict(args)
        return modes(self.schemas.get(name, {}))

    def ending(self, name, args):
        buy, refuse = self.roles.get('buy'), self.roles.get('refuse')
        if name != buy or name != refuse:
            return 'buy' if name == buy else 'refuse' if name == refuse else None
        def matches(fixed, actual):
            return isinstance(actual, dict) and all(k in actual and (matches(v, actual[k]) if isinstance(v, dict)
                   else type(v) is type(actual[k]) and v == actual[k]) for k, v in fixed.items())
        roles = [role for role in ('buy', 'refuse') if (fixed := self.ending_args(role, True)) and matches(fixed, args)]
        return roles[0] if len(roles) == 1 else None

    def is_buy(self, name, args):
        return self.ending(name, args) == 'buy'

    def is_refuse(self, name, args):
        return self.ending(name, args) == 'refuse'

''')
    for role in ('buy', 'refuse'):
        swap(f"dict(self.brief.get('{role}_args') or {{}})", f"self.ending_args('{role}')", 2)
    return src
