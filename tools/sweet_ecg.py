"""Sweet Mode thought bubbles are NCER cell IDs in opcode CC, not Shift-JIS."""
import json

# The katakana bank includes a hole for Shift-JIS 837F.
JP = ("".join(chr(0x3041 + n) for n in range(83))
      + "".join(chr(0x30A1 + n - (n >= 63)) if n != 63 else "\0" for n in range(86))
      + "ー～！？…")
EMPTY = {77, 79, 80, 146, 161, 163, 164, 167, 168}
JP_IDS = {c: i for i, c in enumerate(JP) if i not in EMPTY}
# Map printable ASCII in code order, skipping NCER cells with no sprites.
EN_IDS = dict(zip(map(chr, range(32, 127)), (n for n in range(177) if n not in EMPTY)))
LIMIT = 38  # longest measured scrolling phrase in this game
COUNT = 4702


def decode(raw):
    if any(n >= len(JP) or n in EMPTY for n in raw):
        raise ValueError(f"unknown ECG cell in {raw.hex()}")
    return "".join(JP[n] for n in raw)


def encode(text):
    if not 1 <= len(text) <= LIMIT or "{" in text or "}" in text:
        raise ValueError(f"expected 1-{LIMIT} characters without control codes")
    try:
        return bytes(EN_IDS[c] for c in text)
    except KeyError as exc:
        raise ValueError(f"unsupported ECG character {exc}") from exc


def replacements(root, marker=False, qa_map=None):
    """Enable the shared alphabet only with complete data or a marker build."""
    qa_map = qa_map or {}
    result = {}
    count = 0
    for path in sorted((root / "ecg").rglob("*.json")):
        doc = json.loads(path.read_text(encoding="utf8"))
        spans = result.setdefault(doc["source"], {})
        for entry in doc["entries"]:
            count += 1
            en = qa_map.get(entry["id"], entry["en"])
            if not en:
                if not marker:
                    continue
                en = f"[ECG {count:04d}]"
            spans[entry["offset"]] = encode(en)
    if count != COUNT:
        raise ValueError(f"expected {COUNT} ECG entries, found {count}. Run tools/extract.py dump")
    return result if sum(map(len, result.values())) == COUNT else {}
