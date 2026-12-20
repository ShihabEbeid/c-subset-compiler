# Compiler Design and Implementation – Front-End Compiler Simulator

**Course:** CCS3202 Systems Programming — 12th Assignment

| Name | ID | Parsing method | Parser files | Other parts |
|---|---|---|---|---|
| Shihab Mohamed | 241005526 | Left-Most Derivation (LMD) | `derivations.py` (LMD), `parse_tree.py` | `lexer.py` (tokens, symbol table), `optimizer.py` (bonus) |
| Amro Adel | 241004421 | Right-Most Derivation (RMD) | `derivations.py` (RMD) | `ast_builder.py`, `semantic.py` |
| Ahmed Haitham | 232004198 | LL(1) predictive parser | `grammar.py`, `ll_parser.py` | `pipeline.py` |
| Nasreldien Suhaib | 241014064 | LR parser, SLR(1) | `lr_parser.py` | `tac.py` (bonus) |

The graphical interface (`gui.py`), the command-line program (`main.py`) and the test runner
(`run_tests.py`) were written by all four of us together. The interface is described in section 10.

**Submission date:** 20 December 2026

---

## 1. Introduction
For this assignment we built the front end of a compiler for a small part of C. A program goes
through the same stages a real compiler uses: the **scanner** breaks it into tokens, the **parser**
checks that it follows the grammar, and the **semantic analyzer** checks that it makes sense
(variables declared, types compatible). For the bonus we went one step further and translate valid
programs into **Three-Address Code (3AC)**, then **optimize** that code.

There are four of us, so we wrote the parser four different ways, one each: Left-Most Derivation
(our baseline), Right-Most Derivation, an LL(1) predictive parser and an LR parser (the SLR(1)
variant). All four read the same tokens from the scanner, and on every test they agree on whether
the program is correct. That agreement was our main way of checking each other's work.

For the bonus we implemented three optimizations on the generated 3AC: constant folding, constant
propagation and dead-code elimination.

Everything is written in Python 3.14 using only the standard library, so there is nothing extra to
install. You can run the compiler from the command line, or from a desktop window that shows every
phase side by side.

## 2. The part of C we support
* The types `int` and `float`. A declaration can give a starting value and can declare several
  names at once, for example `int i, sum = 0;`
* Integer constants such as `42`, float constants such as `3.14`, and identifiers
* The operators `+ - * / %` with the usual precedence, and parentheses
* Assignment `x = expr;`, plus `x++;` and `x--;`, which we treat as `x = x + 1` and `x = x - 1`
* The required `for` loop, written the C way: `for (int i = 0; i < n; i++) { ... }`. The braces are
  required. The first part can be a declaration (`int i = 0`) or an assignment (`i = 0`), and the
  last part can be an assignment, `i++` or `i--`. A variable declared in the loop header is treated
  as global, because the language has only one scope.
* The loop condition compares two expressions with `< > <= >= == !=`
* `//` comments

## 3. Grammars
### 3.1 Grammar G (start symbol Program) — used by LMD, RMD and SLR(1)
```
   (0) Program -> StmtList
   (1) StmtList -> StmtList Stmt
   (2) StmtList -> ε
   (3) Stmt -> Decl ;
   (4) Stmt -> Assign ;
   (5) Stmt -> ForStmt
   (6) Decl -> Type DeclList
   (7) Type -> int
   (8) Type -> float
   (9) DeclList -> DeclList , Declarator
  (10) DeclList -> Declarator
  (11) Declarator -> id
  (12) Declarator -> id = Expr
  (13) Assign -> id = Expr
  (14) Assign -> id ++
  (15) Assign -> id --
  (16) ForStmt -> for ( ForInit ; Cond ; Assign ) { StmtList }
  (17) ForInit -> Decl
  (18) ForInit -> Assign
  (19) Cond -> Expr RelOp Expr
  (20) RelOp -> <
  (21) RelOp -> >
  (22) RelOp -> <=
  (23) RelOp -> >=
  (24) RelOp -> ==
  (25) RelOp -> !=
  (26) Expr -> Expr + Term
  (27) Expr -> Expr - Term
  (28) Expr -> Term
  (29) Term -> Term * Factor
  (30) Term -> Term / Factor
  (31) Term -> Term % Factor
  (32) Term -> Factor
  (33) Factor -> ( Expr )
  (34) Factor -> id
  (35) Factor -> int_const
  (36) Factor -> float_const
```
Precedence comes from the three levels: `Expr` handles `+` and `-`, `Term` handles `*`, `/` and `%`,
and `Factor` is a single value or a bracketed expression. Since `*` sits one level lower than `+`,
it always binds tighter. The left recursion in rules like `Expr -> Expr + Term` makes the operators
left-associative, so `a - b - c` means `(a - b) - c`, as in C.

