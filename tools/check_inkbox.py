"""Phase 8 inkbox.py check for all centered and choice/nameplate boxes on cold-boot tour shots.

Usage:
    python -X utf8 tools/check_inkbox.py [--runs work/qa/tour/_runs]
Exits 0 only when every centered box passes $SKILL/scripts/inkbox.py within tolerance.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

INKBOX = str(Path(SCRIPTS) / "inkbox.py")

# (label, relative shot path under runs dir, rect x,y,w,h, extra inkbox.py args)
CHECKS = [
    ("talk_choice nameplate (Girl)",
     "talk_choice/f001140.png", "24,312,88,16", ["--ink", "60,60,60", "--diff", "80", "--tol", "2"]),
    ("save_confirm prompt (Save?)",
     "save_confirm/f000950.png", "32,290,192,16", ["--ink", "255,255,255", "--diff", "30", "--tol", "2"]),
    ("save_confirm No pill",
     "save_confirm/f000950.png", "152,321,60,16", ["--ink", "180,180,180", "--diff", "60", "--tol", "2"]),
    ("load_confirm prompt (Load?)",
     "load_confirm/f000950.png", "32,290,192,16", ["--ink", "255,255,255", "--diff", "30", "--tol", "2"]),
    ("load_confirm No pill",
     "load_confirm/f000950.png", "152,321,60,16", ["--ink", "180,180,180", "--diff", "60", "--tol", "2"]),
    ("free_sweet_reset prompt (Merry Watabiki -- restart your path?)",
     "free_sweet_reset/f001150.png", "0,280,256,16", ["--ink", "255,255,255", "--diff", "60", "--tol", "2"]),
    ("free_sweet_reset Yes pill",
     "free_sweet_reset/f001150.png", "44,321,60,16", ["--ink", "180,180,180", "--diff", "60", "--tol", "2"]),
    ("free_sweet_reset No pill",
     "free_sweet_reset/f001150.png", "156,321,52,16", ["--ink", "255,255,255", "--diff", "60", "--tol", "2"]),
    ("sweet_dic category ribbon (Calling Out)",
     "sweet_dic/f000990.png", "64,12,128,16", ["--ink", "0,0,0", "--diff", "80", "--tol", "2"]),
]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs", default=str(ROOT / "work" / "qa" / "tour" / "_runs"))
    a = ap.parse_args(argv)
    runs = Path(a.runs)
    rc = 0
    for label, rel, rect, extra in CHECKS:
        shot = runs / rel
        if not shot.is_file():
            print(f"FAIL {label}: missing {shot}")
            rc = 1
            continue
        r = subprocess.run([sys.executable, "-X", "utf8", INKBOX, str(shot), rect, *extra],
                           capture_output=True, text=True)
        status = "OK" if r.returncode == 0 else "FAIL"
        print(f"{status:4s} {label}: {r.stdout.strip()}")
        if r.returncode != 0:
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
