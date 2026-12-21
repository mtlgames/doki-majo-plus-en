"""Script bytecode parser for Doki Majo Plus (`_Data/Script/**/*.dat`).

Opcode sizes are the linear `Load()` sizes verified from ARM9 at 0x0205BBDC in phase 1;
the 11 dynamic opcodes are parsed explicitly. Every script file in the retail ROM parses
to exact EOF, so every byte is structurally accounted for.

`parse_file(path, data)` returns a list of text spans (dicts) in file-offset order:
    offset, length, kind ('msg' | 'msg_ex' | 'custom_name' | 'choice' | 'novel'),
    plus context: window_flag/flag, speaker_id, has_custom_name, cmd, sub_id,
    choice_index/choice_count.
`length` is the original byte length of the Shift-JIS text, and `offset` is the offset of
its first text byte in the NitroFS file.
"""
import struct

# opcode -> number of argument bytes (excluding the opcode byte itself)
FIXED = {
    0x00: 1, 0x01: 1, 0x04: 4, 0x05: 0, 0x06: 0, 0x07: 2,
    0x08: 2, 0x09: 3, 0x0A: 3, 0x0B: 4, 0x0C: 4, 0x0D: 5,
    0x0E: 5, 0x0F: 6, 0x10: 1, 0x11: 2, 0x12: 3, 0x13: 1,
    0x14: 1, 0x15: 1, 0x16: 1, 0x20: 1, 0x22: 3, 0x23: 0,
    0x25: 0, 0x26: 2, 0x27: 3, 0x28: 2, 0x29: 3, 0x2A: 3,
    0x2B: 3, 0x2C: 5, 0x2D: 5, 0x2E: 1, 0x2F: 1, 0x30: 1,
    0x31: 2, 0x32: 3, 0x33: 0, 0x34: 1, 0x35: 0, 0x36: 2,
    0x37: 2, 0x38: 3, 0x39: 6, 0x3D: 0, 0x3E: 1, 0x3F: 1,
    0x40: 2, 0x41: 2, 0x42: 4, 0x45: 0, 0x46: 1, 0x47: 3,
    0x48: 3, 0x49: 5, 0x4A: 0, 0x4B: 0, 0x4C: 2, 0x4E: 2,
    0x4F: 2, 0x50: 2, 0x51: 2, 0x52: 4, 0x53: 4, 0x54: 4,
    0x55: 4, 0x56: 0, 0x57: 0, 0x58: 0, 0x59: 0, 0x5A: 0,
    0x5B: 0, 0x5C: 1, 0x5D: 1, 0x5E: 0, 0x5F: 0, 0x60: 8,
    0x61: 2, 0x62: 4, 0x63: 1, 0x64: 1, 0x65: 9, 0x66: 1,
    0x67: 3, 0x68: 2, 0x69: 4, 0x6A: 3, 0x6B: 0, 0x6C: 1,
    0x6D: 2, 0x6E: 2, 0x6F: 1, 0x70: 6, 0x71: 1, 0x72: 0,
    0x73: 2, 0x74: 2, 0x75: 2, 0x76: 3, 0x77: 2, 0x78: 5,
    0x79: 1, 0x7A: 1, 0x7D: 1, 0x7E: 2, 0x7F: 0, 0x80: 2,
    0x81: 5, 0x82: 0, 0x83: 0, 0x84: 1, 0x85: 1, 0x86: 0,
    0x87: 4, 0x88: 2, 0x8B: 2, 0x8E: 1, 0x8F: 5, 0x90: 5,
    0x91: 5, 0x92: 5, 0x93: 11, 0x94: 11, 0x95: 2, 0x96: 2,
    0x97: 1, 0x98: 0, 0x99: 1, 0x9A: 3, 0x9B: 3, 0x9C: 3,
    0x9F: 1, 0xA0: 2, 0xA1: 2, 0xA3: 1, 0xA4: 1, 0xA6: 2,
    0xA7: 3, 0xA8: 3, 0xA9: 3, 0xAA: 2, 0xAB: 2, 0xAC: 1,
    0xAD: 0, 0xAE: 1, 0xAF: 0, 0xB0: 0, 0xB1: 0, 0xB2: 0,
    0xB3: 1, 0xB4: 2, 0xB5: 2, 0xB6: 4, 0xB7: 6, 0xB8: 2,
    0xB9: 4, 0xBA: 3, 0xBB: 5, 0xBC: 5, 0xBD: 5, 0xBE: 5,
    0xBF: 5, 0xC0: 2, 0xC1: 2, 0xC2: 2, 0xC3: 1, 0xC4: 5,
    0xC5: 1, 0xC6: 1, 0xC7: 8, 0xC8: 3, 0xC9: 1, 0xCB: 0,
    0xCD: 1, 0xCE: 1, 0xD0: 1, 0xD1: 0, 0xD2: 1, 0xD3: 1,
    0xD4: 4, 0xD5: 2, 0xD6: 2, 0xD7: 2, 0xD8: 2, 0xD9: 1,
    0xDA: 2, 0xDB: 4, 0xDC: 2, 0xDD: 0, 0xDE: 0, 0xDF: 5,
    0xE0: 2, 0xE1: 3, 0xE2: 1, 0xE3: 5, 0xE4: 0, 0xE5: 1,
    0xE6: 1,
}

