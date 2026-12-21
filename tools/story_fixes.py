"""Apply one reviewed chapter's fixes, checking the English the reviewer saw."""
from pathlib import Path
import argparse
import subprocess
import sys

import batches


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", help="review stem, e.g. 06_sweet_03_r1")
    args = parser.parse_args()
    name = args.report.rsplit("_r", 1)[0]
    story = Path("work/review") / (args.report + ".txt")
    fixes = Path("work/review") / (args.report + "_fix.tsv")
    lines = story.read_text(encoding="utf8").splitlines()
    if not lines or len(lines) % 2 != 1 or lines[-1] != f"## END - {len(lines)//2} entries":
        parser.error("Incomplete chapter")
    seen = {header[3:].split(" |", 1)[0]: en[3:]
            for header, en in zip(lines[:-1:2], lines[1::2])}
    before = batches.index()
    if any(before[key]["en"] != value for key, value in seen.items()):
        parser.error("The script no longer matches the review copy.")
    if any(row[0] not in seen for row in batches.read_tsv(fixes)):
        parser.error("Corrections outside the reviewed chapter")
    with Path(str(story) + ".hashes").open("w", encoding="utf8", newline="\n") as stream:
        for key, en in seen.items():
            stream.write(f"{key}\t{batches.digest(en)}\n")
    python = [sys.executable, "-X", "utf8"]
    command = python + ["tools/batches.py", "fix", fixes, "--since", story]
    subprocess.run(command + ["--dry"], check=True)
    subprocess.run(command, check=True)
    subprocess.run(python + ["tools/review_story.py", name], check=True)


if __name__ == "__main__":
    main()
