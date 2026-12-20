"""Typed three-address code, conservative local optimizer, test interpreter."""
from dataclasses import dataclass, replace
import math
from .semantic import REL

@dataclass(frozen=True)
class Operand:
    kind: str
    value: object
    type: str
    def __str__(self):
        if self.kind == 'const' and self.type == 'bool':
            return 'true' if self.value else 'false'
        return str(self.value)

@dataclass(frozen=True)
class Instruction:
    op: str
    dest: str = ''
    args: tuple = ()
    type: str = ''
    label: str = ''
    def __str__(self):
        a = tuple(map(str,self.args))
        if self.op == 'decl': return f'decl {self.type} {self.dest}'
        if self.op == 'label': return self.label+':'
        if self.op == 'jump': return 'goto '+self.label
        if self.op == 'branch_false': return f'ifFalse {a[0]} goto {self.label}'
        if self.op == 'return': return f'return {a[0]}'
        if self.op == 'copy': return f'{self.dest} = {a[0]}'
        if self.op == 'cast_float': return f'{self.dest} = (float) {a[0]}'
        if self.op in ('u+','u-'): return f'{self.dest} = {self.op[1]}{a[0]}'
        return f'{self.dest} = {a[0]} {self.op} {a[1]}'

def constant(v,t): return Operand('const',v,t)
def variable(v,t): return Operand('var',v,t)

class Generator:
    def __init__(self):
        self.code = []
        self.temp = self.labels = 0
    def emit(self, op, dest='', args=(), typ='', label=''):
        self.code.append(Instruction(op,dest,tuple(args),typ,label))
    def operation(self, op, args, typ):
        self.temp += 1
        dest = f't{self.temp}'
        self.emit(op,dest,args,typ)
        return variable(dest,typ)
    def new_label(self):
        self.labels += 1
        return f'L{self.labels}'
    def widen(self, a, typ):
        return self.operation('cast_float',[a],'float') if typ=='float' and a.type=='int' else a
    def expression(self,e):
        if e.kind == 'literal':
            return constant(int(e.token.lexeme) if e.type=='int' else float(e.token.lexeme),e.type)
        if e.kind == 'identifier': return variable(e.storage,e.type)
        left = self.expression(e.left)
        if e.kind == 'unary':
            return self.operation('u'+e.token.lexeme,[left],e.type)
        right = self.expression(e.right)
        operand_type = 'float' if 'float' in (left.type,right.type) else 'int'
        return self.operation(e.token.lexeme,[self.widen(left,operand_type),self.widen(right,operand_type)],e.type)
    def visit(self,s):
        if s.kind in ('program','block'):
            for child in s.statements: self.visit(child)
        elif s.kind in ('declaration','assignment'):
            if s.kind=='declaration': self.emit('decl',s.storage,typ=s.declared_type)
            if s.expr:
                self.emit('copy',s.storage,[self.widen(self.expression(s.expr),s.declared_type)],s.declared_type)
        elif s.kind=='increment':
            one = constant(1 if s.declared_type=='int' else 1.0,s.declared_type)
            v = self.operation('+' if s.token.lexeme=='++' else '-',[variable(s.storage,s.declared_type),one],s.declared_type)
            self.emit('copy',s.storage,[v],s.declared_type)
        elif s.kind=='for':
            self.visit(s.init)
            begin, end = self.new_label(),self.new_label()
            self.emit('label',label=begin)
            condition = self.expression(s.expr)
            self.emit('branch_false',args=[condition],label=end)
            self.visit(s.statements[0])
            self.visit(s.update)
            self.emit('jump',label=begin)
            self.emit('label',label=end)
        elif s.kind=='return':
            self.emit('return',args=[self.expression(s.expr)])
        else: raise AssertionError(s.kind)
    def generate(self,ast):
        self.visit(ast)
        return self.code

