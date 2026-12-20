EPS = "ε"

G_TEXT = """
Program     -> StmtList
StmtList    -> StmtList Stmt | ε
Stmt        -> Decl ; | Assign ; | ForStmt
Decl        -> Type DeclList
Type        -> int | float
DeclList    -> DeclList , Declarator | Declarator
Declarator  -> id | id = Expr
Assign      -> id = Expr | id ++ | id --
ForStmt     -> for ( ForInit ; Cond ; Assign ) { StmtList }
ForInit     -> Decl | Assign
Cond        -> Expr RelOp Expr
RelOp       -> < | > | <= | >= | == | !=
Expr        -> Expr + Term | Expr - Term | Term
Term        -> Term * Factor | Term / Factor | Term % Factor | Factor
Factor      -> ( Expr ) | id | int_const | float_const
"""

G_LL_TEXT = """
Program      -> StmtList
StmtList     -> Stmt StmtList | ε
Stmt         -> Decl ; | Assign ; | ForStmt
Decl         -> Type DeclList
Type         -> int | float
DeclList     -> Declarator DeclListTail
DeclListTail -> , Declarator DeclListTail | ε
Declarator   -> id DeclInit
DeclInit     -> = Expr | ε
Assign       -> id AssignTail
AssignTail   -> = Expr | ++ | --
ForStmt      -> for ( ForInit ; Cond ; Assign ) { StmtList }
ForInit      -> Decl | Assign
Cond         -> Expr RelOp Expr
RelOp        -> < | > | <= | >= | == | !=
Expr         -> Term ExprTail
ExprTail     -> + Term ExprTail | - Term ExprTail | ε
Term         -> Factor TermTail
TermTail     -> * Factor TermTail | / Factor TermTail | % Factor TermTail | ε
Factor       -> ( Expr ) | id | int_const | float_const
"""

GRAMMAR_CHANGES = """\
Changes made to obtain G_LL from G (needed only by the LL(1) parser):
 1. Left recursion removed (A -> A a | b  ==>  A -> b A',  A' -> a A' | ε):
      StmtList, DeclList (-> DeclListTail), Expr (-> ExprTail), Term (-> TermTail)
 2. Left factoring (common prefixes pulled out):
      Declarator -> id | id = Expr        ==>  Declarator -> id DeclInit,  DeclInit -> = Expr | ε
      Assign -> id = Expr | id ++ | id --  ==>  Assign -> id AssignTail,  AssignTail -> = Expr | ++ | --
 The resulting grammar has no LL(1) conflicts (every table cell has at most one production).
"""


class Grammar:
    def __init__(self, text, start="Program"):
        self.start = start
        self.productions = []
        self.by_lhs = {}
        for line in text.strip().splitlines():
            left, right = line.split("->")
            left = left.strip()
            for alternative in right.strip().split(" | "):
                symbols = tuple(s for s in alternative.split() if s != EPS)
                self.by_lhs.setdefault(left, []).append(len(self.productions))
                self.productions.append((left, symbols))
        self.nonterminals = list(self.by_lhs)
        self.terminals = []
        for _, right in self.productions:
            for symbol in right:
                if symbol not in self.by_lhs and symbol not in self.terminals:
                    self.terminals.append(symbol)
        self.terminals.append("$")
        self._first = None
        self._follow = None

    def is_nt(self, symbol):
        return symbol in self.by_lhs

    def prod_str(self, index):
        left, right = self.productions[index]
        body = " ".join(right) if right else EPS
        return f"{left} -> {body}"

    def first(self):
        if self._first is not None:
            return self._first
        first = {nt: set() for nt in self.nonterminals}
        changed = True
        while changed:
            changed = False
            for left, right in self.productions:
                new = self.first_of_seq(right, first)
                if not new <= first[left]:
                    first[left] |= new
                    changed = True
        self._first = first
        return first

    def first_of_seq(self, sequence, first=None):
        if first is None:
            first = self.first()
        result = set()
        for symbol in sequence:
            if not self.is_nt(symbol):
                result.add(symbol)
                return result
            result |= first[symbol] - {EPS}
            if EPS not in first[symbol]:
                return result
        result.add(EPS)
        return result

    def follow(self):
        if self._follow is not None:
            return self._follow
        first = self.first()
        follow = {nt: set() for nt in self.nonterminals}
        follow[self.start].add("$")
        changed = True
        while changed:
            changed = False
            for left, right in self.productions:
                for i, symbol in enumerate(right):
                    if not self.is_nt(symbol):
                        continue
                    rest = self.first_of_seq(right[i + 1 :], first)
                    to_add = rest - {EPS}
                    if EPS in rest:
                        to_add |= follow[left]
                    if not to_add <= follow[symbol]:
                        follow[symbol] |= to_add
                        changed = True
        self._follow = follow
        return follow

    def format(self):
        lines = []
        for i in range(len(self.productions)):
            number = f"({i})"
            lines.append(f"{number:>6} {self.prod_str(i)}")
        return "\n".join(lines)

    def format_first_follow(self):
        width = max(len(nt) for nt in self.nonterminals)
        lines = []
        for title, sets in (("FIRST", self.first()), ("FOLLOW", self.follow())):
            if lines:
                lines.append("")
            lines += [f"{'NON-TERMINAL':<{width}}  {title}", "-" * 70]
            for nt in self.nonterminals:
                lines.append(f"{nt:<{width}}  {{ {', '.join(sorted(sets[nt]))} }}")
        return "\n".join(lines)


G = Grammar(G_TEXT)
G_LL = Grammar(G_LL_TEXT)
