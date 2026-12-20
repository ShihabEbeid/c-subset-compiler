import argparse
import sys
from pathlib import Path

from compiler.pipeline import ORDER, compile_source, grammar_report, to_text

DEFAULT_FILE = Path(__file__).resolve().parent / "tests" / "valid1_for_loop.c"


def main():
    parser = argparse.ArgumentParser(description="Compile a program written in the C subset.")
    parser.add_argument("file", nargs="?", type=Path, help="source file to compile")
    parser.add_argument("-m", "--method", choices=ORDER, help="use one parser (default: all four)")
    parser.add_argument("-g", "--grammar", action="store_true", help="show grammars and tables")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if args.grammar:
        print(grammar_report())
        return
    if args.file is None:
        args.file = DEFAULT_FILE
        print(f"No file given, compiling {args.file.name}\n")
    if not args.file.is_file():
        parser.error(f"file not found: {args.file}")

    methods = [args.method] if args.method else ORDER
    sections, status, _ = compile_source(args.file.read_text(encoding="utf-8"), methods)
    print(to_text(sections))
    print("FINAL RESULT:", status)


if __name__ == "__main__":
    main()
