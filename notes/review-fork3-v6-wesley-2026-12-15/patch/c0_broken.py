def _c0_broken(block, need):
    if _v16_limit_state(block, need) != 'broken':
        return False
    prop, _, value = str(need).partition(':')
    low = value.strip().lower()
    want = _v16_number(low)
    cmp = _v21_limit_cmp(low) if V21_LIMIT_NOT else ''
    if not want or cmp not in ('eq', 'ge', 'le'):
        return True
    num = '(\\d{1,3}(?:,\\d{3})+(?:\\.\\d+)?|\\d+(?:[.,]\\d+)?)'
    span = num + '\\s*([a-z%"]{0,8})\\s*(?:-|\\u2013|to)\\s*' + num + '\\s*([a-z%"]{0,8})'
    read = lambda t: float(t.replace(',', '')) if re.fullmatch('\\d{1,3}(?:,\\d{3})+(?:\\.\\d+)?', t) else float(t.replace(',', '.'))
    for text in _v16_exact(block, prop.strip()):
        low_text = str(text).lower()
        options = [(min(read(h.group(1)), read(h.group(3))), max(read(h.group(1)), read(h.group(3))), h.group(4) or h.group(2)) for h in re.finditer(span, low_text)]
        options += [(read(h.group(1)), read(h.group(1)), h.group(2)) for h in re.finditer(num + '\\s*([a-z%"]{0,8})', re.sub(span, ' ', low_text))]
        if len(options) < 2 and all((lo == hi for lo, hi, _ in options)):
            continue
        for lo, hi, unit in options:
            if unit and want[1] and unit != want[1]:
                continue
            if (cmp == 'eq' and lo - 1e-09 <= want[0] <= hi + 1e-09) or (cmp == 'ge' and hi >= want[0]) or (cmp == 'le' and lo <= want[0]):
                return False
    return True