### 3.2 Grammar G_LL (start symbol Program) — used by LL(1)
```
   (0) Program -> StmtList
   (1) StmtList -> Stmt StmtList
   (2) StmtList -> ε
   (3) Stmt -> Decl ;
   (4) Stmt -> Assign ;
   (5) Stmt -> ForStmt
   (6) Decl -> Type DeclList
   (7) Type -> int
   (8) Type -> float
   (9) DeclList -> Declarator DeclListTail
  (10) DeclListTail -> , Declarator DeclListTail
  (11) DeclListTail -> ε
  (12) Declarator -> id DeclInit
  (13) DeclInit -> = Expr
  (14) DeclInit -> ε
  (15) Assign -> id AssignTail
  (16) AssignTail -> = Expr
  (17) AssignTail -> ++
  (18) AssignTail -> --
  (19) ForStmt -> for ( ForInit ; Cond ; Assign ) { StmtList }
  (20) ForInit -> Decl
  (21) ForInit -> Assign
  (22) Cond -> Expr RelOp Expr
  (23) RelOp -> <
  (24) RelOp -> >
  (25) RelOp -> <=
  (26) RelOp -> >=
  (27) RelOp -> ==
  (28) RelOp -> !=
  (29) Expr -> Term ExprTail
  (30) ExprTail -> + Term ExprTail
  (31) ExprTail -> - Term ExprTail
  (32) ExprTail -> ε
  (33) Term -> Factor TermTail
  (34) TermTail -> * Factor TermTail
  (35) TermTail -> / Factor TermTail
  (36) TermTail -> % Factor TermTail
  (37) TermTail -> ε
  (38) Factor -> ( Expr )
  (39) Factor -> id
  (40) Factor -> int_const
  (41) Factor -> float_const
```
```
Changes made to obtain G_LL from G (needed only by the LL(1) parser):
 1. Left recursion removed (A -> A a | b  ==>  A -> b A',  A' -> a A' | ε):
      StmtList, DeclList (-> DeclListTail), Expr (-> ExprTail), Term (-> TermTail)
 2. Left factoring (common prefixes pulled out):
      Declarator -> id | id = Expr        ==>  Declarator -> id DeclInit,  DeclInit -> = Expr | ε
      Assign -> id = Expr | id ++ | id --  ==>  Assign -> id AssignTail,  AssignTail -> = Expr | ++ | --
 The resulting grammar has no LL(1) conflicts (every table cell has at most one production).
```
Both grammars are written once, in `compiler/grammar.py`, and the program builds all of its tables
from that text. The grammars printed above were copied from the program's own output, so the report
and the code cannot drift apart.

## 4. How the program is organised
| File | Job |
|---|---|
| `compiler/lexer.py` | scanner, tokens, symbol table, lexical errors |
| `compiler/grammar.py` | G, G_LL, FIRST and FOLLOW |
| `compiler/derivations.py` | LMD (Shihab) and RMD (Amro), built directly from the CFG G |
| `compiler/ll_parser.py` | LL(1) table and parser |
| `compiler/lr_parser.py` | SLR(1) item sets, table and parser |
| `compiler/parse_tree.py` | parse tree and syntax-error message |
| `compiler/ast_builder.py` | turns any parse tree into the same AST |
| `compiler/semantic.py` | semantic checks |
| `compiler/tac.py`, `compiler/optimizer.py` | bonus: 3AC and its optimization |
| `compiler/pipeline.py` | runs the phases in order and collects their output |
| `main.py` | command-line version |
| `gui.py` | desktop window version (section 10) |
| `run_tests.py` | runs every test program and saves the results |

Each phase only starts if the one before it succeeded. If the scanner finds a lexical error the
parsers are not run, and if every parser rejects the program there is nothing to check
semantically. For every run the program shows the source, the tokens, the symbol table, each
parser's trace, the semantic results, and the 3AC before and after optimization. The three kinds of
error are kept apart, and each message starts with `[LEXICAL ERROR]`, `[SYNTAX ERROR]` or
`[SEMANTIC ERROR]`, so you can tell at a glance which phase complained.

