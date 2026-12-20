from .ast_builder import Decl, Assign, For, Var, Num, expr_str


class Semantic:
    def __init__(self):
        self.table = {}
        self.errors = []

    def error(self, tok, category, message, where):
        text = f"[SEMANTIC ERROR] {category} at line {tok.line}, col {tok.col}: {message}  (in: {where})"
        self.errors.append((tok.line, tok.col, text))

    def check_stmts(self, stmts):
        for stmt in stmts:
            if isinstance(stmt, Decl):
                self.check_decl(stmt)
            elif isinstance(stmt, Assign):
                self.check_assign(stmt)
            elif isinstance(stmt, For):
                self.check_stmts([stmt.init])
                self.expr_type(stmt.cond.left)
                self.expr_type(stmt.cond.right)
                self.check_assign(stmt.update)
                self.check_stmts(stmt.body)

    def check_decl(self, decl):
        for tok, init in decl.items:
            name = tok.lexeme
            value_type = self.expr_type(init) if init else None
            if name in self.table:
                first_line = self.table[name][1]
                self.error(
                    tok,
                    "REDECLARATION",
                    f"'{name}' was already declared on line {first_line}",
                    f"{decl.vtype} {name}",
                )
                continue
            self.table[name] = (decl.vtype, tok.line, tok.col)
            if decl.vtype == "int" and value_type == "float":
                self.error(
                    tok,
                    "TYPE_MISMATCH",
                    f"float value used to initialise int '{name}'",
                    f"{name} = {expr_str(init)}",
                )

    def check_assign(self, assign):
        name = assign.name_tok.lexeme
        value_type = self.expr_type(assign.expr)
        if name not in self.table:
            self.error(
                assign.name_tok,
                "UNDECLARED_VARIABLE",
                f"assignment to undeclared variable '{name}'",
                name,
            )
        elif self.table[name][0] == "int" and value_type == "float":
            self.error(
                assign.name_tok,
                "TYPE_MISMATCH",
                f"float value assigned to int variable '{name}'",
                f"{name} = {expr_str(assign.expr)}",
            )

    def expr_type(self, e):
        if isinstance(e, Num):
            return e.type
        if isinstance(e, Var):
            if e.name not in self.table:
                self.error(
                    e.tok, "UNDECLARED_VARIABLE", f"use of undeclared variable '{e.name}'", e.name
                )
                return None
            return self.table[e.name][0]
        left = self.expr_type(e.left)
        right = self.expr_type(e.right)
        if e.op == "%" and "float" in (left, right):
            self.error(
                e.tok,
                "INVALID_OPERAND",
                f"'%' needs int operands, got {left} % {right}",
                expr_str(e),
            )
            return None
        if left is None or right is None:
            return None
        return "float" if "float" in (left, right) else "int"

    def format_table(self):
        if not self.table:
            return "(no declarations)"
        lines = [f"{'NAME':<10} {'TYPE':<6} {'SCOPE':<7} DECLARED AT", "-" * 40]
        for name, (vtype, line, col) in self.table.items():
            lines.append(f"{name:<10} {vtype:<6} {'global':<7} line {line}, col {col}")
        return "\n".join(lines)

    def format_errors(self):
        if not self.errors:
            return "No semantic errors. The program is semantically valid."
        return "\n".join(e[2] for e in sorted(self.errors))


def analyze(stmts):
    checker = Semantic()
    checker.check_stmts(stmts)
    return checker
