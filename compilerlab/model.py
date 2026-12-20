"""Common token, diagnostic, tree, semantic and result records."""
from dataclasses import dataclass, field
from typing import Optional
from .grammar import RULES, production

@dataclass(frozen=True)
class Token:
    type: str
    lexeme: str
    line: int
    column: int
    @property
    def terminal(self):
        return self.type if self.type in {'ID','INT_LIT','FLOAT_LIT','EOF'} else self.lexeme

@dataclass(frozen=True)
class Diagnostic:
    phase: str
    category: str
    subject: str
    line: int
    column: int
    message: str

@dataclass
class Node:
    symbol: str
    token: Optional[Token] = None
    children: list = field(default_factory=list)
    rhs: Optional[tuple] = None
    def __getitem__(self, i):
        return self.children[i]

@dataclass
class Expr:
    token: Token
    kind: str
    left: Optional['Expr'] = None
    right: Optional['Expr'] = None
    type: Optional[str] = None
    storage: Optional[str] = None

@dataclass
class Stmt:
    kind: str
    token: Token
    name: Optional[Token] = None
    declared_type: Optional[str] = None
    expr: Optional[Expr] = None
    statements: list = field(default_factory=list)
    init: Optional['Stmt'] = None
    update: Optional['Stmt'] = None
    storage: Optional[str] = None

@dataclass
class Symbol:
    name: str
    declared_type: str
    scope: str
    storage: str
    line: int
    column: int

@dataclass
class Result:
    source: str
    filename: str
    tokens: list = field(default_factory=list)
    identifiers: list = field(default_factory=list)
    symbols: list = field(default_factory=list)
    lexical: list = field(default_factory=list)
    syntax: list = field(default_factory=list)
    semantic: list = field(default_factory=list)
    derivation: list = field(default_factory=list)
    tree: str = ''
    tac: list = field(default_factory=list)
    optimized: list = field(default_factory=list)
    optimizations: list = field(default_factory=list)
    status: dict = field(default_factory=lambda: dict(lexical='NOT RUN', syntax='NOT RUN', semantic='NOT RUN', tac='NOT RUN', optimization='NOT RUN'))
    @property
    def accepted(self):
        return self.status['semantic'] == 'PASS'
