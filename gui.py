import os
import re
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from compiler.lexer import tokenize
from compiler.parse_tree import ParseError, format_tree
from compiler.pipeline import METHODS, ORDER, compile_source, grammar_report, to_text
from compiler.semantic import analyze
from compiler.tac import generate, format_code
from compiler.optimizer import optimize

HERE = os.path.dirname(os.path.abspath(__file__))
TESTS = os.path.join(HERE, "tests")

GREEN, RED = "#1e9e5a", "#d64545"
KEYWORD, NUMBER, COMMENT, ERROR_LINE = "#0000c0", "#b35c00", "#008000", "#ffd6d6"
if sys.platform == "win32":
    SANS, MONO_FONT = "Segoe UI", "Consolas"
elif sys.platform == "darwin":
    SANS, MONO_FONT = "Helvetica", "Menlo"
else:
    SANS, MONO_FONT = "DejaVu Sans", "DejaVu Sans Mono"

UI = (SANS, 10)
UI_BOLD = (SANS, 10, "bold")
TITLE = (SANS, 16, "bold")
MONO = (MONO_FONT, 11)
MONO_BOLD = (MONO_FONT, 11, "bold")
MONO_ITALIC = (MONO_FONT, 11, "italic")

PARSING_TAB = 2
ERRORS_TAB = 4
BADGES = ["Bonus", "Semantic", "Syntax", "Lexical"]
BADGE_STYLE = {"ok": (GREEN, " ✓"), "bad": (RED, " ✗")}
METHOD_LABELS = [("all", "All four"), ("lmd", "LMD"), ("rmd", "RMD"), ("ll", "LL(1)"), ("lr", "SLR(1)")]
HIGHLIGHTS = [("kw", r"\b(int|float|for)\b"), ("num", r"\b\d+(\.\d+)?\b"), ("comment", r"//[^\n]*")]
STATUS_COLORS = {"VALID": GREEN}


def add_scrollbars(frame, widget):
    y_bar = ttk.Scrollbar(frame, orient="vertical", command=widget.yview)
    x_bar = ttk.Scrollbar(frame, orient="horizontal", command=widget.xview)
    widget.configure(yscrollcommand=y_bar.set, xscrollcommand=x_bar.set)
    widget.grid(row=0, column=0, sticky="nsew")
    y_bar.grid(row=0, column=1, sticky="ns")
    x_bar.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)


def text_box(parent):
    frame = ttk.Frame(parent)
    box = tk.Text(frame, font=MONO, wrap="none", padx=10, pady=8, state="disabled")
    add_scrollbars(frame, box)
    box.tag_configure("ok", foreground=GREEN, font=MONO_BOLD)
    box.tag_configure("bad", foreground=RED, font=MONO_BOLD)
    box.tag_configure("head", font=MONO_BOLD)
    return frame, box


def line_tag(line):
    if "ERROR" in line or "REJECTED" in line or "syntax error." in line:
        return ("bad",)
    if "ACCEPT" in line or line.startswith("No ") or "correct" in line or "valid" in line:
        return ("ok",)
    if line.strip() and (line.isupper() or line.startswith("  ") and line.strip().upper() == line.strip()):
        return ("head",)
    return ()


def set_text(box, text):
    box.configure(state="normal")
    box.delete("1.0", "end")
    for line in text.split("\n"):
        box.insert("end", line + "\n", line_tag(line))
    box.configure(state="disabled")


def table(parent, columns, widths):
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=columns, show="headings")
    add_scrollbars(frame, tree)
    for i in range(len(columns)):
        tree.heading(columns[i], text=columns[i])
        tree.column(columns[i], width=widths[i], anchor="w")
    return frame, tree


def fill(tree, rows):
    for item in tree.get_children():
        tree.delete(item)
    for i in range(len(rows)):
        tree.insert("", "end", values=rows[i])


