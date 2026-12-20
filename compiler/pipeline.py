from .lexer import tokenize, format_tokens, format_symbols
from .parse_tree import ParseError, format_tree
from .derivations import run_lmd, run_rmd
from .ll_parser import run_ll, format_table as ll_table
from .lr_parser import run_lr, get_slr
from .ast_builder import ast_from_g, ast_from_ll
from .semantic import analyze
from .tac import generate, format_code
from .optimizer import optimize
from .grammar import G, G_LL, GRAMMAR_CHANGES

METHODS = {
    "lmd": ("Left-Most Derivation (LMD)", run_lmd, ast_from_g, "G"),
    "rmd": ("Right-Most Derivation (RMD)", run_rmd, ast_from_g, "G"),
    "ll": ("LL(1) predictive parser", run_ll, ast_from_ll, "G_LL"),
    "lr": ("LR parser, variant SLR(1)", run_lr, ast_from_g, "G"),
}
ORDER = ["lmd", "rmd", "ll", "lr"]


def compile_source(source, methods=ORDER):
    sections = []

    numbered = "\n".join(f"{n:>3} | {line}" for n, line in enumerate(source.splitlines(), 1))
    sections.append(("SOURCE PROGRAM", numbered))

    tokens, symbols, lex_errors = tokenize(source)
    sections.append(("PHASE 1 - TOKENS", format_tokens(tokens)))
    sections.append(("PHASE 1 - SYMBOL TABLE", format_symbols(symbols)))
    sections.append(("PHASE 1 - LEXICAL ERRORS", "\n".join(lex_errors) or "No lexical errors."))
    if lex_errors:
        return sections, "LEXICAL ERRORS", {}

    ast = None
    verdicts = {}
    for method in methods:
        name, run, to_ast, grammar_name = METHODS[method]
        try:
            tree, trace = run(tokens)
            verdicts[method] = "ACCEPTED"
            text = f"{trace}\n\nParse tree:\n{format_tree(tree)}\n\nRESULT: syntactically correct."
            if ast is None:
                ast = to_ast(tree)
        except ParseError as error:
            verdicts[method] = "REJECTED"
            text = f"{error}\n\nRESULT: syntax error."
        sections.append((f"PHASE 2 - {name} (grammar {grammar_name})", text))

    if len(methods) > 1:
        summary = "\n".join(f"{METHODS[m][0]:<32} {verdicts[m]}" for m in methods)
        sections.append(("PHASE 2 - SUMMARY", summary))
    if ast is None:
        return sections, "SYNTAX ERROR", verdicts

    checker = analyze(ast)
    sections.append(("PHASE 3 - SYMBOL TABLE (after semantic analysis)", checker.format_table()))
    sections.append(("PHASE 3 - SEMANTIC ERRORS", checker.format_errors()))
    if checker.errors:
        return sections, "SEMANTIC ERRORS", verdicts

    code, types = generate(ast)
    optimized, log = optimize(code, types)
    sections.append(("BONUS - THREE-ADDRESS CODE", format_code(code)))
    sections.append(
        (
            "BONUS - OPTIMIZED THREE-ADDRESS CODE",
            format_code(optimized) + f"\n\n{len(code)} instructions -> {len(optimized)}",
        )
    )
    sections.append(("BONUS - OPTIMIZATIONS APPLIED", log))
    return sections, "VALID", verdicts


def to_text(sections):
    bar = "=" * 90
    return "\n".join(f"{bar}\n  {title}\n{bar}\n{body}\n" for title, body in sections)


def grammar_report():
    slr = get_slr()
    parts = [
        ("GRAMMAR G (used by LMD, RMD and SLR(1)) - start symbol Program", G.format()),
        ("GRAMMAR G_LL (used by LL(1)) - start symbol Program", G_LL.format()),
        ("CHANGES FROM G TO G_LL", GRAMMAR_CHANGES),
        ("FIRST / FOLLOW SETS OF G_LL", G_LL.format_first_follow()),
        ("LL(1) PARSING TABLE", ll_table()),
        ("FOLLOW SETS OF G (used by SLR(1) reduces)", G.format_first_follow()),
        ("SLR(1) ITEM SETS", slr.format_items()),
        ("SLR(1) ACTION / GOTO TABLE", slr.format_table()),
    ]
    return to_text(parts)