### 4.1 Main data structures
| Structure | File | What it holds |
|---|---|---|
| `Token` | `lexer.py` | token type, lexeme, line and column |
| `SymbolEntry` | `lexer.py` | identifier name, declared type, first position and every place it appears; the symbol table is a dictionary from name to entry |
| `Grammar` | `grammar.py` | the productions as (left side, right side) pairs, the productions of each non-terminal, the terminals, and the FIRST and FOLLOW sets |
| Derivation chart | `derivations.py` | for every input position, the productions of G that can still match the tokens read so far; from it, which non-terminal can produce which stretch of the input |
| LL(1) table | `ll_parser.py` | a dictionary M[non-terminal][terminal] giving the production to use |
| SLR(1) tables | `lr_parser.py` | the item sets (states), and the ACTION and GOTO tables built from them |
| `Node` | `parse_tree.py` | a parse-tree node: its grammar symbol, its children, and its token if it is a leaf |
| AST classes | `ast_builder.py` | `Decl`, `Assign`, `For`, `Cond`, `BinOp`, `Var` and `Num`, the same for every parser |
| Semantic table | `semantic.py` | a dictionary from name to (type, line, column), plus the list of errors found |
| 3AC instructions | `tac.py` | a list of instructions, each stored as a small list such as `["iffalse", a, "<", b, "L2"]` |

## 5. Lexical analyzer
The scanner reads the source one character at a time, from left to right. When two tokens could
start at the same place it takes the longer one, so `<=` is read as one token and not as `<`
followed by `=`.

| Kind | Tokens |
|---|---|
| keywords | `int float for` |
| identifier | `id` |
| constants | `int_const`, `float_const` |
| operators | `+ - * / % = < > <= >= == != ++ --` |
| separators | `( ) { } ; ,` |

Every token remembers its type, its text (the lexeme), and the line and column where it starts,
which is what lets later phases point at the exact spot of an error. The symbol table records each
identifier, its type (taken from the `int` or `float` in front of it), and every place it appears.

The scanner catches two kinds of lexical error: characters that are not part of the language, such
as `@` or `#`, and malformed numbers, such as `12abc` or `3.14.15`. It does not stop at the first
one. It reports all of them in one go, and then the parsers are not run.

## 6. The four parsing methods
To compare the four methods, we run all of them on the same one-line program:
`int a = 2 + 3 * 4;`. Every trace below is copied directly from the program's output.

### 6.1 Left-Most Derivation (baseline), by Shihab Mohamed
The derivation is built directly from the CFG G, with no separate parser. It starts from
`Program` and, at every step, replaces the **left-most** non-terminal with one of its productions
from G. To pick the right production, the program first fills a small chart: for every position in
the input it records which productions of G can still match the tokens read so far. A production
is chosen only if the new sentential form can still produce the whole program. Because the chart
works directly on G, the left-recursive rules such as `Expr -> Expr + Term` need no special
treatment. RMD works the same way, but always replaces the **right-most** non-terminal.
```
LEFT-MOST DERIVATION (LMD)
==========================
Grammar: G (original).  Start symbol: Program.  Total steps: 16

 STEP  PRODUCTION APPLIED                                    SENTENTIAL FORM
----------------------------------------------------------------------------------------------------
    0  (start)                                               Program
    1  Program -> StmtList                                   =>lm StmtList
    2  StmtList -> StmtList Stmt                             =>lm StmtList Stmt
    3  StmtList -> ε                                         =>lm Stmt
    4  Stmt -> Decl ;                                        =>lm Decl ;
    5  Decl -> Type DeclList                                 =>lm Type DeclList ;
    6  Type -> int                                           =>lm int DeclList ;
    7  DeclList -> Declarator                                =>lm int Declarator ;
    8  Declarator -> id = Expr                               =>lm int a = Expr ;
    9  Expr -> Expr + Term                                   =>lm int a = Expr + Term ;
   10  Expr -> Term                                          =>lm int a = Term + Term ;
   11  Term -> Factor                                        =>lm int a = Factor + Term ;
   12  Factor -> int_const                                   =>lm int a = 2 + Term ;
   13  Term -> Term * Factor                                 =>lm int a = 2 + Term * Factor ;
   14  Term -> Factor                                        =>lm int a = 2 + Factor * Factor ;
   15  Factor -> int_const                                   =>lm int a = 2 + 3 * Factor ;
   16  Factor -> int_const                                   =>lm int a = 2 + 3 * 4 ;
```
Parse tree:
```
Program
└── StmtList
    ├── StmtList
    │   └── ε
    └── Stmt
        ├── Decl
        │   ├── Type
        │   │   └── 'int'
        │   └── DeclList
        │       └── Declarator
        │           ├── id (a)
        │           ├── '='
        │           └── Expr
        │               ├── Expr
        │               │   └── Term
        │               │       └── Factor
        │               │           └── int_const (2)
        │               ├── '+'
        │               └── Term
        │                   ├── Term
        │                   │   └── Factor
        │                   │       └── int_const (3)
        │                   ├── '*'
        │                   └── Factor
        │                       └── int_const (4)
        └── ';'
```

