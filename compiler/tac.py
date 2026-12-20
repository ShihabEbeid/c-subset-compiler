from .ast_builder import Decl, Assign, For, BinOp, Var, Num


def is_const(x):
    try:
        float(x)
        return True
    except (TypeError, ValueError):
        return False


class TACGen:
    def __init__(self):
        self.code = []
        self.temp_count = 0
        self.label_count = 0
        self.types = {}

    def new_temp(self, vtype):
        self.temp_count += 1
        name = f"t{self.temp_count}"
        self.types[name] = vtype
        return name

    def new_label(self):
        self.label_count += 1
        return f"L{self.label_count}"

    def type_of(self, x):
        if is_const(x):
            return "float" if "." in x else "int"
        return self.types.get(x, "int")

    def stmts(self, stmts):
        for stmt in stmts:
            if isinstance(stmt, Decl):
                for tok, init in stmt.items:
                    self.types[tok.lexeme] = stmt.vtype
                    if init:
                        self.assign_to(tok.lexeme, init)
            elif isinstance(stmt, Assign):
                self.assign_to(stmt.name_tok.lexeme, stmt.expr)
            elif isinstance(stmt, For):
                self.for_loop(stmt)

    def for_loop(self, loop):
        self.stmts([loop.init])
        start = self.new_label()
        end = self.new_label()
        self.code.append(["label", start])
        left = self.expr(loop.cond.left)
        right = self.expr(loop.cond.right)
        self.code.append(["iffalse", left, loop.cond.op, right, end])
        self.stmts(loop.body)
        self.assign_to(loop.update.name_tok.lexeme, loop.update.expr)
        self.code.append(["goto", start])
        self.code.append(["label", end])

    def assign_to(self, name, e):
        if isinstance(e, BinOp):
            left = self.expr(e.left)
            right = self.expr(e.right)
            self.code.append(["op", name, left, e.op, right])
        else:
            self.code.append(["=", name, self.expr(e)])

    def expr(self, e):
        if isinstance(e, Num):
            return e.tok.lexeme
        if isinstance(e, Var):
            return e.name
        left = self.expr(e.left)
        right = self.expr(e.right)
        is_float = "float" in (self.type_of(left), self.type_of(right))
        temp = self.new_temp("float" if is_float else "int")
        self.code.append(["op", temp, left, e.op, right])
        return temp


def generate(stmts):
    gen = TACGen()
    gen.stmts(stmts)
    return gen.code, gen.types


def instr_str(ins):
    kind = ins[0]
    if kind == "=":
        return f"    {ins[1]} = {ins[2]}"
    if kind == "op":
        return f"    {ins[1]} = {ins[2]} {ins[3]} {ins[4]}"
    if kind == "label":
        return f"{ins[1]}:"
    if kind == "goto":
        return f"    goto {ins[1]}"
    return f"    ifFalse {ins[1]} {ins[2]} {ins[3]} goto {ins[4]}"


def format_code(code):
    return "\n".join(f"{n:>3}: {instr_str(ins)}" for n, ins in enumerate(code, 1))
