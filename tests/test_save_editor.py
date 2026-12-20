"""Unit tests for tools/debug/save.py save editor and checksum calculation."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import save as save_mod  # noqa: E402

SAVE_PY = ROOT / "tools" / "debug" / "save.py"


def _make_valid_base(path: Path) -> None:
    buf = bytearray(save_mod.RAW_SIZE)
    buf[:len(save_mod.MAGIC)] = save_mod.MAGIC
    save_mod.write_section(buf, save_mod.SEC_C, bytearray(save_mod.SEC_C[1]), bank=0)
    save_mod.write_section(buf, save_mod.slot_spec(0), bytearray(save_mod.SLOT_PAYLOAD), bank=0)
    path.write_bytes(bytes(buf))


def test_edit_save_roundtrip(tmp_path):
    base = tmp_path / "base.dsv"
    _make_valid_base(base)
    out = tmp_path / "edited.dsv"
    r = subprocess.run([
        sys.executable, "-X", "utf8", str(SAVE_PY), str(base),
        "-o", str(out), "--slot", "0", "--chapter", "5", "--day", "2", "--time", "1",
        "--unlock-all", "--all-items", "--all-partners", "--all-pandas", "--clear-count", "42",
        "--copy-to-slots", "1,2",
    ], capture_output=True, text=True, check=False)
    assert r.returncode == 0, f"{r.stdout}\n{r.stderr}"
    assert out.stat().st_size == base.stat().st_size

    v = subprocess.run([sys.executable, "-X", "utf8", str(SAVE_PY), str(out), "--verify"],
                       capture_output=True, text=True, check=False)
    assert v.returncode == 0, f"{v.stdout}\n{v.stderr}"
    assert "ch=6 day=3 time=1 items=15 clear=42" in v.stdout
    assert "Slot 1" in v.stdout and "Slot 2" in v.stdout


def test_work_saves_if_present():
    saves_dir = ROOT / "work" / "saves"
    if not saves_dir.is_dir():
        return
    for s in sorted(saves_dir.glob("*.dsv")):
        r = subprocess.run([sys.executable, "-X", "utf8", str(SAVE_PY), str(s), "--verify"],
                           capture_output=True, text=True, check=False)
        assert r.returncode == 0, f"{s.name}: {r.stdout}\n{r.stderr}"