### 6.2 Right-Most Derivation, by Amro Adel
This is also built directly from G, using the same chart as LMD, but each step replaces the
**right-most** non-terminal instead. The parse tree that comes out is the same one LMD builds. The
nice thing about the right-most derivation is what you get when you read it backwards: the exact
order of reductions a bottom-up parser makes. You can check this against the reduce steps of the
SLR(1) trace in section 6.4, and they line up one for one.
```
RIGHT-MOST DERIVATION (RMD)
===========================
Grammar: G (original).  Start symbol: Program.  Total steps: 16

 STEP  PRODUCTION APPLIED                                    SENTENTIAL FORM
----------------------------------------------------------------------------------------------------
    0  (start)                                               Program
    1  Program -> StmtList                                   =>rm StmtList
    2  StmtList -> StmtList Stmt                             =>rm StmtList Stmt
    3  Stmt -> Decl ;                                        =>rm StmtList Decl ;
    4  Decl -> Type DeclList                                 =>rm StmtList Type DeclList ;
    5  DeclList -> Declarator                                =>rm StmtList Type Declarator ;
    6  Declarator -> id = Expr                               =>rm StmtList Type a = Expr ;
    7  Expr -> Expr + Term                                   =>rm StmtList Type a = Expr + Term ;
    8  Term -> Term * Factor                                 =>rm StmtList Type a = Expr + Term * Factor ;
    9  Factor -> int_const                                   =>rm StmtList Type a = Expr + Term * 4 ;
   10  Term -> Factor                                        =>rm StmtList Type a = Expr + Factor * 4 ;
   11  Factor -> int_const                                   =>rm StmtList Type a = Expr + 3 * 4 ;
   12  Expr -> Term                                          =>rm StmtList Type a = Term + 3 * 4 ;
   13  Term -> Factor                                        =>rm StmtList Type a = Factor + 3 * 4 ;
   14  Factor -> int_const                                   =>rm StmtList Type a = 2 + 3 * 4 ;
   15  Type -> int                                           =>rm StmtList int a = 2 + 3 * 4 ;
   16  StmtList -> ε                                         =>rm int a = 2 + 3 * 4 ;

Reverse of the RMD = reductions a bottom-up parser performs (handle pruning):
    1. reduce by  StmtList -> ε
    2. reduce by  Type -> int
    3. reduce by  Factor -> int_const
    4. reduce by  Term -> Factor
    5. reduce by  Expr -> Term
    6. reduce by  Factor -> int_const
    7. reduce by  Term -> Factor
    8. reduce by  Factor -> int_const
    9. reduce by  Term -> Term * Factor
   10. reduce by  Expr -> Expr + Term
   11. reduce by  Declarator -> id = Expr
   12. reduce by  DeclList -> Declarator
   13. reduce by  Decl -> Type DeclList
   14. reduce by  Stmt -> Decl ;
   15. reduce by  StmtList -> StmtList Stmt
   16. reduce by  Program -> StmtList
```