def calculate(op, values, typ):
    if op=='cast_float':
        result = float(values[0])
    elif op=='u+': result = +values[0]
    elif op=='u-': result = -values[0]
    else:
        a,b = values
        if op=='+': result=a+b
        elif op=='-': result=a-b
        elif op=='*': result=a*b
        elif op in {'/','%'} and typ=='int':
            if b==0: raise ZeroDivisionError('integer division by zero')
            q = (abs(a)//abs(b)) * (-1 if (a<0) != (b<0) else 1)
            result = q if op=='/' else a-q*b
        elif op=='/': result=a/b
        elif op=='<': result=a<b
        elif op=='<=': result=a<=b
        elif op=='>': result=a>b
        elif op=='>=': result=a>=b
        elif op=='==': result=a==b
        elif op=='!=': result=a!=b
        else: raise AssertionError(op)
    if typ=='float' and not math.isfinite(result):
        raise ArithmeticError('non-finite floating point result')
    # Avoid resource blowups and pathological output in the educational simulator.
    if typ=='int' and result.bit_length()>1024:
        raise ArithmeticError('integer computation exceeds 1024-bit simulation limit')
    return result

BARRIERS = {'label','jump','branch_false','return'}
CALCULABLE = {'+','-','*','/','%','u+','u-','cast_float'} | REL

def optimize(code):
    """Constant propagation plus folding; never cross basic-block boundaries."""
    known, output, log = {}, [], []
    for index, original in enumerate(code,1):
        if original.op=='label': known.clear()
        if original.op=='decl':
            known.pop(original.dest,None)
            output.append(original); continue
        args = tuple(known.get(a.value,a) if a.kind=='var' else a for a in original.args)
        ins = replace(original,args=args)
        if args != original.args:
            log.append({'instruction':index,'technique':'Constant propagation','before':str(original),'after':str(ins)})
        if ins.op in CALCULABLE and all(a.kind=='const' for a in args):
            try:
                value = calculate(ins.op,[a.value for a in args],ins.type)
            except (ArithmeticError,ValueError,OverflowError):
                pass  # keep potentially trapping expressions intact
            else:
                folded = Instruction('copy',ins.dest,(constant(value,ins.type),),ins.type)
                log.append({'instruction':index,'technique':'Constant folding','before':str(ins),'after':str(folded)})
                ins = folded
        if ins.dest:
            known.pop(ins.dest,None)
            if ins.op=='copy' and ins.args[0].kind=='const':
                known[ins.dest]=ins.args[0]
        output.append(ins)
        if original.op in BARRIERS:
            known.clear()
    return output,log

def render_code(code):
    return [f'{i:03d}  {ins}' for i,ins in enumerate(code,1)]

def execute(code, step_limit=10000):
    """Bounded IR interpreter for regression tests, not a general C runtime."""
    values, variables = {}, set()
    labels = {ins.label:i for i,ins in enumerate(code) if ins.op=='label'}
    pc=steps=0
    returned=None
    def read(a):
        if a.kind=='const': return a.value
        if a.value not in values: raise ValueError(f'Uninitialized storage {a.value}')
        return values[a.value]
    while pc<len(code):
        steps+=1
        if steps>step_limit: raise RuntimeError('IR execution step limit exceeded')
        ins=code[pc]; pc+=1
        if ins.op=='decl':
            variables.add(ins.dest); values.pop(ins.dest,None)
        elif ins.op=='label': pass
        elif ins.op=='jump': pc=labels[ins.label]
        elif ins.op=='branch_false':
            if not read(ins.args[0]): pc=labels[ins.label]
        elif ins.op=='return':
            returned=read(ins.args[0]); break
        elif ins.op=='copy': values[ins.dest]=read(ins.args[0])
        else: values[ins.dest]=calculate(ins.op,[read(a) for a in ins.args],ins.type)
    return {'variables':{k:values[k] for k in sorted(variables) if k in values},'return':returned}