def occurrences(symbols, name):
    if name not in symbols:
        return ""
    places = []
    for line, col in symbols[name].lines:
        places.append(str(line) + ":" + str(col))
    return ", ".join(places)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("C-Subset Compiler Simulator")
        self.geometry("1350x820")
        self.method = tk.StringVar(value="all")
        self.build_header()
        self.build_toolbar()
        self.build_status()
        self.build_body()
        self.bind("<F5>", self.on_f5)
        if len(self.test_files) > 0:
            self.tests.selection_set(0)
            self.load_test(self.test_files[0])
            self.compile()

    def build_header(self):
        header = ttk.Frame(self)
        header.pack(fill="x")
        ttk.Label(header, text="C-Subset Compiler Simulator", font=TITLE).pack(side="left", padx=18, pady=10)
        ttk.Label(header, text="Lexer  →  Parser (LMD · RMD · LL(1) · SLR(1))  →  Semantic  →  3AC  →  Optimizer",
                  font=UI).pack(side="left", padx=10)

    def build_toolbar(self):
        bar = ttk.Frame(self, padding=(0, 8))
        bar.pack(fill="x")
        ttk.Button(bar, text="Open file…", command=self.open_file).pack(side="left", padx=(14, 4))
        ttk.Button(bar, text="Save output…", command=self.save_output).pack(side="left", padx=4)
        ttk.Label(bar, text="   Parsing method:", font=UI_BOLD).pack(side="left")
        for key, label in METHOD_LABELS:
            ttk.Radiobutton(bar, text=label, value=key, variable=self.method).pack(side="left", padx=4)
        ttk.Button(bar, text="▶  Compile  (F5)", command=self.compile).pack(side="left", padx=16)

        self.badges = {}
        for name in BADGES:
            badge = tk.Label(bar, text=name, font=UI_BOLD, padx=10, pady=3)
            badge.pack(side="right", padx=3)
            self.badges[name] = badge
        self.default_bg = badge.cget("bg")
        self.default_fg = badge.cget("fg")

    def build_status(self):
        bar = tk.Frame(self)
        bar.pack(side="bottom", fill="x")
        self.status = tk.Label(bar, text="", font=UI_BOLD, anchor="w", padx=14, pady=4)
        self.status.pack(fill="x")

    def build_body(self):
        panes = ttk.PanedWindow(self, orient="horizontal")
        panes.pack(fill="both", expand=True, padx=10, pady=10)
        panes.add(self.build_editor(panes), weight=2)
        panes.add(self.build_results(panes), weight=5)

    def build_editor(self, parent):
        left = ttk.Frame(parent)
        ttk.Label(left, text="Test programs", font=UI_BOLD).pack(anchor="w")
        self.test_files = []
        if os.path.isdir(TESTS):
            for name in sorted(os.listdir(TESTS)):
                if name.endswith(".c"):
                    self.test_files.append(name)
        self.tests = tk.Listbox(left, height=12, font=UI, activestyle="none", exportselection=False)
        for name in self.test_files:
            self.tests.insert("end", name)
        self.tests.bind("<<ListboxSelect>>", self.on_test_pick)
        self.tests.pack(fill="x", pady=(2, 10))

        ttk.Label(left, text="Source code", font=UI_BOLD).pack(anchor="w")
        frame = ttk.Frame(left)
        frame.pack(fill="both", expand=True)
        self.lines = tk.Text(frame, width=4, font=MONO, padx=4, pady=8, state="disabled", takefocus=0)
        self.lines.pack(side="left", fill="y")
        self.editor = tk.Text(frame, font=MONO, wrap="none", padx=8, pady=8, undo=True)
        scrollbar = ttk.Scrollbar(frame, command=self.scroll_both)
        self.scrollbar = scrollbar
        self.editor.configure(yscrollcommand=self.on_editor_scroll)
        scrollbar.pack(side="right", fill="y")
        self.editor.pack(side="left", fill="both", expand=True)
        self.editor.tag_configure("kw", foreground=KEYWORD, font=MONO_BOLD)
        self.editor.tag_configure("num", foreground=NUMBER)
        self.editor.tag_configure("comment", foreground=COMMENT, font=MONO_ITALIC)
        self.editor.tag_configure("errline", background=ERROR_LINE)
        self.editor.bind("<KeyRelease>", self.on_key)
        return left

    def build_results(self, parent):
        self.nb = ttk.Notebook(parent)
        frame, self.tok_tv = table(self.nb, ("#", "Token type", "Lexeme", "Line", "Col"), (50, 140, 160, 60, 60))
        self.nb.add(frame, text="Tokens")
        frame, self.sym_tv = table(self.nb, ("Name", "Type", "Scope", "Declared at", "Occurrences (line:col)"),
                                   (110, 80, 80, 120, 320))
        self.nb.add(frame, text="Symbol table")

        self.parse_nb = ttk.Notebook(self.nb)
        self.parse_txt = {}
        for method in ORDER:
            frame, self.parse_txt[method] = text_box(self.parse_nb)
            self.parse_nb.add(frame, text=METHODS[method][0])
        self.nb.add(self.parse_nb, text="Parsing")

        frame, self.tree_txt = text_box(self.nb)
        self.nb.add(frame, text="Parse tree")
        frame, self.err_txt = text_box(self.nb)
        self.err_txt.configure(wrap="word")
        self.nb.add(frame, text="Errors")

        tac = ttk.PanedWindow(self.nb, orient="horizontal")
        self.tac_before = self.titled_box(tac, "Before optimization")
        self.tac_after = self.titled_box(tac, "After optimization")
        self.nb.add(tac, text="3AC")

        frame, self.opt_txt = text_box(self.nb)
        self.nb.add(frame, text="Optimizations")
        frame, grammar_txt = text_box(self.nb)
        self.nb.add(frame, text="Grammar & tables")
        set_text(grammar_txt, grammar_report())
        return self.nb

    def titled_box(self, panes, title):
        box = ttk.Frame(panes)
        ttk.Label(box, text=title, font=UI_BOLD).pack(anchor="w", padx=4)
        frame, text = text_box(box)
        frame.pack(fill="both", expand=True)
        panes.add(box, weight=1)
        return text

    def on_f5(self, event):
        self.compile()

    def on_key(self, event):
        self.highlight()

    def on_editor_scroll(self, first, last):
        self.scrollbar.set(first, last)
        self.lines.yview_moveto(first)

    def scroll_both(self, *args):
        self.editor.yview(*args)
        self.lines.yview(*args)

    def highlight(self):
        text = self.editor.get("1.0", "end-1c")
        for tag, pattern in HIGHLIGHTS:
            self.editor.tag_remove(tag, "1.0", "end")
            for match in re.finditer(pattern, text):
                self.editor.tag_add(tag, f"1.0+{match.start()}c", f"1.0+{match.end()}c")
        line_count = int(self.editor.index("end-1c").split(".")[0])
        self.lines.configure(state="normal")
        self.lines.delete("1.0", "end")
        numbers = []
        for i in range(1, line_count + 1):
            numbers.append(str(i))
        self.lines.insert("1.0", "\n".join(numbers))
        self.lines.configure(state="disabled")

    def load_source(self, text):
        self.editor.delete("1.0", "end")
        self.editor.insert("1.0", text)
        self.editor.tag_remove("errline", "1.0", "end")
        self.highlight()

    def load_file(self, path):
        with open(path, encoding="utf-8") as f:
            self.load_source(f.read())
        self.source_name = os.path.basename(path)

    def load_test(self, name):
        self.load_file(os.path.join(TESTS, name))

    def on_test_pick(self, _event=None):
        selection = self.tests.curselection()
        if len(selection) > 0:
            self.load_test(self.test_files[selection[0]])
            self.compile()

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("C source", "*.c *.txt"), ("All files", "*.*")])
        if path:
            self.tests.selection_clear(0, "end")
            self.load_file(path)
            self.compile()

    def chosen_methods(self):
        if self.method.get() == "all":
            return ORDER
        return [self.method.get()]

    def save_output(self):
        name = os.path.splitext(getattr(self, "source_name", "output"))[0] + ".txt"
        path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile=name,
                                            filetypes=[("Text", "*.txt")])
        if not path:
            return
        source = self.editor.get("1.0", "end-1c")
        sections, status, _ = compile_source(source, self.chosen_methods())
        with open(path, "w", encoding="utf-8") as f:
            f.write(to_text(sections) + f"\nFINAL RESULT: {status}\n")
        messagebox.showinfo("Saved", f"Output saved to\n{path}")

    def badge(self, name, state):
        badge = self.badges[name]
        if state not in BADGE_STYLE:
            badge.configure(bg=self.default_bg, fg=self.default_fg, text=name)
            return
        color, mark = BADGE_STYLE[state]
        badge.configure(bg=color, fg="white", text=name + mark)

    def set_status(self, status):
        self.status.configure(text="FINAL RESULT:  " + status, bg=STATUS_COLORS.get(status, RED), fg="white")

    def mark_line(self, line):
        self.editor.tag_add("errline", f"{line}.0", f"{line}.end+1c")

    def show_errors(self, text):
        set_text(self.err_txt, text)
        self.nb.select(ERRORS_TAB)

    def reset(self):
        self.editor.tag_remove("errline", "1.0", "end")
        boxes = list(self.parse_txt.values())
        boxes += [self.tree_txt, self.err_txt, self.tac_before, self.tac_after, self.opt_txt]
        for box in boxes:
            set_text(box, "")
        for name in self.badges:
            self.badge(name, "off")

    def compile(self):
        self.reset()
        tokens, symbols = self.run_lexer()
        if tokens is None:
            self.set_status("LEXICAL ERRORS")
            return
        ast, summary = self.run_parsers(tokens)
        if ast is None:
            self.set_status("SYNTAX ERROR")
            return
        if not self.run_semantic(ast, symbols, summary):
            self.set_status("SEMANTIC ERRORS")
            return
        self.run_bonus(ast)
        self.set_status("VALID")

    def run_lexer(self):
        tokens, symbols, errors = tokenize(self.editor.get("1.0", "end-1c"))
        token_rows = []
        for i in range(len(tokens)):
            t = tokens[i]
            token_rows.append((i + 1, t.type, t.lexeme, t.line, t.col))
        fill(self.tok_tv, token_rows)
        symbol_rows = []
        for e in symbols.values():
            declared = "line " + str(e.first[0]) + ", col " + str(e.first[1])
            vtype = e.type
            if vtype is None:
                vtype = "?"
            symbol_rows.append((e.name, vtype, "global", declared, occurrences(symbols, e.name)))
        fill(self.sym_tv, symbol_rows)
        if len(errors) == 0:
            self.badge("Lexical", "ok")
            return tokens, symbols
        self.badge("Lexical", "bad")
        for message in errors:
            found = re.search(r"line (\d+)", message)
            if found:
                self.mark_line(found.group(1))
        self.show_errors("LEXICAL ERRORS\n\n" + "\n".join(errors) + "\n\nThe parser was not run.")
        return None, None

    def run_parsers(self, tokens):
        chosen = self.chosen_methods()
        ast, first_tree, results, errors = None, None, [], []
        for method in ORDER:
            box = self.parse_txt[method]
            if method not in chosen:
                set_text(box, "(not selected)")
                continue
            name, run, to_ast, grammar_name = METHODS[method]
            try:
                tree, trace = run(tokens)
                set_text(box, f"Grammar {grammar_name}\n\n{trace}\n\n"
                              "RESULT: ACCEPTED - the program is syntactically correct.")
                results.append(f"{name:<32} ACCEPTED")
                if ast is None:
                    ast, first_tree = to_ast(tree), tree
            except ParseError as error:
                set_text(box, f"Grammar {grammar_name}\n\n{error}\n\nRESULT: REJECTED - syntax error.")
                results.append(f"{name:<32} REJECTED")
                errors.append(str(error))
                self.mark_line(error.token.line)

        self.parse_nb.select(ORDER.index(chosen[0]))
        if first_tree is not None:
            set_text(self.tree_txt, format_tree(first_tree))
        if ast is not None:
            self.badge("Syntax", "ok")
        else:
            self.badge("Syntax", "bad")
        summary = "PARSING METHODS\n" + "\n".join(results)
        if ast is None:
            self.show_errors("SYNTAX ERRORS\n\n" + "\n".join(errors) + "\n\n" + summary)
        return ast, summary

    def run_semantic(self, ast, symbols, summary):
        checker = analyze(ast)
        rows = []
        for name, (vtype, line, col) in checker.table.items():
            declared = "line " + str(line) + ", col " + str(col)
            rows.append((name, vtype, "global", declared, occurrences(symbols, name)))
        fill(self.sym_tv, rows)
        if len(checker.errors) > 0:
            self.badge("Semantic", "bad")
            for line, _, _ in checker.errors:
                self.mark_line(line)
            self.show_errors("SEMANTIC ERRORS\n\n" + checker.format_errors() + "\n\n" + summary)
            return False
        self.badge("Semantic", "ok")
        set_text(self.err_txt, "No lexical, syntax or semantic errors. The program is valid.\n\n" + summary)
        return True

    def run_bonus(self, ast):
        code, types = generate(ast)
        optimized, log = optimize(code, types)
        set_text(self.tac_before, format_code(code))
        set_text(self.tac_after, format_code(optimized) + f"\n\n{len(code)} instructions -> {len(optimized)}")
        set_text(self.opt_txt, log)
        self.badge("Bonus", "ok")
        self.nb.select(PARSING_TAB)


if __name__ == "__main__":
    App().mainloop()