### 6.3 LL(1) predictive parser, by Ahmed Haitham
This parser works on G_LL. The program computes the FIRST and FOLLOW sets and uses them to fill
the parsing table M[A, a]. Parsing then uses only a stack, with no recursion. The stack starts as
`$ Program`. If the top is a terminal it must match the next token, and if it is a non-terminal it
is replaced by the production found in M[top, next token]. Landing on an empty cell means a syntax
error. The table has 20 rows (non-terminals) and 27 columns (terminals and `$`), and no cell holds
more than one production, which is what makes G_LL LL(1). The full table and the FIRST/FOLLOW sets
are in `docs/grammar_and_tables.txt`.
```
LL(1) PREDICTIVE PARSE TRACE (grammar G_LL)

STEP  STACK (top at right)                              INPUT                             ACTION
------------------------------------------------------------------------------------------------------------------------
   1  $ Program                                         int a = 2 + 3 ...                 output Program -> StmtList
   2  $ StmtList                                        int a = 2 + 3 ...                 output StmtList -> Stmt StmtList
   3  $ StmtList Stmt                                   int a = 2 + 3 ...                 output Stmt -> Decl ;
   4  $ StmtList ; Decl                                 int a = 2 + 3 ...                 output Decl -> Type DeclList
   5  $ StmtList ; DeclList Type                        int a = 2 + 3 ...                 output Type -> int
   6  $ StmtList ; DeclList int                         int a = 2 + 3 ...                 match 'int'
   7  $ StmtList ; DeclList                             a = 2 + 3 * ...                   output DeclList -> Declarator DeclListTail
   8  $ StmtList ; DeclListTail Declarator              a = 2 + 3 * ...                   output Declarator -> id DeclInit
   9  $ StmtList ; DeclListTail DeclInit id             a = 2 + 3 * ...                   match 'a'
  10  $ StmtList ; DeclListTail DeclInit                = 2 + 3 * 4 ...                   output DeclInit -> = Expr
  11  $ StmtList ; DeclListTail Expr =                  = 2 + 3 * 4 ...                   match '='
  12  $ StmtList ; DeclListTail Expr                    2 + 3 * 4 ; ...                   output Expr -> Term ExprTail
  13  $ StmtList ; DeclListTail ExprTail Term           2 + 3 * 4 ; ...                   output Term -> Factor TermTail
  14  ...tList ; DeclListTail ExprTail TermTail Factor  2 + 3 * 4 ; ...                   output Factor -> int_const
  15  ...st ; DeclListTail ExprTail TermTail int_const  2 + 3 * 4 ; ...                   match '2'
  16  $ StmtList ; DeclListTail ExprTail TermTail       + 3 * 4 ; $                       output TermTail -> ε
  17  $ StmtList ; DeclListTail ExprTail                + 3 * 4 ; $                       output ExprTail -> + Term ExprTail
  18  $ StmtList ; DeclListTail ExprTail Term +         + 3 * 4 ; $                       match '+'
  19  $ StmtList ; DeclListTail ExprTail Term           3 * 4 ; $                         output Term -> Factor TermTail
  20  ...tList ; DeclListTail ExprTail TermTail Factor  3 * 4 ; $                         output Factor -> int_const
  21  ...st ; DeclListTail ExprTail TermTail int_const  3 * 4 ; $                         match '3'
  22  $ StmtList ; DeclListTail ExprTail TermTail       * 4 ; $                           output TermTail -> * Factor TermTail
  23  ...ist ; DeclListTail ExprTail TermTail Factor *  * 4 ; $                           match '*'
  24  ...tList ; DeclListTail ExprTail TermTail Factor  4 ; $                             output Factor -> int_const
  25  ...st ; DeclListTail ExprTail TermTail int_const  4 ; $                             match '4'
  26  $ StmtList ; DeclListTail ExprTail TermTail       ; $                               output TermTail -> ε
  27  $ StmtList ; DeclListTail ExprTail                ; $                               output ExprTail -> ε
  28  $ StmtList ; DeclListTail                         ; $                               output DeclListTail -> ε
  29  $ StmtList ;                                      ; $                               match ';'
  30  $ StmtList                                        $                                 output StmtList -> ε
  31  $                                                 $                                 ACCEPT
```

