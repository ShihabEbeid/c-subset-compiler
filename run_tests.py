import glob
import os

from compiler.pipeline import compile_source, to_text, grammar_report, ORDER

HERE = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(HERE, "tests", "outputs")


def mark(verdicts, method):
    if method not in verdicts:
        return "-"
    return "acc" if verdicts[method] == "ACCEPTED" else "rej"


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"{'TEST':<34} {'LMD':<6}{'RMD':<6}{'LL':<6}{'LR':<6} RESULT")

    for path in sorted(glob.glob(os.path.join(HERE, "tests", "*.c"))):
        name = os.path.basename(path)
        with open(path, encoding="utf-8") as f:
            sections, status, verdicts = compile_source(f.read())

        out_path = os.path.join(OUTPUT_DIR, name[:-2] + ".txt")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(to_text(sections) + f"\nFINAL RESULT: {status}\n")

        marks = "".join(f"{mark(verdicts, m):<6}" for m in ORDER)
        print(f"{name:<34} {marks}{status}")

    with open(os.path.join(HERE, "docs", "grammar_and_tables.txt"), "w", encoding="utf-8") as f:
        f.write(grammar_report())


if __name__ == "__main__":
    main()
