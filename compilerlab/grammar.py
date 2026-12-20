"""Single source of truth: ordered CFG alternatives and production IDs."""
EPS = ()
RULES = {
    'Program': [('Main', 'EOF'), ('StmtList', 'EOF')],
    'Main': [('int', 'main', '(', ')', '{', 'StmtList', 'ReturnOpt', '}')],
    'ReturnOpt': [('return', 'Expr', ';'), EPS],
    'StmtList': [('Stmt', 'StmtList'), EPS],
    'Stmt': [('Decl', ';'), ('Update', ';'), ('For',), ('Block',)],
    'Block': [('{', 'StmtList', '}')],
    'Decl': [('Type', 'ID', 'InitOpt')],
    'Type': [('int',), ('float',)],
    'InitOpt': [('=', 'Expr'), EPS],
    'Update': [('ID', 'UpdateTail')],
    'UpdateTail': [('=', 'Expr'), ('++',), ('--',)],
    'For': [('for', '(', 'ForInit', ';', 'Condition', ';', 'Update', ')', 'Block')],
    'ForInit': [('Decl',), ('Assign',)],
    'Assign': [('ID', '=', 'Expr')],
    'Condition': [('Expr', 'RelOpt')],
    'RelOpt': [('RelOp', 'Expr'), EPS],
    'RelOp': [('<',), ('<=',), ('>',), ('>=',), ('==',), ('!=',)],
    'Expr': [('Term', 'ExprTail')],
    'ExprTail': [('+', 'Term', 'ExprTail'), ('-', 'Term', 'ExprTail'), EPS],
    'Term': [('Unary', 'TermTail')],
    'TermTail': [('*', 'Unary', 'TermTail'), ('/', 'Unary', 'TermTail'), ('%', 'Unary', 'TermTail'), EPS],
    'Unary': [('+', 'Unary'), ('-', 'Unary'), ('Primary',)],
    'Primary': [('ID',), ('INT_LIT',), ('FLOAT_LIT',), ('(', 'Expr', ')')],
}
START = 'Program'
IDS = {(lhs, rhs): i for i, (lhs, rhs) in enumerate(
    ((lhs, rhs) for lhs, alts in RULES.items() for rhs in alts), 1)}

def production(lhs, rhs):
    return f"P{IDS[lhs, rhs]:02d}  {lhs} -> {' '.join(rhs) or 'epsilon'}"

def grammar_text():
    return 'Start symbol: Program\nTerminals: keywords/operators/delimiters, ID, INT_LIT, FLOAT_LIT, EOF\n' + '\n'.join(production(a,b) for a,b in IDS)

def first_sequence(seq, first):
    result = set()
    for s in seq:
        f = first[s] if s in RULES else {s}
        result |= f - {None}
        if None not in f:
            return result
    result.add(None)
    return result

def predictive_sets():
    first = {n: set() for n in RULES}
    changed = True
    while changed:
        changed = False
        for n, alts in RULES.items():
            for alt in alts:
                before = len(first[n])
                first[n] |= first_sequence(alt, first)
                changed |= len(first[n]) != before
    follow = {n: set() for n in RULES}
    follow[START].add('$')
    changed = True
    while changed:
        changed = False
        for n, alts in RULES.items():
            for alt in alts:
                for i, s in enumerate(alt):
                    if s not in RULES:
                        continue
                    fs = first_sequence(alt[i+1:], first)
                    before = len(follow[s])
                    follow[s] |= fs - {None}
                    if None in fs:
                        follow[s] |= follow[n]
                    changed |= len(follow[s]) != before
    select = {}
    for n, alts in RULES.items():
        for alt in alts:
            fs = first_sequence(alt, first)
            for t in (fs - {None}) | (follow[n] if None in fs else set()):
                select.setdefault((n, t), []).append(alt)
    return first, follow, select

FIRST, FOLLOW, SELECT = predictive_sets()
assert [(key, len(alts)) for key, alts in SELECT.items() if len(alts)>1] == [(('Program', 'int'), 2)]
