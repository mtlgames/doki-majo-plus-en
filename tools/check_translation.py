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


LOGO_PATHS = {
    "G10": {"_Data/BackUp/BGData/Interface_06_00_00..13_s.NCGR"},
    "L1": {"_Data/MainTitle/OBJData/MainTitle01_00.NCBR",
           "_Data/Bg/Option/OptionBG_sub.NCGR", "_Data/Bg/Talk/Normal/Sub/TalkBg_00_00_s.NCGR"},
}
ASSET = re.compile(r"[\w./-]+\.NC(?:BR|GR|ER)\b", re.I)


def check_survey(survey, decisions):
    """Require a disposition for both survey tables and reject loose asset notes."""
    seen = set()
    d5 = [line for line in decisions.splitlines() if line.startswith("| D5 |")]
    for number, raw in enumerate(survey.splitlines(), 1):
        line = raw.strip()
        if not line.startswith("|") and not ASSET.search(line):
            continue
        if line.startswith(("| # |", "|---")) and not ASSET.search(line):
            continue
        fields = [part.strip() for part in line.strip("|").split("|")]
        key = fields[0]
        where = f"graphics.md:{number}"
        if not re.fullmatch(r"[GEL][1-9]\d*", key) or len(fields) != (8 if key.startswith("G") else 6):
            raise ValueError(f"{where}: unclassified graphics asset or malformed survey row")
        if key in seen or not all(fields):
            raise ValueError(f"{where}: duplicate or incomplete {key}")
        seen.add(key)
        status = fields[-2]
        if not ASSET.search(fields[2]):
            raise ValueError(f"{where}: missing asset path for {key}")
        if re.search(r"\b(pending|todo|tbd|unresolved|investigat\w*|unclassified|guess)\b", line, re.I):
            raise ValueError(f"{where}: unresolved {key}")
        if key in LOGO_PATHS:
            if (status != "**keep Japanese logo (D5)**" or set(ASSET.findall(fields[2])) != LOGO_PATHS[key]
                    or len(d5) != 1 or "keep the Japanese logo only" not in d5[0]):
                raise ValueError(f"{where}: unsupported D5 exemption for {key}")
        elif key.startswith("E"):
            if status not in ("**already English**", "**no text**") or re.search("[ぁ-ヿ一-鿿]", line):
                raise ValueError(f"{where}: unresolved non-English asset {key}")
        elif status != "**translate**" or key.lower() not in gfx.GROUPS:
            raise ValueError(f"{where}: unsupported disposition or missing redraw for {key}")
    required = {g.upper() for g in gfx.GROUPS} | LOGO_PATHS.keys()
    if missing := required - seen:
        raise ValueError(f"Missing survey groups: {sorted(missing)}")


def main():
    # lint includes the same checks as check, plus missing translations.
    run("tools/batches.py", "lint")
    if not sweet_ecg.replacements(Path("script")):
        sys.exit("Complete all Sweet ECG phrases to enable the shared English font.")
    survey = Path("docs/re/graphics.md").read_text(encoding="utf8")
    try:
        check_survey(survey, Path("docs/decisions.md").read_text(encoding="utf8"))
    except ValueError as exc:
        sys.exit(str(exc))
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
