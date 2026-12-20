class Node:
    def __init__(self, symbol, children=None, token=None, prod=None):
        self.symbol = symbol
        self.children = children if children is not None else []
        self.token = token
        self.prod = prod

    @property
    def is_terminal(self):
        return self.token is not None

    def label(self):
        if not self.is_terminal:
            return self.symbol
        if self.symbol in ("id", "int_const", "float_const"):
            return f"{self.symbol} ({self.token.lexeme})"
        return f"'{self.symbol}'"


def format_tree(root):
    lines = [root.label()]

    def draw_children(node, prefix):
        if not node.is_terminal and not node.children:
            lines.append(prefix + "└── ε")
        for i, child in enumerate(node.children):
            is_last = i == len(node.children) - 1
            lines.append(prefix + ("└── " if is_last else "├── ") + child.label())
            draw_children(child, prefix + ("    " if is_last else "│   "))

    draw_children(root, "")
    return "\n".join(lines)


def input_preview(tokens, pos):
    text = " ".join(t.lexeme for t in tokens[pos : pos + 6])
    if len(tokens) - pos > 6:
        text += " ..."
    return text


def format_trace(title, stack_header, stack_width, rule_width, rows):
    lines = [
        title,
        "",
        f"{'STEP':>4}  {stack_header:<{stack_width}}  {'INPUT':<32}  ACTION",
        "-" * rule_width,
    ]
    for n, (stack_text, input_text, action) in enumerate(rows, 1):
        if len(stack_text) > stack_width:
            stack_text = "..." + stack_text[-(stack_width - 3) :]
        lines.append(f"{n:>4}  {stack_text:<{stack_width}}  {input_text:<32}  {action}")
    return "\n".join(lines)


class ParseError(Exception):
    def __init__(self, token, expected, method):
        self.token = token
        self.expected = sorted(set(expected))
        self.method = method
        found = "end of input" if token.type == "$" else f"'{token.lexeme}'"
        options = ", ".join(f"'{e}'" for e in self.expected[:12])
        super().__init__(
            f"[SYNTAX ERROR] ({method}) line {token.line}, col {token.col}: "
            f"unexpected {found}; expected one of: {options}"
        )
