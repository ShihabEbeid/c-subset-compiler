from .tac import is_const, instr_str

USES = {"=": [2], "op": [2, 4], "iffalse": [1, 3]}


def fmt(value, as_float):
    if not as_float:
        return str(int(value))
    text = f"{value:.10g}"
    if "." in text or "e" in text:
        return text
    return text + ".0"


def c_divide(x, y):
    sign = 1 if (x >= 0) == (y >= 0) else -1
    return (abs(x) // abs(y)) * sign


def compute(a, op, b):
    is_float = "." in a or "." in b
    if is_float:
        x, y = float(a), float(b)
    else:
        x, y = int(a), int(b)
    if op in "/%" and y == 0:
        return None
    if op == "%" and is_float:
        return None
    if op == "+":
        result = x + y
    elif op == "-":
        result = x - y
    elif op == "*":
        result = x * y
    elif op == "/":
        result = x / y if is_float else c_divide(x, y)
    else:
        result = x - y * c_divide(x, y)
    return fmt(result, is_float)


def short(ins):
    return instr_str(ins).strip()


def constant_folding(code, types, log):
    changed = False
    for ins in code:
        before = short(ins)
        if ins[0] == "op" and is_const(ins[2]) and is_const(ins[4]):
            result = compute(ins[2], ins[3], ins[4])
            if result is not None:
                ins[:] = ["=", ins[1], result]
        if (
            ins[0] == "="
            and is_const(ins[2])
            and "." not in ins[2]
            and types.get(ins[1]) == "float"
        ):
            ins[2] = fmt(float(ins[2]), True)
        if short(ins) != before:
            log.append(f"{before}   ->   {short(ins)}")
            changed = True
    return changed


def constant_propagation(code, log):
    changed = False
    known = {}
    for ins in code:
        if ins[0] == "label":
            known.clear()
            continue
        for k in USES.get(ins[0], []):
            if ins[k] in known:
                before = short(ins)
                ins[k] = known[ins[k]]
                log.append(f"{before}   ->   {short(ins)}")
                changed = True
        if ins[0] == "=" and is_const(ins[2]):
            known[ins[1]] = ins[2]
        elif ins[0] in ("=", "op"):
            known.pop(ins[1], None)
    return changed


def is_temp(name):
    return name.startswith("t") and name[1:].isdigit()


def dead_code_elimination(code, log):
    used = set()
    for ins in code:
        for k in USES.get(ins[0], []):
            used.add(ins[k])
    kept = []
    for ins in code:
        if ins[0] in ("=", "op") and is_temp(ins[1]) and ins[1] not in used:
            log.append(f"{short(ins)}   ->   removed (never used)")
        else:
            kept.append(ins)
    return kept


def optimize(code, types):
    code = [list(ins) for ins in code]
    folding, propagation, dead = [], [], []
    changed = True
    while changed:
        changed = constant_folding(code, types, folding)
        changed = constant_propagation(code, propagation) or changed
        kept = dead_code_elimination(code, dead)
        changed = changed or len(kept) != len(code)
        code = kept

    lines = []
    for name, items in (
        ("Constant folding", folding),
        ("Constant propagation", propagation),
        ("Dead-code elimination", dead),
    ):
        lines.append(f"{name}: {len(items)} change(s)")
        lines += [f"    {item}" for item in items]
    return code, "\n".join(lines)
