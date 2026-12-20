KEYWORDS = {"int", "float", "for"}
TWO_CHAR_OPS = {"<=", ">=", "==", "!=", "++", "--"}
ONE_CHAR_OPS = set("+-*/%=<>(){};,")


class Token:
    def __init__(self, type_, lexeme, line, col):
        self.type = type_
        self.lexeme = lexeme
        self.line = line
        self.col = col


class SymbolEntry:
    def __init__(self, name, line, col):
        self.name = name
        self.type = None
        self.lines = []
        self.first = (line, col)


def tokenize(src):
    tokens = []
    errors = []
    symbols = {}
    i, line, col = 0, 1, 1
    decl_type = None

    while i < len(src):
        ch = src[i]
        start_line, start_col, start = line, col, i

        if ch == "\n":
            i += 1
            line += 1
            col = 1
            continue
        if ch in " \t\r":
            i += 1
            col += 1
            continue
        if src.startswith("//", i):
            while i < len(src) and src[i] != "\n":
                i += 1
            continue

        if ch.isalpha() or ch == "_":
            while i < len(src) and (src[i].isalnum() or src[i] == "_"):
                i += 1
            word = src[start:i]
            if word in KEYWORDS:
                tokens.append(Token(word, word, start_line, start_col))
                if word in ("int", "float"):
                    decl_type = word
            else:
                tokens.append(Token("id", word, start_line, start_col))
                entry = symbols.setdefault(word, SymbolEntry(word, start_line, start_col))
                entry.lines.append((start_line, start_col))
                previous = tokens[-2].type if len(tokens) > 1 else None
                if decl_type and previous in ("int", "float", ",") and entry.type is None:
                    entry.type = decl_type

        elif ch.isdigit():
            while i < len(src) and src[i].isdigit():
                i += 1
            is_float = False
            if i < len(src) and src[i] == ".":
                is_float = True
                i += 1
                while i < len(src) and src[i].isdigit():
                    i += 1
            bad = src[i - 1] == "."
            while i < len(src) and (src[i].isalnum() or src[i] in "._"):
                bad = True
                i += 1
            number = src[start:i]
            if bad:
                errors.append(
                    f"[LEXICAL ERROR] line {start_line}, col {start_col}: malformed number '{number}'"
                )
            else:
                kind = "float_const" if is_float else "int_const"
                tokens.append(Token(kind, number, start_line, start_col))

        elif src[i : i + 2] in TWO_CHAR_OPS:
            op = src[i : i + 2]
            i += 2
            tokens.append(Token(op, op, start_line, start_col))

        elif ch in ONE_CHAR_OPS:
            i += 1
            tokens.append(Token(ch, ch, start_line, start_col))
            if ch in ";{}":
                decl_type = None

        else:
            i += 1
            errors.append(
                f"[LEXICAL ERROR] line {start_line}, col {start_col}: invalid character '{ch}'"
            )

        col += i - start

    tokens.append(Token("$", "$", line, col))
    return tokens, symbols, errors


def format_tokens(tokens):
    lines = [f"{'#':>4}  {'TOKEN TYPE':<12} {'LEXEME':<12} {'LINE':>4} {'COL':>4}", "-" * 42]
    for n, t in enumerate(tokens, 1):
        lines.append(f"{n:>4}  {t.type:<12} {t.lexeme:<12} {t.line:>4} {t.col:>4}")
    return "\n".join(lines)


def format_symbols(symbols):
    if not symbols:
        return "(no identifiers)"
    lines = [f"{'NAME':<10} {'TYPE':<6} {'FIRST SEEN':<11} OCCURRENCES (line:col)", "-" * 60]
    for entry in symbols.values():
        first_seen = f"{entry.first[0]}:{entry.first[1]}"
        places = ", ".join(f"{l}:{c}" for l, c in entry.lines)
        lines.append(f"{entry.name:<10} {str(entry.type or '?'):<6} {first_seen:<11} {places}")
    return "\n".join(lines)
