"""Character scanner: longest-match operators, comments, numeric candidates."""
import math
import re
from .model import Token, Diagnostic
KEYWORDS = {'int','float','for','main','return'}
ARITHMETIC = {'+','-','*','/','%'}
RELATIONAL = {'<','>','<=','>=','==','!='}
DELIMITERS = {'(',')','{','}',';'}
INCREMENTS = {'++','--'}
INTEGER = re.compile(r'[0-9]+\Z')
FLOAT = re.compile(r'(?:(?:[0-9]+\.[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?|[0-9]+[eE][+-]?[0-9]+)\Z')
def letter(c): return c.isascii() and (c.isalpha() or c == '_')
def digit(c): return c.isascii() and c.isdigit()

def scan(source):
    tokens, diagnostics, identifiers = [], [], {}
    i, line, col = 0, 1, 1
    n = len(source)
    def advance():
        nonlocal i, line, col
        c = source[i]
        i += 1
        if c == '\n':
            line, col = line+1, 1
        else:
            col += 1
        return c
    while i < n:
        c = source[i]
        if c.isspace():
            advance(); continue
        start, sl, sc = i, line, col
        if source.startswith('//', i):
            while i < n and source[i] != '\n': advance()
            continue
        if source.startswith('/*', i):
            advance(); advance()
            while i < n and not source.startswith('*/', i): advance()
            if i == n:
                diagnostics.append(Diagnostic('lexical','UNTERMINATED_COMMENT','/*',sl,sc,'Block comment is not closed.'))
            else: advance(); advance()
            continue
        typ = None
        if letter(c):
            advance()
            while i < n and (letter(source[i]) or digit(source[i])): advance()
            typ = 'KEYWORD' if source[start:i] in KEYWORDS else 'ID'
        elif digit(c) or (c == '.' and i+1 < n and digit(source[i+1])):
            advance()
            while i < n:
                ch = source[i]
                if letter(ch) or digit(ch) or ch == '.' or (ch in '+-' and source[i-1] in 'eE'):
                    advance()
                else: break
            lex = source[start:i]
            if INTEGER.fullmatch(lex) and len(lex) <= 100:
                typ = 'INT_LIT'
            elif FLOAT.fullmatch(lex) and len(lex) <= 100 and math.isfinite(float(lex)):
                typ = 'FLOAT_LIT'
            else:
                diagnostics.append(Diagnostic('lexical','MALFORMED_CONSTANT',lex,sl,sc,'Invalid or out-of-range numeric constant (maximum 100 characters; floats must be finite).'))
        else:
            pair = source[i:i+2]
            if pair in RELATIONAL | INCREMENTS:
                advance(); advance()
                typ = 'RELATIONAL' if pair in RELATIONAL else 'UPDATE'
            else:
                advance()
                if c in ARITHMETIC: typ = 'ARITHMETIC'
                elif c in RELATIONAL: typ = 'RELATIONAL'
                elif c in DELIMITERS: typ = 'DELIMITER'
                elif c == '=': typ = 'ASSIGNMENT'
                else: diagnostics.append(Diagnostic('lexical','INVALID_CHARACTER',c,sl,sc,f'Character {c!r} is not supported.'))
        if typ:
            lex = source[start:i]
            tokens.append(Token(typ,lex,sl,sc))
            if typ == 'ID':
                entry = identifiers.setdefault(lex, {'name':lex,'first_line':sl,'first_column':sc,'occurrences':0})
                entry['occurrences'] += 1
    tokens.append(Token('EOF','<EOF>',line,col))
    return tokens, list(identifiers.values()), diagnostics