### 6.4 LR parser, SLR(1) variant, by Nasreldien Suhaib
This parser works on the original grammar G, with an extra start rule `S' -> Program`. An LR parser
is happy with left recursion, so no grammar changes were needed. The program builds the LR(0) item
sets with CLOSURE and GOTO, which gives 64 states. Shift entries come straight from the item sets.
A reduce by `A -> α` is only placed under the tokens in FOLLOW(A), and that rule is what makes it
**SLR(1)**. G produces no shift/reduce or reduce/reduce conflicts. While parsing, the parser keeps
a stack of states and looks up shift, reduce or accept in the ACTION table. All 64 item sets and
the full ACTION/GOTO table are in `docs/grammar_and_tables.txt`.
```
LR PARSE TRACE (variant SLR(1), grammar G)

STEP  STACK (symbol state ...)                            INPUT                             ACTION
-----------------------------------------------------------------------------------------------------------------------------
   1  0                                                   int a = 2 + 3 ...                 reduce StmtList -> ε
   2  0 StmtList 2                                        int a = 2 + 3 ...                 shift 'int', go to 8
   3  0 StmtList 2 int 8                                  a = 2 + 3 * ...                   reduce Type -> int
   4  0 StmtList 2 Type 7                                 a = 2 + 3 * ...                   shift 'a', go to 16
   5  0 StmtList 2 Type 7 id 16                           = 2 + 3 * 4 ...                   shift '=', go to 22
   6  0 StmtList 2 Type 7 id 16 = 22                      2 + 3 * 4 ; ...                   shift '2', go to 28
   7  0 StmtList 2 Type 7 id 16 = 22 int_const 28         + 3 * 4 ; $                       reduce Factor -> int_const
   8  0 StmtList 2 Type 7 id 16 = 22 Factor 25            + 3 * 4 ; $                       reduce Term -> Factor
   9  0 StmtList 2 Type 7 id 16 = 22 Term 24              + 3 * 4 ; $                       reduce Expr -> Term
  10  0 StmtList 2 Type 7 id 16 = 22 Expr 34              + 3 * 4 ; $                       shift '+', go to 35
  11  0 StmtList 2 Type 7 id 16 = 22 Expr 34 + 35         3 * 4 ; $                         shift '3', go to 28
  12  ...t 2 Type 7 id 16 = 22 Expr 34 + 35 int_const 28  * 4 ; $                           reduce Factor -> int_const
  13  ...List 2 Type 7 id 16 = 22 Expr 34 + 35 Factor 25  * 4 ; $                           reduce Term -> Factor
  14  ...mtList 2 Type 7 id 16 = 22 Expr 34 + 35 Term 42  * 4 ; $                           shift '*', go to 37
  15  ...t 2 Type 7 id 16 = 22 Expr 34 + 35 Term 42 * 37  4 ; $                             shift '4', go to 28
  16  ... 16 = 22 Expr 34 + 35 Term 42 * 37 int_const 28  ; $                               reduce Factor -> int_const
  17  ... id 16 = 22 Expr 34 + 35 Term 42 * 37 Factor 44  ; $                               reduce Term -> Term * Factor
  18  ...mtList 2 Type 7 id 16 = 22 Expr 34 + 35 Term 42  ; $                               reduce Expr -> Expr + Term
  19  0 StmtList 2 Type 7 id 16 = 22 Expr 34              ; $                               reduce Declarator -> id = Expr
  20  0 StmtList 2 Type 7 Declarator 15                   ; $                               reduce DeclList -> Declarator
  21  0 StmtList 2 Type 7 DeclList 14                     ; $                               reduce Decl -> Type DeclList
  22  0 StmtList 2 Decl 4                                 ; $                               shift ';', go to 12
  23  0 StmtList 2 Decl 4 ; 12                            $                                 reduce Stmt -> Decl ;
  24  0 StmtList 2 Stmt 3                                 $                                 reduce StmtList -> StmtList Stmt
  25  0 StmtList 2                                        $                                 reduce Program -> StmtList
  26  0 Program 1                                         $                                 ACCEPT
```

### 6.5 Syntax errors
Each method stops at the first token it cannot accept, and reports that token, where it is, and
what it was expecting there. Here is the error for a missing semicolon after `int x = 5`:
```
[SYNTAX ERROR] (LMD) line 3, col 1: unexpected 'int'; expected one of: '%', '*', '+', ',', '-', '/', ';'
```
All four methods stop at the same token, but the list of expected tokens can differ. LMD and RMD
list exactly the tokens that G allows at that point. LL(1) and SLR(1) build their list from the
FOLLOW sets used in their tables, so it can hold a few extra tokens (here LL(1) and SLR(1) also
list `)` and the comparison operators) or, when the table has already chosen a production, fewer.

## 7. Semantic analysis
Once a program is grammatically correct, the semantic analyzer walks through it in order and
checks four rules:

| Rule | Error | Meaning |
|---|---|---|
| S1 | UNDECLARED_VARIABLE | variable used or assigned without being declared |
| S2 | REDECLARATION | same name declared twice |
| S3 | TYPE_MISMATCH | float value put into an int variable (int into float is allowed) |
| S4 | INVALID_OPERAND | `%` used with a float |

The typing rule is simple: an operation on two `int`s gives an `int`, and as soon as a `float` is
involved the result is a `float`. Storing an `int` in a `float` variable is fine, but going the
other way would silently lose the fraction, so we report it. A loop condition never needs a type
check, because the grammar only lets you write `Expr RelOp Expr`, which is always a true/false test.

