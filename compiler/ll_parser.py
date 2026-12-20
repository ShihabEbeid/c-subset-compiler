from .grammar import G_LL, EPS
from .parse_tree import Node, ParseError, input_preview, format_trace


def build_table(g=G_LL):
    table = {nt: {} for nt in g.nonterminals}
    follow = g.follow()
    for i, (lhs, rhs) in enumerate(g.productions):
        first = g.first_of_seq(rhs)
        targets = first - {EPS}
        if EPS in first:
            targets |= follow[lhs]
        for terminal in targets:
            if terminal in table[lhs]:
                raise ValueError(f"G_LL is not LL(1): conflict at M[{lhs}, {terminal}]")
            table[lhs][terminal] = i
    return table


TABLE = build_table()


def format_table(g=G_LL):
    terminals = g.terminals
    first_col = max(len(nt) for nt in g.nonterminals) + 1
    widths = {t: max(5, len(t) + 2) for t in terminals}
    lines = [
        "LL(1) PARSING TABLE  M[non-terminal, terminal] = production number of G_LL",
        "(no cell has two productions, so G_LL is LL(1))",
        "",
        " " * first_col + "".join(f"{t:>{widths[t]}}" for t in terminals),
        "-" * (first_col + sum(widths.values())),
    ]
    for nt in g.nonterminals:
        row = "".join(f"{TABLE[nt].get(t, '.'):>{widths[t]}}" for t in terminals)
        lines.append(f"{nt:<{first_col}}" + row)
    return "\n".join(lines)


def run_ll(tokens):
    g = G_LL
    root = Node("Program")
    stack = [Node("$"), root]
    pos = 0
    rows = []

    while True:
        top = stack[-1]
        current = tokens[pos]
        stack_text = " ".join(node.symbol for node in stack)
        input_text = input_preview(tokens, pos)

        if top.symbol == "$" and current.type == "$":
            rows.append((stack_text, input_text, "ACCEPT"))
            break

        if not g.is_nt(top.symbol):
            if top.symbol != current.type:
                raise ParseError(current, [top.symbol], "LL(1)")
            rows.append((stack_text, input_text, f"match '{current.lexeme}'"))
            stack.pop()
            top.token = current
            pos += 1
            continue

        prod = TABLE[top.symbol].get(current.type)
        if prod is None:
            raise ParseError(current, TABLE[top.symbol].keys(), "LL(1)")
        rows.append((stack_text, input_text, f"output {g.prod_str(prod)}"))
        stack.pop()
        top.prod = prod
        top.children = [Node(symbol) for symbol in g.productions[prod][1]]
        stack.extend(reversed(top.children))

    trace = format_trace(
        "LL(1) PREDICTIVE PARSE TRACE (grammar G_LL)", "STACK (top at right)", 48, 120, rows
    )
    return root, trace
