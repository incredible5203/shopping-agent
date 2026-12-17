"""Combine parallel controller helpers. Verify every original method pair before joining."""
import ast
from textwrap import dedent, indent


def tree(s):
    return ast.dump(ast.parse(dedent(s)))


def apply(source,extra=False):
    parsed = ast.parse(source)
    raw = source.splitlines(keepends=True)
    offsets = [0]
    for line in raw:
        offsets.append(offsets[-1]+len(line))
    def routines(t):
        return {n.name:n for n in t.body if isinstance(n,ast.FunctionDef)}
    def span(n):
        return offsets[n.lineno-1],offsets[n.end_lineno]
    def code(n):
        return source[slice(*span(n))]
    changes = []
    def replace(n,s):
        changes.append((*span(n),s))
    ca,km = [routines(n) for n in parsed.body if isinstance(n,ast.ClassDef) and n.name in ('Cairn','KmAsk')]
    # Aliases already present in the parent, including per-client spelling state kept below.
    aliases = {n.targets[0].id:n.value.id for n in parsed.body if isinstance(n,ast.Assign)
               and isinstance(n.targets[0],ast.Name) and isinstance(n.value,ast.Name)
               and n.targets[0].id.startswith(('_km_','KM_'))}
    def mapped(s):
        for k,v in sorted(aliases.items(),key=lambda x:-len(x[0])):
            s=s.replace(k,v)
        return s
    def between(s,l,r):
        i = s.index(l)
        return s[i:s.index(r,i+len(l))]
    top=routines(parsed)
    a,b=code(top['_shape']),code(top['_km_shape'])
    words=between(a,'        limit = schema','    if isinstance(value, str) and isinstance(schema.get(\'minLength')
    literal="        value = value[:schema['maxLength']]\n"
    if not extra:
        assert tree(mapped(b).replace('_km_shape','_shape').replace(literal,words))==tree(a)
        new=a.replace('where, faults):','where, faults, literal_cut=False):').replace(
            words,'        if literal_cut:\n'+indent(literal,'    ')+'        else:\n'+indent(words,'    '))
        assert new.count(', faults)')==2
        replace(top['_shape'],new.replace(', faults)',', faults, literal_cut)'))
        replace(top['_km_shape'],b.splitlines(True)[0]+'    return _shape(value, schema, where, faults, True)\n')
    for key in (('value_words','adopt_labels','note_read') if extra else ('search_template','take_heard','described','lane_keys','absorb','unspelled','part_shelves','cap_keys')):
        left,right=ca[key],km[key]
        a,b=code(left),mapped(code(right))
        args=[x.arg for x in left.args.args]
        assert ast.dump(left.args)==ast.dump(right.args)
        passed='True'
        arg='interview=False'
        if key=='note_read':
            learn='        self.learn_words(name, args, seen)\n'
            assert tree(a.replace(learn,''))==tree(b)
            new=a.replace(learn,'        if not interview:\n    '+learn)
        elif key in ('value_words','adopt_labels'):
            start,end={
                'value_words':('            if n == number and need','            if n != number or need'),
                'adopt_labels':('        strays = [label for label in strays','        if strays and len(orphans)')
            }[key]
            more=between(b,start,end)
            assert tree(b.replace(more,'').replace('KM_FLOOR','FLOOR'))==tree(a)
            new=b.replace(more,start[:len(start)-len(start.lstrip())]+'if interview:\n'+indent(more,'    ')).replace('re.search(KM_FLOOR,','re.search(KM_FLOOR if interview else FLOOR,')
        elif key in ('search_template','take_heard','described'):
            start,end={
                'search_template':('                    options = (props.get(k)', '                return (tool, keep, field)'),
                'take_heard':('                if not hit:',"        for entry in _items(heard.get('free')):"),
                'described':('        if any((self.value_seen','        if re.search(')
            }[key]
            extra=between(b,start,end)
            assert tree(a)==tree(b.replace(extra,''))
            spaces=start[:len(start)-len(start.lstrip())]
            new=b.replace(extra,spaces+'if interview:\n'+indent(extra,'    '))
        elif key=='absorb':
            changes_a=between(a,'                    if self.stock_key and old','                    self.rows[ident].update')
            changes_b=between(b,'                    flags = [','                    self.rows[ident].update')
            assert tree(a)==tree(b.replace(changes_b,changes_a))
            new=a.replace(changes_a,'                    if interview:\n'+indent(changes_b,'    ')+'                    else:\n'+indent(changes_a,'    '))
        elif key=='lane_keys':
            assert tree(a)==tree(b.replace('_v18_id_key(key, table)','_id_key(key)'))
            new=a.replace('not _id_key(key)','not (_v18_id_key(key, table) if interview else _id_key(key))')
        elif key=='unspelled':
            assert tree(a)==tree(b.replace('_km_fold_twins','_fold_twins').replace('KM_RECORD_FIELDS','RECORD_FIELDS'))
            new=a.replace('_fold_twins(', '(_km_fold_twins if interview else _fold_twins)(').replace('< RECORD_FIELDS','< (KM_RECORD_FIELDS if interview else RECORD_FIELDS)')
        elif key=='part_shelves':
            assert tree(a)==tree(b.replace('_km_roots','_roots'))
            arg,passed='roots=_roots','_km_roots'
            new=a.replace('_roots(','roots(')
        else:
            assert tree(a)==tree(b.replace('KM_CAP_', 'CAP_'))
            new=a
            for field in ('CAP_PRICED','CAP_NOT','CAP_ARG'):
                new=new.replace('re.search('+field+',','re.search(KM_'+field+' if interview else '+field+',')
        first,body=new.split('\n',1)
        replace(left,first[:-2]+', '+arg+'):\n'+body)
        replace(right,code(right).splitlines(True)[0]+'        return Cairn.'+key+'('+', '.join(args+[passed])+')\n')
    for i,j,text in sorted(changes,reverse=True):
        source=source[:i]+text+source[j:]
    return source


def consolidate(source):
    source=apply(source,extra=True)
    # The only caller already tests for nested mappings. Flatten each once.
    prefix='def _flat_block(node):\n'
    guard='    if not any((isinstance(v, dict) for v in node.values())):\n        return node\n'
    assert source.count('_flat_block(')==2 and source.count(prefix+guard)==1
    assert '_flat_block(v) if isinstance(v, dict) and any((isinstance(x, dict) for x in v.values()))' in source
    source=source.replace(prefix+guard,prefix)
    # Bound the nested enum walk by depth and remove its recursive closure.
    start=source.index('    def labels(self):')
    end=source.index('        return found\n',start)
    source=source[:start]+'''    def labels(self):
        found=set()
        pending=[(s,0) for s in self.schemas.values()]
        while pending:
            schema,depth=pending.pop()
            if isinstance(schema,dict):
                found.update(x.strip().lower() for x in schema.get('enum') or () if isinstance(x,str))
                if depth<6:
                    pending.extend((v,depth+1) for v in schema.values() if isinstance(v,dict))
'''+source[end:]
    # Short-circuit at the first matching mark without building a second set.
    start=source.index('        known = set()\n',source.index('    def names_code('))
    end=source.index('        return bool(said & known)\n',start)+len('        return bool(said & known)\n')
    return source[:start]+'''        return any(not said.isdisjoint(mark.get(k) or ()) for mark in self.fit_index()['marks'].values() for k in ('codes','works'))
'''+source[end:]