DYNAMIC = {0x02, 0x03, 0x3A, 0x3C, 0x8A, 0x8C, 0x8D, 0xA2, 0xCA, 0xCC, 0xCF}


def _u8(data, pos, end, what):
    if pos >= end:
        raise ValueError(f"truncated {what} at {pos:#x}")
    return data[pos]


def _need(pos, n, end, what):
    if pos + n > end:
        raise ValueError(f"truncated {what} at {pos:#x} (need {n}, end {end:#x})")


def _parse_if_box(data, pos, end):
    cnt = _u8(data, pos, end, "if-box count")
    pos += 1
    if cnt == 0:
        return pos
    if cnt > 1:
        _need(pos, cnt - 1, end, "if-box ops")
        pos += cnt - 1
    for _ in range(cnt):
        ctype = _u8(data, pos, end, "if-box type")
        pos += 1
        if ctype == 0:
            pos = _parse_if_box(data, pos, end)
        else:
            _need(pos, 7, end, "if-box child")
            pos += 7
    return pos


def parse_stream(data, pos, end, spans, sub_id=None, *, include_ecg=False):
    """Parse one regular script stream starting at `pos`; append text spans; return end offset."""
    _need(pos, 2, end, "command count")
    count = struct.unpack_from("<H", data, pos)[0]
    pos += 2
    for idx in range(count):
        op = _u8(data, pos, end, f"opcode (cmd {idx}/{count})")
        pos += 1
        if op in FIXED:
            n = FIXED[op]
            _need(pos, n, end, f"args of op 0x{op:02X}")
            pos += n
        elif op == 0x02:  # CScriptIf
            _need(pos, 3, end, "CScriptIf header")
            pos += 3
            pos = _parse_if_box(data, pos, end)
        elif op in (0x03, 0xCF):  # CScriptMsg / CScriptMsgEx
            _need(pos, 3, end, "CScriptMsg header")
            wflag, spk, has_name = data[pos], data[pos + 1], data[pos + 2]
            pos += 3
            if has_name == 1:
                nlen = _u8(data, pos, end, "custom name length")
                pos += 1
                _need(pos, nlen, end, "custom name")
                spans.append({
                    "offset": pos, "length": nlen, "kind": "custom_name",
                    "window_flag": wflag, "speaker_id": spk, "cmd": idx, "sub_id": sub_id,
                })
                pos += nlen
            tlen = _u8(data, pos, end, "msg length")
            pos += 1
            _need(pos, tlen, end, "msg text")
            spans.append({
                "offset": pos, "length": tlen,
                "kind": "msg" if op == 0x03 else "msg_ex",
                "window_flag": wflag, "speaker_id": spk,
                "has_custom_name": has_name == 1, "cmd": idx, "sub_id": sub_id,
            })
            pos += tlen
            if op == 0xCF:
                _need(pos, 1, end, "CScriptMsgEx extra flag")
                pos += 1
        elif op == 0x3A:  # CScriptChoice
            cnt = _u8(data, pos, end, "choice count")
            pos += 1
            if cnt:
                _need(pos, cnt, end, "choice target labels")
                pos += cnt
                for ci in range(cnt):
                    clen = _u8(data, pos, end, "choice length")
                    pos += 1
                    _need(pos, clen, end, "choice text")
                    spans.append({
                        "offset": pos, "length": clen, "kind": "choice",
                        "choice_index": ci, "choice_count": cnt, "cmd": idx, "sub_id": sub_id,
                    })
                    pos += clen
        elif op == 0x3C:  # CScriptRandJump
            cnt = _u8(data, pos, end, "randjump count")
            pos += 1
            _need(pos, cnt, end, "randjump labels")
            pos += cnt
        elif op == 0x8A:  # CScriptCalculate
            _need(pos, 3, end, "calculate header")
            cnt = data[pos + 2]
            _need(pos + 3, cnt * 7, end, "calculate entries")
            pos += 3 + cnt * 7
        elif op == 0x8C:  # CScriptSwitch
            _need(pos, 4, end, "switch header")
            cnt = data[pos + 3]
            _need(pos + 4, cnt * 4, end, "switch entries")
            pos += 4 + cnt * 4
        elif op == 0x8D:  # CScriptChangeReaction
            cnt = _u8(data, pos, end, "reaction count")
            pos += 1
            _need(pos, cnt, end, "reaction entries")
            pos += cnt
        elif op == 0xA2:  # CScriptSetSearchCharaIcon
            cnt = _u8(data, pos, end, "search icon count")
            pos += 1
            _need(pos, cnt, end, "search icon entries")
            pos += cnt
        elif op == 0xCA:  # CScriptNovel
            _need(pos, 4, end, "novel header")
            flag, spk = data[pos], data[pos + 1]
            tlen = struct.unpack_from("<H", data, pos + 2)[0]
            pos += 4
            _need(pos, tlen, end, "novel text")
            spans.append({
                "offset": pos, "length": tlen, "kind": "novel",
                "flag": flag, "speaker_id": spk, "cmd": idx, "sub_id": sub_id,
            })
            pos += tlen
        elif op == 0xCC:  # CScriptSetSweetAkujiVoice
            mode = _u8(data, pos, end, "sweet voice mode")
            pos += 1
            if mode == 0:
                _need(pos, 1, end, "sweet voice arg")
                pos += 1
            else:
                cnt = _u8(data, pos, end, "sweet voice count")
                pos += 1
                _need(pos, cnt, end, "sweet voice entries")
                if include_ecg:
                    spans.append({"offset": pos, "length": cnt, "kind": "sweet_ecg",
                                  "cmd": idx, "sub_id": sub_id})
                pos += cnt
        else:
            raise ValueError(f"unknown opcode 0x{op:02X} at {pos - 1:#x} (cmd {idx}/{count})")
    if pos != end:
        raise ValueError(f"stream ended at {pos:#x}, expected {end:#x}")
    return pos


def is_pack(path):
    return "/Trial/PackScript" in path.replace("\\", "/")


def parse_file(path, data, *, include_ecg=False):
    """Parse a script NitroFS file; return its text spans in file-offset order."""
    spans = []
    if is_pack(path):
        _need(0, 2, len(data), "pack count")
        scount = struct.unpack_from("<H", data, 0)[0]
        pos = 2
        for si in range(scount):
            _need(pos, 4, len(data), f"pack entry {si}")
            slen, sid = struct.unpack_from("<HH", data, pos)
            pos += 4
            end = pos + slen
            if end > len(data):
                raise ValueError(f"pack entry {si} overruns file ({end:#x} > {len(data):#x})")
            parse_stream(data, pos, end, spans, sub_id=sid, include_ecg=include_ecg)
            pos = end
        if pos != len(data):
            raise ValueError(f"pack ended at {pos:#x}, expected {len(data):#x}")
    else:
        parse_stream(data, 0, len(data), spans, include_ecg=include_ecg)
    return spans
