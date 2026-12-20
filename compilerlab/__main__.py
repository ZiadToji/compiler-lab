"""CLI entry point: python -m compilerlab SOURCE.c [--json] [--output PATH]."""
import argparse
import json
from pathlib import Path
from .pipeline import analyze, result_dict, format_result
from .grammar import grammar_text

def main():
    p=argparse.ArgumentParser(description='C-subset compiler simulator')
    p.add_argument('source',nargs='?',type=Path,help='UTF-8 C-subset source file')
    p.add_argument('--json',action='store_true',help='Machine-readable phase results')
    p.add_argument('--output',type=Path,help='Write report to this path instead of stdout')
    p.add_argument('--grammar',action='store_true',help='Print the exact implemented grammar')
    a=p.parse_args()
    if a.grammar:
        report=grammar_text()+'\n'; exit_code=0
    elif a.source:
        try: source=a.source.read_text(encoding='utf-8-sig')
        except (OSError,UnicodeError) as e: p.error(str(e))
        r=analyze(source,str(a.source))
        report=json.dumps(result_dict(r),indent=2,ensure_ascii=False)+'\n' if a.json else format_result(r)
        exit_code=0 if r.accepted else 1
    else:
        p.error('Supply a source file or --grammar.')
    if a.output: a.output.write_text(report,encoding='utf-8')
    else: print(report,end='')
    return exit_code

if __name__=='__main__': raise SystemExit(main())
