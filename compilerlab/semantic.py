"""Scoped symbol table, identifier resolution and static type checking."""
from .model import Symbol, Diagnostic
NUMERIC = {'int','float'}
REL = {'<','<=','>','>=','==','!='}

class Analyzer:
    def __init__(self):
        self.scopes = []
        self.scope_ids = []
        self.next_scope = 0
        self.symbols = []
        self.errors = []
    def error(self, t, category, message, subject=None):
        self.errors.append(Diagnostic('semantic',category,subject or t.lexeme,t.line,t.column,message))
    def enter(self, label):
        self.next_scope += 1
        parent = self.scope_ids[-1]+'/' if self.scope_ids else ''
        self.scope_ids.append(parent+f'{label}{self.next_scope}')
        self.scopes.append({})
    def exit(self):
        self.scopes.pop(); self.scope_ids.pop()
    def lookup(self, token):
        for scope in reversed(self.scopes):
            if token.lexeme in scope:
                return scope[token.lexeme]
        self.error(token,'UNDECLARED_VARIABLE',f"Identifier {token.lexeme!r} has not been declared in an enclosing scope.")
        return None
    def assignable(self, expected, actual, token, subject):
        if actual is not None and expected is not None and not (
            expected == actual or (expected == 'float' and actual == 'int')):
            self.error(token,'TYPE_MISMATCH',f"Cannot assign {actual} to {expected}; implicit float-to-int narrowing is disabled.",subject)
    def analyze(self, ast):
        self.enter('global')
        self.visit(ast)
        self.exit()
        return self.symbols, self.errors
    def visit(self, s):
        if s.kind in {'program','block'}:
            if s.kind == 'block': self.enter('block')
            for child in s.statements: self.visit(child)
            if s.kind == 'block': self.exit()
        elif s.kind == 'declaration':
            name = s.name.lexeme
            if name in self.scopes[-1]:
                self.error(s.name,'DUPLICATE_DECLARATION',f"{name!r} is already declared in this scope.")
            else:
                sym = Symbol(name,s.declared_type,self.scope_ids[-1],f'{name}#{len(self.symbols)+1}',s.name.line,s.name.column)
                self.symbols.append(sym)
                self.scopes[-1][name] = sym
                s.storage = sym.storage
            if s.expr:
                self.assignable(s.declared_type,self.expression(s.expr),s.name,name)
        elif s.kind == 'assignment':
            symbol = self.lookup(s.name)
            actual = self.expression(s.expr)
            if symbol:
                s.storage = symbol.storage
                s.declared_type = symbol.declared_type
                self.assignable(symbol.declared_type,actual,s.name,s.name.lexeme)
        elif s.kind == 'increment':
            symbol = self.lookup(s.name)
            if symbol:
                s.storage, s.declared_type = symbol.storage, symbol.declared_type
                if symbol.declared_type not in NUMERIC:
                    self.error(s.token,'INVALID_OPERAND','Increment/decrement requires a numeric operand.')
        elif s.kind == 'for':
            self.enter('for')
            self.visit(s.init)
            typ = self.expression(s.expr)
            if typ is not None and typ != 'bool':
                self.error(s.expr.token,'INVALID_CONDITION','The for condition must contain a relational comparison (Boolean result).')
            self.visit(s.update)
            self.visit(s.statements[0])
            self.exit()
        elif s.kind == 'return':
            self.assignable('int',self.expression(s.expr),s.token,'return')
        else:
            raise AssertionError(s.kind)
    def expression(self, e):
        if e.kind == 'literal':
            e.type = 'int' if e.token.type=='INT_LIT' else 'float'
        elif e.kind == 'identifier':
            sym = self.lookup(e.token)
            if sym: e.type, e.storage = sym.declared_type, sym.storage
        elif e.kind == 'unary':
            typ = self.expression(e.left)
            if typ is not None and typ not in NUMERIC:
                self.error(e.token,'INVALID_OPERAND','Unary arithmetic requires a numeric operand.')
            else: e.type = typ
        elif e.kind == 'binary':
            left, right = self.expression(e.left), self.expression(e.right)
            op = e.token.lexeme
            if left is None or right is None: return None
            if left not in NUMERIC or right not in NUMERIC:
                self.error(e.token,'INVALID_OPERAND','Both operands must be numeric.')
                return None
            if op == '%' and (left != 'int' or right != 'int'):
                self.error(e.token,'INVALID_OPERAND','The remainder operator (%) requires two int operands.')
                return None
            if op in {'/','%'} and e.right.kind == 'literal' and float(e.right.token.lexeme) == 0:
                self.error(e.token,'DIVISION_BY_ZERO','Literal zero is not a valid divisor.')
                return None
            e.type = 'bool' if op in REL else ('float' if 'float' in (left,right) else 'int')
        return e.type
