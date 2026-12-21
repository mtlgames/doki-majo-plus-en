"""check.py: the one-command check (tests + lint). The pre-commit hook runs it. Exit 0 only when all pass."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    print("+", " ".join(str(a) for a in args), flush=True)
    return subprocess.call([sys.executable, "-X", "utf8", *args], cwd=ROOT)


def main():
    rc = 0
    tests = ROOT / "tests"
    if tests.is_dir() and any(tests.glob("test_*.py")):
        rc |= run(["-m", "pytest", "-q", str(tests)])
    if (ROOT / "work" / "tl").is_dir():
        rc |= run([str(ROOT / "tools" / "batches.py"), "lint"])
    rc |= run([str(ROOT / "tools" / "check_boxes.py")])
    rc |= run([str(ROOT / "tools" / "romdiff.py"), "--selftest"])
    sys.exit(1 if rc else 0)


if __name__ == "__main__":
    main()
