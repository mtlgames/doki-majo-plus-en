"""Send one complete story file and any previous reviews to the read-only reviewer.

Run from the repo root, for example:
    python -X utf8 tools/review_story.py 22_chapter_9
After reading the report use qa_gate.py verdict, then fix the issues and rerun.
"""
import argparse
from pathlib import Path
import subprocess
import sys

import batches
from skill import SKILL


def read(path):
    return Path(path).read_text(encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("chapter", help="manifest ID, e.g. 13_prologue_chapter_00")
    parser.add_argument("--agent", default="codex")
    args = parser.parse_args()
    story = Path("work/qa/story")
    chapters = story / "chapters"
    synopsis = Path("docs/synopsis.md")
    if batches.chapters(synopsis, chapters):
        sys.exit("Check the synopsis coverage.")
    scripts = Path(SKILL) / "scripts"
    manifest = story / "manifest.tsv"
    subprocess.run([sys.executable, "-X", "utf8", str(scripts / "qa_gate.py"),
                    "init", str(manifest), str(chapters), "--glob", "*.txt"], check=True)
    files = {p.stem: p for p in chapters.glob("*.txt")}
    if args.chapter not in files:
        parser.error(f"Unknown chapter. See {manifest}")
    chapter = read(files[args.chapter])
    lines = chapter.splitlines()
    if len(lines) < 3 or lines[-1] != f"## END - {len(lines) // 2} entries":
        parser.error("Missing or incomplete chapter file.")
    entries = batches.index()
    ids = [line[3:].split(" |", 1)[0] for line in lines[:-1:2]]
    missing = [key for key in ids if batches.needs_english(entries[key])]
    if missing:
        parser.error(f"{len(missing)} entries still need English, starting with {missing[0]}")

    root = Path("work/review")
    root.mkdir(parents=True, exist_ok=True)
    parts = [read(path) for path in ("docs/story-reviewer-brief.md", synopsis,
                                     "docs/style-reference.md", "glossary.md")]
    parts.append("Use only the supplied text. No tools. Read every pair through END. "
                 "Ignore the unused SetGalleryData comments. Report full IDs and count. "
                 "Prior reviews are context only. Check their resolution and independently "
                 "judge the entire current chapter. Keep isolated polish suggestions in Minor.")
    n = 1
    while True:
        report = root / f"{args.chapter}_r{n}.md"
        if not report.exists():
            break
        if report.stat().st_size:
            parts.extend([f"Previous review {n}", read(report)])
        n += 1
    parts.extend(["Current chapter", chapter])
    log = report.with_suffix(".log")
    with log.open("wb") as output:
        result = subprocess.run([sys.executable, "-X", "utf8", str(scripts / "review_agent.py"),
                                 args.agent, "--out", str(report)],
                                input="\n\n".join(parts).encode("utf-8"),
                                stdout=output, stderr=subprocess.STDOUT)
    if result.returncode:
        sys.exit(f"Review failed. See {log}")
    if read(files[args.chapter]) != chapter:
        sys.exit("Chapter changed during review. Regenerate and review before filing a verdict.")
    # Save exactly what this reviewer saw, even if a later init rewrites the chapter.
    report.with_suffix(".txt").write_text(chapter, encoding="utf8", newline="\n")
    print(report, lines[-1])


if __name__ == "__main__":
    main()
