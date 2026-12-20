"""Run phases in order; failed stages prevent downstream execution."""
from dataclasses import asdict
from .model import Result, Diagnostic
from .scanner import scan
from .parser import parse, tree_text, build_ast
from .semantic import Analyzer
from .ir import Generator, optimize, render_code
MAX_SOURCE = 32000
MAX_TOKENS = 800

def analyze(source, filename='<editor>', *, include_ir=False):
    r = Result(source,filename)
    if len(source)>MAX_SOURCE:
        r.lexical = [Diagnostic('lexical','INPUT_LIMIT','source',1,1,f'Maximum {MAX_SOURCE} characters.')]
        r.status['lexical']='FAIL'
        return (r,[],[]) if include_ir else r
    r.tokens,r.identifiers,r.lexical = scan(source)
    if len(r.tokens)>MAX_TOKENS:
        t=r.tokens[MAX_TOKENS-1]
        r.lexical.append(Diagnostic('lexical','INPUT_LIMIT',t.lexeme,t.line,t.column,f'Maximum {MAX_TOKENS} tokens including EOF.'))
    r.status['lexical']='FAIL' if r.lexical else 'PASS'
    if not r.lexical:
        root,r.derivation,r.syntax=parse(r.tokens)
        r.status['syntax']='FAIL' if r.syntax else 'PASS'
        if not r.syntax:
            try:
                r.tree=tree_text(root)
                ast=build_ast(root)
                r.symbols,r.semantic=Analyzer().analyze(ast)
            except RecursionError:
                r.semantic.append(Diagnostic('semantic','NESTING_LIMIT','program',1,1,'Program is too deeply nested for this simulator.'))
            r.status['semantic']='FAIL' if r.semantic else 'PASS'
            if not r.semantic:
                before=Generator().generate(ast)
                after,r.optimizations=optimize(before)
                r.tac,r.optimized=render_code(before),render_code(after)
                r.status['tac']=r.status['optimization']='PASS'
                return (r,before,after) if include_ir else r
    return (r,[],[]) if include_ir else r

def result_dict(r):
    d=asdict(r)
    d['accepted']=r.accepted
    return d

def format_result(r):
    lines=[f'INPUT: {r.filename}', 'PHASE STATUS: '+', '.join(f'{k}={v}' for k,v in r.status.items()),
           'RESULT: '+('ACCEPTED' if r.accepted else 'REJECTED'),'','SOURCE',r.source,
           'TOKENS',f'{"TYPE":<15} {"LEXEME":<25} POSITION']
    lines.extend(f'{t.type:<15} {t.lexeme:<25} {t.line}:{t.column}' for t in r.tokens)
    lines += ['', 'SCANNER IDENTIFIER INVENTORY', 'NAME | FIRST OCCURRENCE | COUNT']
    lines.extend(f"{x['name']} | {x['first_line']}:{x['first_column']} | {x['occurrences']}" for x in r.identifiers)
    lines += ['', 'DECLARATION SYMBOL TABLE', 'NAME | TYPE | SCOPE | STORAGE | DECLARED AT']
    lines.extend(f'{s.name} | {s.declared_type} | {s.scope} | {s.storage} | {s.line}:{s.column}' for s in r.symbols)
    for phase in ('lexical','syntax','semantic'):
        lines += ['',phase.upper()+' DIAGNOSTICS ('+r.status[phase]+')']
        lines.extend([f'{x.category} | {x.subject} | {x.line}:{x.column} | {x.message}' for x in getattr(r,phase)] or (['None'] if r.status[phase]=='PASS' else ['Not available']))
        if phase=='syntax':
            lines+=['','LEFT-MOST DERIVATION (partial on syntax error)']
            lines.extend(f"{d['step']:03d} | {d['production']}\n    {d['form']}" for d in r.derivation)
            lines += ['', 'PARSE TREE',r.tree or 'Not available']
    lines += ['', 'THREE-ADDRESS CODE (BEFORE)',*(r.tac or ['No instructions / not run']),
              '', 'THREE-ADDRESS CODE (AFTER)',*(r.optimized or ['No instructions / not run']),
              '', 'OPTIMIZATION TRACE']
    lines.extend(f"{x['instruction']:03d} | {x['technique']} | {x['before']} -> {x['after']}" for x in r.optimizations)
    if not r.optimizations: lines.append('No transformations / not run')
    return '\n'.join(lines)+'\n'
