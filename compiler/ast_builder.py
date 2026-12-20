from .lexer import Token


class Decl:
    def __init__(self, vtype, items):
        self.vtype = vtype
        self.items = items


class Assign:
    def __init__(self, name_tok, expr):
        self.name_tok = name_tok
        self.expr = expr


class For:
    def __init__(self, init, cond, update, body):
        self.init = init
        self.cond = cond
        self.update = update
        self.body = body


class Cond:
    def __init__(self, left, op, right):
        self.left = left
        self.op = op
        self.right = right


class BinOp:
    def __init__(self, op, left, right, tok):
        self.op = op
        self.left = left
        self.right = right
        self.tok = tok


class Var:
    def __init__(self, tok):
        self.tok = tok
        self.name = tok.lexeme


class Num:
    def __init__(self, tok):
        self.tok = tok
        self.type = "float" if tok.type == "float_const" else "int"


def inc_dec(name_tok, op_tok):
    one = Token("int_const", "1", op_tok.line, op_tok.col)
    return Assign(name_tok, BinOp(op_tok.lexeme[0], Var(name_tok), Num(one), op_tok))


def make_factor(children, convert):
    if len(children) == 3:
        return convert(children[1])
    if children[0].symbol == "id":
        return Var(children[0].token)
    return Num(children[0].token)


def make_for(children, convert, convert_body):
    return For(
        convert(children[2]), convert(children[4]), convert(children[6]), convert_body(children[9])
    )


def make_cond(children, convert):
    return Cond(convert(children[0]), children[1].children[0].symbol, convert(children[2]))


def ast_from_g(node):
    name, children = node.symbol, node.children
    if name == "Program":
        return statements_from_g(children[0])
    if name in ("Stmt", "ForInit"):
        return ast_from_g(children[0])
    if name == "Decl":
        declarators = []
        decl_list = children[1]
        while len(decl_list.children) == 3:
            declarators.insert(0, decl_list.children[2])
            decl_list = decl_list.children[0]
        declarators.insert(0, decl_list.children[0])
        items = []
        for d in declarators:
            init = ast_from_g(d.children[2]) if len(d.children) == 3 else None
            items.append((d.children[0].token, init))
        return Decl(children[0].children[0].symbol, items)
    if name == "Assign":
        if len(children) == 2:
            return inc_dec(children[0].token, children[1].token)
        return Assign(children[0].token, ast_from_g(children[2]))
    if name == "ForStmt":
        return make_for(children, ast_from_g, statements_from_g)
    if name == "Cond":
        return make_cond(children, ast_from_g)
    if name in ("Expr", "Term"):
        if len(children) == 3:
            return BinOp(
                children[1].symbol,
                ast_from_g(children[0]),
                ast_from_g(children[2]),
                children[1].token,
            )
        return ast_from_g(children[0])
    if name == "Factor":
        return make_factor(children, ast_from_g)


def statements_from_g(stmt_list):
    result = []
    while stmt_list.children:
        result.insert(0, ast_from_g(stmt_list.children[1]))
        stmt_list = stmt_list.children[0]
    return result


def ast_from_ll(node):
    name, children = node.symbol, node.children
    if name == "Program":
        return statements_from_ll(children[0])
    if name in ("Stmt", "ForInit"):
        return ast_from_ll(children[0])
    if name == "Decl":
        declarators = [children[1].children[0]]
        tail = children[1].children[1]
        while tail.children:
            declarators.append(tail.children[1])
            tail = tail.children[2]
        items = []
        for d in declarators:
            init = d.children[1]
            value = ast_from_ll(init.children[1]) if init.children else None
            items.append((d.children[0].token, value))
        return Decl(children[0].children[0].symbol, items)
    if name == "Assign":
        tail = children[1].children
        if len(tail) == 1:
            return inc_dec(children[0].token, tail[0].token)
        return Assign(children[0].token, ast_from_ll(tail[1]))
    if name == "ForStmt":
        return make_for(children, ast_from_ll, statements_from_ll)
    if name == "Cond":
        return make_cond(children, ast_from_ll)
    if name in ("Expr", "Term"):
        result = ast_from_ll(children[0])
        tail = children[1]
        while tail.children:
            op = tail.children[0]
            result = BinOp(op.symbol, result, ast_from_ll(tail.children[1]), op.token)
            tail = tail.children[2]
        return result
    if name == "Factor":
        return make_factor(children, ast_from_ll)


def statements_from_ll(stmt_list):
    result = []
    while stmt_list.children:
        result.append(ast_from_ll(stmt_list.children[0]))
        stmt_list = stmt_list.children[1]
    return result


def expr_str(e):
    if isinstance(e, Var):
        return e.name
    if isinstance(e, Num):
        return e.tok.lexeme
    return f"({expr_str(e.left)} {e.op} {expr_str(e.right)})"