Unlike the parsers, the semantic analyzer does not stop at the first problem. It reports every
error it finds, each with its category, where it happened, and the statement involved:
`[SEMANTIC ERROR] TYPE_MISMATCH at line 4, col 1: float value assigned to int variable 'count'  (in: count = (rate * 2))`

## 8. Testing
We wrote 12 small test programs: three valid ones, one for the optimizer, and the rest each aimed
at a specific kind of error. Running `uv run run_tests.py` puts every test through all four parsers
and saves the complete output of each in `tests/outputs/`. The "Actual" column below is what the
program reports today.

| Test | What it checks | Expected | Actual |
|---|---|---|---|
| `lexical_err1.c` | 12abc, 3.14.15, @, # | 4 lexical errors | LEXICAL ERRORS (parser not run) |
| `opt_constants.c` | Constant expressions for the optimizer | Valid, code shrinks | VALID (LMD acc, RMD acc, LL acc, LR acc) |
| `semantic_err1_undeclared.c` | b and c never declared | UNDECLARED_VARIABLE (2) | SEMANTIC ERRORS: UNDECLARED_VARIABLE (LMD acc, RMD acc, LL acc, LR acc) |
| `semantic_err2_redeclaration.c` | int x declared twice | REDECLARATION | SEMANTIC ERRORS: REDECLARATION (LMD acc, RMD acc, LL acc, LR acc) |
| `semantic_err3_type_mismatch.c` | float into int, float % int | TYPE_MISMATCH (2), INVALID_OPERAND | SEMANTIC ERRORS: INVALID_OPERAND, TYPE_MISMATCH (LMD acc, RMD acc, LL acc, LR acc) |
| `syntax_err1_missing_semicolon.c` | Missing ; after int x = 5 | Syntax error line 3 col 1 | SYNTAX ERROR (LMD rej, RMD rej, LL rej, LR rej) |
| `syntax_err2_unmatched_paren.c` | a = (a + b * 3; | Syntax error line 3 col 15, expected ) | SYNTAX ERROR (LMD rej, RMD rej, LL rej, LR rej) |
| `syntax_err3_bad_for_header.c` | for (int i = 0, i < 10; i++) | Syntax error line 3 col 19 | SYNTAX ERROR (LMD rej, RMD rej, LL rej, LR rej) |
| `syntax_err4_missing_brace.c` | loop body never closed | Syntax error at end of input | SYNTAX ERROR (LMD rej, RMD rej, LL rej, LR rej) |
| `valid1_for_loop.c` | Declarations, precedence (sum + i * 2), for (int i = 0; i < n; i++) | Valid | VALID (LMD acc, RMD acc, LL acc, LR acc) |
| `valid2_expressions.c` | All operators + - * / %, parentheses, int/float mix | Valid | VALID (LMD acc, RMD acc, LL acc, LR acc) |
| `valid3_nested_for.c` | Nested for loops, one with i = i + 1, one with int j and j-- | Valid | VALID (LMD acc, RMD acc, LL acc, LR acc) |

All four parsers accept or reject the same programs, and every error is reported at the line and
column we expected.

## 9. Bonus phases
### 9.1 Three-Address Code
A valid program is translated into Three-Address Code, where each instruction does at most one
operation. We only need five instruction forms: `x = y`, `x = y op z`, a label `L:`, `goto L`, and
`ifFalse a relop b goto L`. Each part of a bigger expression gets its own temporary (`t1`, `t2`, and
so on). A `for` loop is laid out like this:
```
    init
L1: ifFalse cond goto L2
    body
    update
    goto L1
L2:
```

The condition is tested at the top of the loop, so if it is false from the start the body never
runs, just like in C.

### 9.2 Optimization: three techniques
1. **Constant folding:** when both operands are already known numbers, the compiler works out the
   answer itself, so `t1 = 4 * 3` becomes `t1 = 12`. Integer division truncates the way C does, and
   a division by zero is left alone instead of being folded.
2. **Constant propagation:** after `a = 4`, later uses of `a` are replaced by `4` until `a` is
   assigned again. All known values are forgotten at every label, because a loop can jump back to
   that label after the values have changed.
3. **Dead-code elimination:** a temporary that is computed but never read is deleted.

