"""Phase 3 identity build: rebuilding the dump with no edits is byte-identical to the original ROM."""
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORIG = ROOT / "rom" / "Doki Majo Plus (Japan).nds"


def test_identity_build(tmp_path):
    built_path = tmp_path / "identity.nds"
    r = subprocess.run(
        [sys.executable, "-X", "utf8", str(ROOT / "build.py"), "--identity", "--out", str(built_path)],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert r.returncode == 0, f"{r.stdout}\n{r.stderr}"
    orig = ORIG.read_bytes()
    built = built_path.read_bytes()
    assert len(built) == len(orig), f"size {len(built):#x} != {len(orig):#x}"
    assert built == orig, "rebuilt ROM differs from the original dump"
    assert hashlib.sha1(built).hexdigest() == hashlib.sha1(orig).hexdigest()
