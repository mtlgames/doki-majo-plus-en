"""Phase 0 check: build, then the skill's doctor (guard canary + smoke boot).

One command that works the same from cmd.exe, PowerShell and bash (no `$(...)` substitution):
    python -X utf8 tools/setup_check.py
Exits 0 only when the build and every doctor check pass.
"""
import os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from skill import SCRIPTS

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = [sys.executable, "-X", "utf8"]


def main():
    r = subprocess.run(PY + ["build.py"], cwd=ROOT)
    if r.returncode:
        return r.returncode
    emu = os.path.join(SCRIPTS, "emu.py").replace("\\", "/")
    smoke = (f'"{sys.executable}" -X utf8 "{emu}" build/dokimajo_en.nds '
             f"--out work/qa/smoke --route tools/routes/boot.txt --smoke")
    r = subprocess.run(PY + [os.path.join(SCRIPTS, "doctor.py"), ".", "--guard", "--smoke", smoke], cwd=ROOT)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