Each technique creates work for the others: propagation turns variables into numbers, folding
can then compute them, and that leaves temporaries nobody reads. So the three passes run again
and again until a full round changes nothing. Here is the result on `tests/opt_constants.c`:
```
// OPTIMIZATION TEST: constant folding, constant propagation, dead-code elimination
int a = 4;
int b = a * 3 + 2;
int c;
float f = 2;
float g = f / 4;
c = (b - 4) / a * 10;
for (a = 0; a < c; a = a + 1) {
    g = g + 1;
}
```
Before:
```
  1:     a = 4
  2:     t1 = a * 3
  3:     b = t1 + 2
  4:     f = 2
  5:     g = f / 4
  6:     t2 = b - 4
  7:     t3 = t2 / a
  8:     c = t3 * 10
  9:     a = 0
 10: L1:
 11:     ifFalse a < c goto L2
 12:     g = g + 1
 13:     a = a + 1
 14:     goto L1
 15: L2:
```
After:
```
  1:     a = 4
  2:     b = 14
  3:     f = 2.0
  4:     g = 0.5
  5:     c = 20
  6:     a = 0
  7: L1:
  8:     ifFalse a < c goto L2
  9:     g = g + 1
 10:     a = a + 1
 11:     goto L1
 12: L2:

15 instructions -> 12
```
The optimizer logs every change it makes, grouped by technique:
```
Constant folding: 7 change(s)
    f = 2   ->   f = 2.0
    t1 = 4 * 3   ->   t1 = 12
    g = 2.0 / 4   ->   g = 0.5
    b = 12 + 2   ->   b = 14
    t2 = 14 - 4   ->   t2 = 10
    t3 = 10 / 4   ->   t3 = 2
    c = 2 * 10   ->   c = 20
Constant propagation: 7 change(s)
    t1 = a * 3   ->   t1 = 4 * 3
    g = f / 4   ->   g = 2.0 / 4
    t3 = t2 / a   ->   t3 = t2 / 4
    b = t1 + 2   ->   b = 12 + 2
    t2 = b - 4   ->   t2 = 14 - 4
    t3 = t2 / 4   ->   t3 = 10 / 4
    c = t3 * 10   ->   c = 2 * 10
Dead-code elimination: 3 change(s)
    t1 = 12   ->   removed (never used)
    t2 = 10   ->   removed (never used)
    t3 = 2   ->   removed (never used)
```
**Why the program still means the same thing.** Folding computes exactly the value the program
would have computed at run time. Propagation only substitutes a value when it is certainly the
current one. The deleted temporaries were never read by anything. The loop is left untouched: `a`
changes on every pass, so its value at the top of the loop is not a constant.

Also note that `g = g + 1` inside the loop is not folded, even though `g` starts as `0.5`. That is
the label rule doing its job: when the loop jumps back to `L1`, `g` is no longer `0.5`.

## 10. Graphical interface
Besides the command line, the compiler can be run in a desktop window with `uv run gui.py`. It uses
Tkinter, which comes with Python, so it needs nothing extra. It runs the same phases as `main.py`.
It only shows the results differently:

* **Left side:** the list of test programs and a code editor with line numbers and syntax
  colouring. Clicking a test loads and compiles it right away. You can also open your own file or
  just type, then press **Compile** (or F5).
* **Toolbar:** a selector to run all four parsers or just one (LMD, RMD, LL(1) or SLR(1)), and four
  badges for Lexical, Syntax, Semantic and Bonus that turn green or red as each phase passes or fails.
* **Result tabs:** tokens, the symbol table, one trace per parser, the parse tree, errors, the 3AC
  before and after optimization side by side, the optimizer's log, and the grammars and parsing
  tables.
* **Errors in the source:** any line with a lexical, syntax or semantic error is highlighted in red
  in the editor, and the Errors tab opens automatically.
* **Status bar:** shows the same final verdict as the command line (`VALID`, `LEXICAL ERRORS`,
  `SYNTAX ERROR` or `SEMANTIC ERRORS`).
* **Save output:** writes the full report in exactly the same format as `main.py` and the files in
  `tests/outputs/`.

## 11. Conclusion and limitations
All three required phases work. The parser is written in four different ways, and all four agree
on every test. For the bonus, valid programs are translated to Three-Address Code and improved with
three optimizations that work together. Writing four parsers for the same language was the most
useful part for us: seeing LMD and RMD next to the LL(1) and SLR(1) traces made the difference
between top-down and bottom-up parsing much clearer than reading about it.

The project does have limits. The parsers stop at the first syntax error instead of recovering and
continuing. The language has no functions, arrays, `if` or `while`. And the optimizer only reasons
about straight-line code between labels, so it never carries values across a loop.
