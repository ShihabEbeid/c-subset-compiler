from .grammar import G, EPS
from .parse_tree import Node, ParseError


NULLABLE = {nt for nt in G.nonterminals if EPS in G.first()[nt]}


def build_chart(words):
    chart = [set() for _ in range(len(words) + 1)]
    chart[0] = {(prod, 0, 0) for prod in G.by_lhs[G.start]}
    for i in range(len(words) + 1):
        items = list(chart[i])
        for prod, dot, origin in items:
            lhs, rhs = G.productions[prod]
            if dot == len(rhs):
                new = [(p, d + 1, o) for p, d, o in list(chart[origin])
                       if d < len(G.productions[p][1]) and G.productions[p][1][d] == lhs]
            elif G.is_nt(rhs[dot]):
                new = [(q, 0, i) for q in G.by_lhs[rhs[dot]]]
                if rhs[dot] in NULLABLE:
                    new.append((prod, dot + 1, origin))
            else:
                if i < len(words) and rhs[dot] == words[i]:
                    chart[i + 1].add((prod, dot + 1, origin))
                continue
            for item in new:
                if item not in chart[i]:
                    chart[i].add(item)
                    items.append(item)
    return chart


def find_spans(chart):
    spans = {}
    for end, items in enumerate(chart):
        for prod, dot, origin in items:
            lhs, rhs = G.productions[prod]
            if dot == len(rhs):
                spans.setdefault((lhs, origin), set()).add(end)
    return spans


def find_error(tokens, chart):
    for i in range(len(chart)):
        if i == len(chart) - 1 or not chart[i + 1]:
            expected = set()
            for prod, dot, origin in chart[i]:
                lhs, rhs = G.productions[prod]
                if dot < len(rhs) and not G.is_nt(rhs[dot]):
                    expected.add(rhs[dot])
                if dot == len(rhs) and lhs == G.start and origin == 0:
                    expected.add("$")
            return tokens[i], expected


class Derivation:
    def __init__(self, words, spans):
        self.words = words
        self.spans = spans

    def can_derive(self, form, start, end):
        reached = {start}
        for symbol in form:
            following = set()
            for pos in reached:
                if not G.is_nt(symbol):
                    if pos < end and self.words[pos] == symbol:
                        following.add(pos + 1)
                else:
                    following |= {j for j in self.spans.get((symbol, pos), ()) if j <= end}
            if not following:
                return False
            reached = following
        return end in reached

    def run(self, leftmost):
        form = (G.start,)
        steps = []
        while True:
            positions = [k for k, s in enumerate(form) if G.is_nt(s)]
            if not positions:
                return steps
            k = positions[0] if leftmost else positions[-1]
            for prod in G.by_lhs[form[k]]:
                new_form = form[:k] + G.productions[prod][1] + form[k + 1 :]
                if leftmost:
                    ok = self.can_derive(new_form[k:], k, len(self.words))
                else:
                    tail = len(form) - k - 1
                    ok = self.can_derive(new_form[: len(new_form) - tail], 0, len(self.words) - tail)
                if ok:
                    steps.append(prod)
                    form = new_form
                    break


def find_productions(tokens, leftmost, method):
    words = tuple(t.type for t in tokens[:-1])
    chart = build_chart(words)
    spans = find_spans(chart)
    if len(words) in spans.get((G.start, 0), set()):
        return Derivation(words, spans).run(leftmost)
    bad_token, expected = find_error(tokens, chart)
    raise ParseError(bad_token, expected, method)


def build_tree(prods, leftmost, tokens):
    root = Node(G.start)
    form = [root]
    for prod in prods:
        positions = [k for k, node in enumerate(form) if G.is_nt(node.symbol)]
        k = positions[0] if leftmost else positions[-1]
        node = form[k]
        node.prod = prod
        node.children = [Node(symbol) for symbol in G.productions[prod][1]]
        form = form[:k] + node.children + form[k + 1 :]
    for node, token in zip(form, tokens):
        node.token = token
    return root


def show(node):
    return node.token.lexeme if node.is_terminal else node.symbol


def sentential_forms(root, leftmost):
    form = [root]
    steps = [(None, root.symbol)]
    while True:
        positions = [k for k, node in enumerate(form) if not node.is_terminal]
        if not positions:
            break
        k = positions[0] if leftmost else positions[-1]
        node = form[k]
        form = form[:k] + node.children + form[k + 1 :]
        sentence = " ".join(show(n) for n in form) or EPS
        steps.append((node.prod, sentence))
    return steps


def format_derivation(steps, title, arrow):
    lines = [
        title,
        "=" * len(title),
        f"Grammar: G (original).  Start symbol: Program.  Total steps: {len(steps) - 1}",
        "",
        f"{'STEP':>5}  {'PRODUCTION APPLIED':<52}  SENTENTIAL FORM",
        "-" * 100,
        f"{0:>5}  {'(start)':<52}  {steps[0][1]}",
    ]
    for i, (prod, sentence) in enumerate(steps[1:], 1):
        lines.append(f"{i:>5}  {G.prod_str(prod):<52}  {arrow} {sentence}")
    return "\n".join(lines)


def run_lmd(tokens):
    prods = find_productions(tokens, True, "LMD")
    tree = build_tree(prods, True, tokens)
    steps = sentential_forms(tree, leftmost=True)
    return tree, format_derivation(steps, "LEFT-MOST DERIVATION (LMD)", "=>lm")


def run_rmd(tokens):
    prods = find_productions(tokens, False, "RMD")
    tree = build_tree(prods, False, tokens)
    steps = sentential_forms(tree, leftmost=False)
    text = format_derivation(steps, "RIGHT-MOST DERIVATION (RMD)", "=>rm")
    reductions = [G.prod_str(prod) for prod, _ in reversed(steps[1:])]
    text += "\n\nReverse of the RMD = reductions a bottom-up parser performs (handle pruning):\n"
    text += "\n".join(f"{i:>5}. reduce by  {r}" for i, r in enumerate(reductions, 1))
    return tree, text
