"""Build a pairs file and send its complete contents to a read-only reviewer.

Run from the repo root, e.g. python -X utf8 tools/review_batches.py w6a b057 b058 b059 b060
The pairs file includes the draft English. Use before applying any review fixes.
"""
import argparse
from pathlib import Path
import subprocess
import sys

from skill import SKILL
import batches


def read(path):
    return Path(path).read_text(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", help="report stem, e.g. w6a")
    parser.add_argument("batches", nargs="+")
    parser.add_argument("--agent", default="codex")
    parser.add_argument("--notes", default="", help="translator notes for this set")
    args = parser.parse_args()
    root = Path("work/review")
    pairs = root / (args.name + ".txt")
    report = root / (args.name + "_report.md")
    for name in args.batches:
        if not batches.read_out(name):
            parser.error(f"Missing translation for {name}")
    batches.pairs(args.batches, pairs)
    prompt = "\n\n".join([
        read("docs/reviewer-brief.md"), read("docs/style-reference.md"), read("glossary.md"),
        "Use only the inputs included here. No tools. Review every >> pair through the END marker. "
        "Return full IDs with each issue and give the number reviewed. Ignore automatic line wraps.",
        args.notes, read(pairs),
    ])
    with (root / (args.name + ".log")).open("wb") as log:
        result = subprocess.run([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"),
                                 args.agent, "--out", str(report)],
                                input=prompt.encode("utf-8"), stdout=log, stderr=log)
    if result.returncode:
        raise SystemExit(f"Review failed, see {log.name}")
    print(report, read(pairs).splitlines()[-1])


if __name__ == "__main__":
    main()
