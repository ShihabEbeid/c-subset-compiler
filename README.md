# C-Subset Compiler Simulator (CCS3202, 12th Assignment)

This is the front end of a compiler for a small part of C. It takes a program through lexical,
syntax and semantic analysis, then translates valid programs into Three-Address Code and
optimizes them. The parser is written **four different ways** (LMD, RMD, LL(1) and SLR(1)), one
per team member, and all four agree on every test. You can use it from the command line or from a
desktop window.

It is written in Python 3.14 using only the standard library.

## Team
Each of us wrote one parsing method and one other part of the compiler.

| Member (ID) | Parsing method | Parser files | Other parts |
|---|---|---|---|
| Shihab Mohamed (241005526) | Left-Most Derivation (LMD), the baseline | `derivations.py` (LMD), `parse_tree.py` | `lexer.py`, `optimizer.py` (bonus) |
| Amro Adel (241004421) | Right-Most Derivation (RMD) | `derivations.py` (RMD) | `ast_builder.py`, `semantic.py` |
| Ahmed Haitham (232004198) | LL(1) predictive parser | `grammar.py`, `ll_parser.py` | `pipeline.py` |
| Nasreldien Suhaib (241014064) | LR parser, SLR(1) variant | `lr_parser.py` | `tac.py` (bonus) |

`gui.py`, `main.py` and `run_tests.py` were written by all four of us together.

The compiler itself lives in `compiler/`. The full write-up is in `docs/REPORT.md`.

## Phases
| Phase | File |
|---|---|
| 1. Lexical analysis: tokens, symbol table, lexical errors | `compiler/lexer.py` |
| 2. Syntax analysis: LMD, RMD, LL(1) and SLR(1) | the parser files in the table above |
| 3. Semantic analysis: undeclared and redeclared variables, type mismatches, `%` on a float | `compiler/semantic.py` |
| Bonus 4: Three-Address Code | `compiler/tac.py` |
| Bonus 5: constant folding, constant propagation and dead-code elimination | `compiler/optimizer.py` |

Both grammars are defined in `compiler/grammar.py`.

## What the language supports
* `int` and `float` declarations, with an optional starting value and lists such as `int a, b = 2;`
* Assignments: `x = expr;`, `x++;` and `x--;`
* The operators `+ - * / %` and parentheses
* The C `for` loop, for example `for (int i = 0; i < n; i++) { ... }`. The first part can also be
  `i = 0`, and the last part can be `i = i + 1`, `i++` or `i--`.
* `//` comments

## How to run it
You need [uv](https://docs.astral.sh/uv/). Run every command from the project folder.

Set up the environment (only needed once):
```sh
uv sync
```

Open the desktop window:
```sh
uv run gui.py
```

Compile a file with all four parsers:
```sh
uv run main.py tests/valid1_for_loop.c
```

Compile with only one parser (`lmd`, `rmd`, `ll` or `lr`):
```sh
uv run main.py tests/valid1_for_loop.c -m ll
```

Print both grammars and all the parsing tables:
```sh
uv run main.py --grammar
```

Run all 12 tests and save their output to `tests/outputs/`:
```sh
uv run run_tests.py
```

## The desktop window
Pick a test program on the left, or open or type your own, then press **Compile** (or F5). Badges
along the top show which phases passed, and any line with an error is highlighted in the editor.
The tabs show tokens, the symbol table, each parser's trace, the parse tree, errors, the 3AC
before and after optimization, and the grammar tables. **Save output** writes the same report the
command line prints.

## Folders
* `compiler/`: the compiler
* `tests/`: test programs, with their saved results in `tests/outputs/`
* `docs/`: the report, plus the grammars and parsing tables in `grammar_and_tables.txt`
