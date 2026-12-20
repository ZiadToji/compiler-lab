"""Grammar-driven top-down stack parser; every expansion is a real LMD step."""
from collections import deque
from .grammar import RULES, START, SELECT, production
from .model import Node, Diagnostic, Expr, Stmt

def parse(tokens):
    root = Node(START)
    stack = [root]
    # Maintain sentential form as matched terminals plus pending grammar symbols.
    matched = []
    steps = [{'step':0,'production':'Start','form':START}]
    diagnostics = []
    pos = 0
    while stack:
        node = stack.pop()
        look = tokens[min(pos,len(tokens)-1)]
        sym = node.symbol
        if sym not in RULES:
            if sym != look.terminal:
                diagnostics.append(Diagnostic('syntax','UNEXPECTED_TOKEN',look.lexeme,look.line,look.column,f"Expected {sym!r}; found {look.lexeme!r}."))
                break
            node.token = look
            matched.append(sym)
            pos += 1
            continue
        choices = SELECT.get((sym, look.terminal), [])
        if not choices:
            expected = sorted(t for n,t in SELECT if n == sym)
            diagnostics.append(Diagnostic('syntax','UNEXPECTED_TOKEN',look.lexeme,look.line,look.column,
                f"While expanding {sym}, expected one of: {', '.join(expected)}; found {look.lexeme!r}."))
            break
        if len(choices) == 2:  # only Program/int: distinguish main from declaration
            rhs = choices[0] if pos+1 < len(tokens) and tokens[pos+1].terminal == 'main' else choices[1]
        else:
            rhs = choices[0]
        node.rhs = rhs
        node.children = [Node(s) for s in rhs]
        stack.extend(reversed(node.children))
        steps.append({'step':len(steps),'production':production(sym,rhs),
                      'form':' '.join(matched + [n.symbol for n in reversed(stack)]) or 'epsilon'})
    return root, steps, diagnostics

def tree_text(root):
    out = []
    todo = [(root, 0)]
    while todo:
        node, depth = todo.pop()
        detail = f" : {node.token.lexeme!r} @{node.token.line}:{node.token.column}" if node.token else (' -> epsilon' if node.rhs == () else '')
        out.append('  '*depth + node.symbol + detail)
        todo.extend((child,depth+1) for child in reversed(node.children))
    return '\n'.join(out)

# The AST builder consumes only the concrete parse tree (no re-scanning).
def build_ast(root):
    program = root[0]
    if program.symbol == 'Main':
        stmts = statement_list(program[5])
        ret = program[6]
        if ret.children:
            stmts.append(Stmt('return',ret[0].token,expr=expr(ret[1])))
        return Stmt('block',program[4].token,statements=stmts)
    return Stmt('program',root[1].token,statements=statement_list(program))

def statement_list(node):
    stmts = []
    while node.children:
        stmts.append(statement(node[0][0]))
        node = node[1]
    return stmts

def statement(n):
    if n.symbol == 'Block':
        return Stmt('block',n[0].token,statements=statement_list(n[1]))
    if n.symbol == 'Decl':
        t, name, opt = n[0][0].token,n[1].token,n[2]
        return Stmt('declaration',t,name,t.lexeme,expr(opt[1]) if opt.children else None)
    if n.symbol == 'Update':
        name, tail = n[0].token,n[1]
        if tail[0].token.lexeme == '=':
            return Stmt('assignment',tail[0].token,name,expr=expr(tail[1]))
        return Stmt('increment',tail[0].token,name)
    if n.symbol == 'Assign':
        return Stmt('assignment',n[1].token,n[0].token,expr=expr(n[2]))
    if n.symbol == 'For':
        cond = n[4]
        condition = expr(cond[0])
        if cond[1].children:
            condition = Expr(cond[1][0][0].token,'binary',condition,expr(cond[1][1]))
        return Stmt('for',n[0].token,expr=condition,init=statement(n[2][0]),
                    update=statement(n[6]),statements=[statement(n[8])])
    raise AssertionError(n.symbol)

def expr(n):
    if n.symbol in ('Expr','Term'):
        left = expr(n[0])
        tail = n[1]
        while tail.children:
            left = Expr(tail[0].token,'binary',left,expr(tail[1]))
            tail = tail[2]
        return left
    if n.symbol == 'Unary':
        if len(n.children)==2:
            return Expr(n[0].token,'unary',expr(n[1]))
        return expr(n[0])
    if n.symbol == 'Primary':
        if len(n.children)==3: return expr(n[1])
        t = n[0].token
        return Expr(t,'identifier' if t.type=='ID' else 'literal')
    raise AssertionError(n.symbol)
