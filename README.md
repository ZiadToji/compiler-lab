# Compiler Lab

CCS3202 Systems Programming - Assignment 12

Student: Ziad Amr Gamal

A Python simulator for a small subset of C. It implements scanning, parsing with
left-most derivation, semantic analysis, three-address code generation, and constant
folding/propagation. The graphical interface runs in a local web browser.

## Run

Use Python 3.10 or later. No third-party packages are required.

From the repository root:

```bash
python -m compilerlab.webapp
```

Open http://127.0.0.1:8765 if the browser does not open automatically.
On Windows, double-click `run_gui.bat` or replace `python` with `py`.
On macOS/Linux, `./run_gui.sh` uses python3.

Choose an example, type code, or load a C source file, then click **Analyze program**.
The result tabs show the tokens, symbol table, derivation, parse tree, diagnostics,
original and optimized three-address code, and grammar. Stop the server using Ctrl+C.

## Command-line use

```bash
python -m compilerlab tests/inputs/V01_for_main.c
python -m compilerlab --grammar
```

## Tests

```bash
python tests/run_tests.py
python tests/test_api.py
```

The first command generates complete per-test outputs in `tests/outputs/` and
a summary CSV. These generated outputs are not checked into the repository.
The second command checks the local GUI assets and analysis API.

## Files

- `compilerlab/`: compiler implementation and GUI.
- `tests/`: example programs, expected outcomes, and test runners.
- `Project_Report.pdf`: grammar, design, implementation, test results, and limitations.

The simulator supports integer/float declarations, arithmetic, assignment, nested
blocks, and braced for loops. It implements a defined subset rather than a complete C compiler.
