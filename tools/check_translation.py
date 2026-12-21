"""Phase 6 gate. Existing English alone can pass batches.py check mid-translation."""
from pathlib import Path
import re
import subprocess
import sys

from skill import SKILL
import gfx
import sweet_ecg


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], check=True)


def main():
    # lint includes the same checks as check, plus missing translations.
    run("tools/batches.py", "lint")
    if not sweet_ecg.replacements(Path("script")):
        sys.exit("Complete all Sweet ECG phrases to enable the shared English font.")
    survey = Path("docs/re/graphics.md").read_text(encoding="utf8")
    required = {line.split("|")[1].strip().lower() for line in survey.splitlines()
                if re.match(r"^\| G\d+ \|", line) and "**keep Japanese logo (D5)**" not in line}
    missing = required.difference(gfx.GROUPS)
    if not required or missing:
        sys.exit(f"Check the graphics survey. Outstanding groups: {sorted(missing)}")
    run("tools/gfx.py", "check")
    # Refresh the chapter hashes before accepting any previous verdicts.
    run("tools/batches.py", "chapters")
    gate = Path(SKILL) / "scripts/qa_gate.py"
    story = Path("work/qa/story")
    manifest = story / "manifest.tsv"
    run(gate, "init", manifest, story / "chapters", "--glob", "*.txt")
    run(gate, "check", manifest, story / "verdicts")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as exc:
        sys.exit(exc.returncode)
