"""Phase 2 check: regenerate all scene states + boot-check edited saves + verify in-game string viewer.

One command that works identically from cmd.exe, PowerShell, and bash:
    python -X utf8 tools/debug/check_debug.py [--rom PATH] [--jobs N]
Exits 0 only when every scene in tools/debug/scenes.tsv, every save in work/saves/*.dsv,
and the in-game string viewer demo all pass.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
SAV_ROUTE = "600 -;8 t128,72;10 -;8 t128,72;180 -;8 t128,60;10 -;8 t128,60;60 -;8 a;240 -"
SAV_FLAG = "0217E53C=05"
MAKE_BASE_ROUTE = "780 -;8 x;60 -;8 a;220 -;8 t128,60;10 -;8 t128,60;60 -;8 a;260 -"


def ensure_saves(rom_path: str) -> int:
    """Ensure game-written base save and edited test saves exist in work/saves/."""
    saves_dir = ROOT / "work" / "saves"
    saves_dir.mkdir(parents=True, exist_ok=True)
    base = saves_dir / "ch1_base.dsv"
    if not base.exists():
        emu_py = os.path.join(SCRIPTS, "emu.py")
        tmp_out = ROOT / "work" / "qa" / "_make_base_save"
        r = subprocess.run(PY + [
            emu_py, rom_path, "--out", str(tmp_out),
            "--script", str(ROOT / "tools" / "debug" / "warp.lua"),
            "--var", "SCENE='adv_map'",
            "--route-str", MAKE_BASE_ROUTE,
            "--frames", "1500", "--smoke",
        ], cwd=ROOT)
        if r.returncode:
            return r.returncode
        stem = Path(rom_path).stem
        made = tmp_out / f"{stem}.dsv"
        if not made.exists():
            print(f"ERROR: expected game-written save {made}", file=sys.stderr)
            return 1
        shutil.copy(made, base)

    save_py = str(ROOT / "tools" / "debug" / "save.py")
    edits = [
        [save_py, str(base), "-o", str(saves_dir / "ch5_midgame.dsv"),
         "--slot", "0", "--chapter", "4", "--day", "2", "--time", "1",
         "--items", "1,2,3,4,5,6,7,8,9,10", "--all-partners"],
        [save_py, str(base), "-o", str(saves_dir / "ch9_complete.dsv"),
         "--slot", "0", "--chapter", "8", "--day", "3", "--time", "2",
         "--unlock-all", "--all-items", "--all-pandas", "--all-partners",
         "--clear-count", "99", "--copy-to-slots", "1,2"],
    ]
    for args in edits:
        r = subprocess.run(PY + args, cwd=ROOT)
        if r.returncode:
            return r.returncode
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    default_rom = ROOT / "build" / "dokimajo_en.nds"
    if not default_rom.exists():
        default_rom = ROOT / "rom" / "Doki Majo Plus (Japan).nds"
    ap.add_argument("--rom", default=str(default_rom))
    ap.add_argument("--out", default=str(ROOT / "work" / "states"))
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)

    rc = ensure_saves(a.rom)
    if rc:
        return rc

    scene_states = os.path.join(SCRIPTS, "scene_states.py")
    cmd1 = PY + [
        scene_states, "regen", str(ROOT / "tools" / "debug" / "scenes.tsv"),
        "--rom", a.rom,
        "--warp", str(ROOT / "tools" / "debug" / "warp.lua"),
        "--out", a.out,
        "--jobs", str(a.jobs),
        "--sav-cases", str(ROOT / "work" / "saves" / "*.dsv"),
        "--sav-route", SAV_ROUTE,
        "--sav-flag", SAV_FLAG,
    ]
    print("+", " ".join(cmd1), flush=True)
    r1 = subprocess.run(cmd1, cwd=ROOT)
    if r1.returncode:
        return r1.returncode

    cmd2 = PY + [
        str(ROOT / "tools" / "debug" / "view_strings.py"),
        "--demo",
        "--rom", a.rom,
        "--out", str(ROOT / "work" / "qa" / "viewer_demo"),
    ]
    print("+", " ".join(cmd2), flush=True)
    r2 = subprocess.run(cmd2, cwd=ROOT)
    return r2.returncode


if __name__ == "__main__":
    sys.exit(main())
