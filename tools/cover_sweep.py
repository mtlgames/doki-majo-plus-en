"""Phase 8 Text Coverage sweep: run all 75,993 visual strings through the real NDS engine in DeSmuME.

Splits all 71,291 en.tbl strings (scripts, tables, ARM9) across parallel cover_viewer.lua workers
and all 4,702 Sweet ECG opcode-CC phrases through cover_ecg.lua via $SKILL/scripts/pool.py,
then verifies 100% coverage with $SKILL/scripts/textcover.py.

Usage:
    python -X utf8 tools/cover_sweep.py [--rom build/dokimajo_en.nds] [--out work/qa/cover] [--jobs 6]
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402
sys.path.append(SCRIPTS)

import check_boxes  # noqa: E402
import pool  # noqa: E402
import sweet_ecg  # noqa: E402
from tbl import Table  # noqa: E402

EMU_PY = str(Path(SCRIPTS) / "emu.py")
TEXTCOVER_PY = str(Path(SCRIPTS) / "textcover.py")
WARP_LUA = str(ROOT / "tools" / "debug" / "warp.lua")
COVER_VIEWER_LUA = str(ROOT / "tools" / "debug" / "cover_viewer.lua")
COVER_ECG_LUA = str(ROOT / "tools" / "debug" / "cover_ecg.lua")


def load_string_map(strings_tsv: Path) -> dict[str, str]:
    out = {}
    for line in strings_tsv.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        eid, hid = line.split("\t")[:2]
        out[eid] = hid
    return out


def prepare_chunks(out_dir: Path, strings_tsv: Path, n_dlg: int) -> list[tuple[str, str, Path, int]]:
    """Build TSV chunks for dlg (en.tbl) and ecg (opcode CC). Returns [(name, kind, tsv, frames)]."""
    id_to_hex = load_string_map(strings_tsv)
    en_tbl = Table.load(ROOT / "tbl" / "en.tbl")

    dlg_rows = []
    ecg_rows = []
    for jpath in sorted((ROOT / "script").rglob("*.json")):
        doc = json.loads(jpath.read_text(encoding="utf-8"))
        for e in doc["entries"]:
            grp = check_boxes.classify_group(e)
            if grp is None:
                continue
            eid = e["id"]
            hid = id_to_hex[eid]
            text = e.get("en") or e.get("jp", "")
            if grp == "sweet_ecg":
                raw = sweet_ecg.encode(text)
                ecg_rows.append(f"{hid}\t{raw.hex()}\n")
            else:
                try:
                    raw = en_tbl.encode(text)
                except Exception:
                    raw = text.encode("cp932", errors="replace")
                # Strip any %s formatting specifiers? No, CScriptMsg::Exec does not sprintf; raw bytes safe!
                dlg_rows.append(f"{hid}\t{raw.hex()}\n")

    chunks = []
    step = (len(dlg_rows) + n_dlg - 1) // n_dlg
    for i in range(n_dlg):
        part = dlg_rows[i * step:(i + 1) * step]
        if not part:
            continue
        name = f"dlg_{i:02d}"
        cdir = out_dir / name
        cdir.mkdir(parents=True, exist_ok=True)
        tsv = cdir / "chunk.tsv"
        tsv.write_text("".join(part), encoding="utf-8", newline="\n")
        # ~3 frames/string + 1500 frames boot/warp headroom
        frames = len(part) * 4 + 2000
        chunks.append((name, "dlg", tsv, frames))

    if ecg_rows:
        name = "ecg_00"
        cdir = out_dir / name
        cdir.mkdir(parents=True, exist_ok=True)
        tsv = cdir / "chunk.tsv"
        tsv.write_text("".join(ecg_rows), encoding="utf-8", newline="\n")
        chunks.append((name, "ecg", tsv, len(ecg_rows) * 2 + 2000))

    return chunks


def file_sha1(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rom", default=str(ROOT / "build" / "dokimajo_en.nds"))
    ap.add_argument("--strings", default=str(ROOT / "build" / "strings.tsv"))
    ap.add_argument("--out", default=str(ROOT / "work" / "qa" / "cover"))
    ap.add_argument("--chunks", type=int, default=8, help="number of dialogue viewer chunks")
    ap.add_argument("--jobs", type=int, default=6, help="parallel emulators")
    ap.add_argument("--timeout", type=int, default=420)
    a = ap.parse_args(argv)

    rom = Path(a.rom).resolve()
    strings_tsv = Path(a.strings).resolve()
    out_dir = Path(a.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy(strings_tsv, out_dir / "strings.tsv")

    rom_hash = file_sha1(rom)
    chunks = prepare_chunks(out_dir, strings_tsv, a.chunks)
    by_name = {c[0]: c for c in chunks}

    def key_for(name: str) -> str:
        _, kind, tsv, _ = by_name[name]
        return hashlib.sha1(f"{rom_hash}:{kind}:{file_sha1(tsv)}".encode()).hexdigest()[:16]

    def run_one(name: str) -> int:
        _, kind, tsv, frames = by_name[name]
        cdir = out_dir / name
        lua_tsv = str(tsv).replace("\\", "/")
        scene = "adv_talk" if kind == "dlg" else "sweet_maho"
        scr = COVER_VIEWER_LUA if kind == "dlg" else COVER_ECG_LUA
        cmd = [
            sys.executable, "-X", "utf8", EMU_PY, str(rom),
            "--out", str(cdir),
            "--debugger",
            "--script", WARP_LUA,
            "--script", scr,
            "--var", f"SCENE='{scene}'",
            "--var", f"COVER_FILE='{lua_tsv}'",
            "--frames", str(frames),
        ]
        return pool.run_cmd(cmd, cdir / "emu.log", timeout=a.timeout)

    print(f"cover_sweep: rom={rom.name} ({rom_hash}), chunks={len(chunks)}, workers={a.jobs}", flush=True)
    res = pool.run_pool(
        [c[0] for c in chunks],
        run_one,
        workers=a.jobs,
        key=key_for,
        marker=lambda n: out_dir / n / "done",
        cost=lambda n: by_name[n][3],
    )
    failed = {k: v for k, v in res.items() if v.startswith("FAIL")}
    print(f"cover_sweep jobs: ok={sum(v=='ok' for v in res.values())}, skipped={sum(v=='skipped' for v in res.values())}, failed={len(failed)}", flush=True)
    if failed:
        for k, v in failed.items():
            print(f"  FAIL {k}: {v}", file=sys.stderr)
        return 1

    r = subprocess.run([sys.executable, "-X", "utf8", TEXTCOVER_PY, str(out_dir), str(strings_tsv)], cwd=ROOT)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
