from functools import cache

from .grammar import G, EPS
from .parse_tree import Node, ParseError, input_preview, format_trace


class SLR:
    def __init__(self, g=G):
        self.g = g
        self.prods = [("S'", (g.start,))] + g.productions
        self.follow = g.follow()
        self.states = []
        self.trans = {}
        self.build_states()
        self.build_table()

    def closure(self, items):
        result = set(items)
        changed = True
        while changed:
            changed = False
            for prod, dot in list(result):
                rhs = self.prods[prod][1]
                if dot < len(rhs) and self.g.is_nt(rhs[dot]):
                    for q in self.g.by_lhs[rhs[dot]]:
                        item = (q + 1, 0)
                        if item not in result:
                            result.add(item)
                            changed = True
        return frozenset(result)

    def build_states(self):
        self.states = [self.closure({(0, 0)})]
        k = 0
        while k < len(self.states):
            next_symbols = []
            for prod, dot in sorted(self.states[k]):
                rhs = self.prods[prod][1]
                if dot < len(rhs) and rhs[dot] not in next_symbols:
                    next_symbols.append(rhs[dot])
            for symbol in next_symbols:
                moved = set()
                for prod, dot in self.states[k]:
                    rhs = self.prods[prod][1]
                    if dot < len(rhs) and rhs[dot] == symbol:
                        moved.add((prod, dot + 1))
                new_state = self.closure(moved)
                if new_state not in self.states:
                    self.states.append(new_state)
                self.trans[(k, symbol)] = self.states.index(new_state)
            k += 1

    def set_action(self, state, terminal, action):
        if self.action[state].get(terminal, action) != action:
            raise ValueError(f"grammar is not SLR(1): conflict in state {state} on '{terminal}'")
        self.action[state][terminal] = action

    def build_table(self):
        self.action = [{} for _ in self.states]
        self.goto = [{} for _ in self.states]
        for state, items in enumerate(self.states):
            for prod, dot in items:
                lhs, rhs = self.prods[prod]
                if dot < len(rhs):
                    symbol = rhs[dot]
                    if self.g.is_nt(symbol):
                        self.goto[state][symbol] = self.trans[(state, symbol)]
                    else:
                        self.set_action(state, symbol, f"s{self.trans[(state, symbol)]}")
                elif prod == 0:
                    self.set_action(state, "$", "acc")
                else:
                    for terminal in self.follow[lhs]:
                        self.set_action(state, terminal, f"r{prod}")

    def prod_str(self, prod):
        lhs, rhs = self.prods[prod]
        body = " ".join(rhs) if rhs else EPS
        return f"{lhs} -> {body}"

    def format_items(self):
        lines = [
            f"SLR(1) ITEM SETS: {len(self.states)} states",
            "Production numbers used in the items and in rK (augmented grammar):",
        ]
        for i in range(len(self.prods)):
            lines.append(f"  ({i}) {self.prod_str(i)}")
        for state, items in enumerate(self.states):
            lines.append(f"\nI{state}:")
            for prod, dot in sorted(items):
                lhs, rhs = self.prods[prod]
                body = list(rhs)
                body.insert(dot, "•")
                lines.append(f"    {lhs} -> {' '.join(body)}")
        return "\n".join(lines)

    def format_table(self):
        terminals = self.g.terminals
        nonterminals = self.g.nonterminals
        t_width = {t: max(5, len(t) + 2) for t in terminals}
        n_width = {n: len(n) + 2 for n in nonterminals}
        header = (
            f"{'STATE':>5} |"
            + "".join(f"{t:>{t_width[t]}}" for t in terminals)
            + " |"
            + "".join(f"{n:>{n_width[n]}}" for n in nonterminals)
        )
        lines = [
            "SLR(1) PARSING TABLE  (sN = shift, go to state N;  rK = reduce by production K;  acc = accept)",
            "",
            header,
            "-" * len(header),
        ]
        for s in range(len(self.states)):
            actions = "".join(f"{self.action[s].get(t, ''):>{t_width[t]}}" for t in terminals)
            gotos = "".join(f"{self.goto[s].get(n, ''):>{n_width[n]}}" for n in nonterminals)
            lines.append(f"{s:>5} |" + actions + " |" + gotos)
        return "\n".join(lines)


@cache
def get_slr():
    return SLR()


def run_lr(tokens):
    table = get_slr()
    states = [0]
    nodes = []
    pos = 0
    rows = []

    while True:
        state = states[-1]
        current = tokens[pos]
        stack_text = "0 " + " ".join(f"{node.symbol} {s}" for node, s in zip(nodes, states[1:]))
        input_text = input_preview(tokens, pos)

        action = table.action[state].get(current.type)
        if action is None:
            raise ParseError(current, table.action[state].keys(), "SLR(1)")

        if action == "acc":
            rows.append((stack_text, input_text, "ACCEPT"))
            break

        if action[0] == "s":
            rows.append((stack_text, input_text, f"shift '{current.lexeme}', go to {action[1:]}"))
            nodes.append(Node(current.type, token=current))
            states.append(int(action[1:]))
            pos += 1
        else:
            prod = int(action[1:])
            lhs, rhs = table.prods[prod]
            rows.append((stack_text, input_text, f"reduce {table.prod_str(prod)}"))
            count = len(rhs)
            children = nodes[len(nodes) - count :]
            del nodes[len(nodes) - count :]
            del states[len(states) - count :]
            nodes.append(Node(lhs, children, prod=prod - 1))
            states.append(table.goto[states[-1]][lhs])

    trace = format_trace(
        "LR PARSE TRACE (variant SLR(1), grammar G)", "STACK (symbol state ...)", 50, 125, rows
    )
    return nodes[0], trace
