"""Phase 8 one-command QA gate for Doki Majo Plus (NDS).

Usage:
    python -X utf8 tools/check_qa.py
Exits 0 only when all Phase 8 done-when checks hold on build/dokimajo_en.nds:
  1. Visual QA manifest & Codex verdicts pass (`qa_gate.py check`).
  2. Full text coverage passes (`textcover.py work/qa/cover build/strings.tsv`, 75,993/75,993).
  3. All centered/choice/nameplate boxes pass `inkbox.py` (`tools/check_inkbox.py`).
  4. Cold-boot smoke test passes (`emu.py --smoke`).
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]


def run(args: list[str]) -> int:
    print("+", " ".join(args), flush=True)
    return subprocess.call(args, cwd=ROOT)


def main() -> int:
    scripts = Path(SCRIPTS)
    checks = [
        PY + [str(scripts / "qa_gate.py"), "check", "work/qa/manifest.tsv", "work/qa/verdicts"],
        PY + [str(scripts / "textcover.py"), "work/qa/cover", "build/strings.tsv"],
        PY + [str(ROOT / "tools" / "check_inkbox.py")],
        PY + [str(scripts / "emu.py"), "build/dokimajo_en.nds", "--out", "work/qa/smoke",
              "--route", "tools/routes/boot.txt", "--smoke"],
    ]
    for cmd in checks:
        rc = run(cmd)
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    sys.exit(main())
