"""Phase 6 batches adapter tests: the Doki Majo Plus {token}/VWF-pixel wiring of tools/batches.py.

These pin the adapter to tools/check_boxes.py (the Phase 5 width gate) so the two gates cannot drift:
needs_english coverage over the whole script, pixel/line/byte budgets, and control-code handling.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import batches  # noqa: E402


def test_save_slot_columns():
    for key, text, px in (("F950", "Final Chapter", 65), ("F958", "Chapter %s", 48),
                          ("F960", "Day %s%s", 33), ("F984", "After School", 61)):
        entry = {"id": "a:0215" + key, "box": "arm9_rodata"}
        assert batches.width(text, entry) == px
        assert not batches.width_problems(entry, text)
        assert batches.width_problems(entry, text + " Extra")


def test_needs_english_coverage():
    entries = [e for _, _, es in batches.docs() for e in es]
    assert len(entries) == 71421 + 4702
    assert sum(e["box"] == "sweet_ecg" for e in entries) == 4702
    queued = [e for e in entries if batches.needs_english(e)]
    # Everything except the 130 non-displayed gallery_title dev comments and already-ASCII JP.
    assert all(e.get("box") != "gallery_title" for e in queued)
    gallery = [e for e in entries if e.get("box") == "gallery_title"]
    assert len(gallery) == 130 and not any(batches.needs_english(e) for e in gallery)
    # ARM9 fullwidth digits/symbols are queued (they need ASCII conversion), pure ASCII is not.
    assert batches.needs_english({"jp": "０", "en": "", "box": "arm9_rodata"})
    assert batches.needs_english({"jp": "第%s話", "en": "", "box": "arm9_rodata"})
    assert not batches.needs_english({"jp": "BGM", "en": "", "box": "script_msg"})
    assert not batches.needs_english({"jp": "{br}", "en": "", "box": "script_msg"})


def test_translation_placeholder():
    entry = {"jp": "そうだね", "en": "", "box": "script_msg"}
    for text in ("undefined", "{c_p6}undefined{c_def}"):
        assert "missing translation (literal undefined)" in batches.problems(entry, text, [])
    assert not batches.problems(entry, "It's undefined.", [])


def test_glossary_search_keeps_boundaries_and_joined_terms():
    assert batches.has_term("赤井 / まほ", "赤井まほ")
    assert not batches.has_term("タイミング", "ミン")
    assert batches.has_term("タイミング、ミン", "ミン")
    assert batches.has_term("前の行\n声", "=声")
    assert not batches.has_term("声をかける", "=声")


def test_ecg_uses_cells_without_controls():
    entry = {"box": "sweet_ecg"}
    assert not batches.width_problems(entry, "W" * 38)
    assert batches.width_problems(entry, "i" * 39)
    assert batches.width_problems(entry, "Wait{br}what?")
    assert batches.width("XX", entry) == 32


def test_width_gate_matches_check_boxes_budgets():
    rules = batches._box_rules()
    assert rules["script_msg"]["px_max"] == 216 and rules["script_msg"]["line_bytes"] == 55
    assert rules["arm9_yesno"]["px_max"] == 60 and rules["arm9_yesno"]["max_bytes"] == 31
    entry = {"jp": "はい", "en": "", "box": "script_msg"}
    assert batches.width_problems(entry, "Short.") == []
    long_line = "This English line is deliberately far too wide for the dialogue box to hold."
    assert any("216px" in p for p in batches.width_problems(entry, long_line))
    assert any("line limit" in p for p in batches.width_problems(entry, "One.{br}Two.{br}Three.{br}Four."))
    # {iconN} costs 12px and {var:...} costs 12px (check_boxes.py): a nameplate line of icons overflows 90px.
    name = {"jp": "x", "en": "", "box": "script_name"}
    assert batches.width_problems(name, "{icon0}" * 8) != []
    # item_caption: {br} is a colour switch, only {nl} breaks lines (4 lines max, 186px).
    item = {"jp": "x", "en": "", "box": "item_caption"}
    assert batches.width_problems(item, "Title{br}{nl}Body line.") == []
    assert any("line limit" in p for p in batches.width_problems(item, "A{nl}B{nl}C{nl}D{nl}E"))


def test_arm9_entries_classify_to_measured_groups():
    arm9 = next(es for p, _, es in batches.docs() if p.name == "rodata.json")
    for e in arm9:
        grp = batches._group(e)
        assert grp in batches._box_rules(), (e["id"], grp)
    assert batches._group({"id": "a:0215F078", "box": "arm9_rodata"}) == "arm9_yesno"
    assert batches._group({"id": "a:0215F950", "box": "arm9_rodata"}) == "arm9_save_slot_ch"


def test_control_codes_and_honorifics():
    terms = batches.glossary()
    entry = {"jp": "まほ様！{icon1}", "en": "", "box": "script_msg"}
    probs = batches.problems(entry, "Oh, Maho!", terms)
    assert any("control codes differ" in p for p in probs)  # {icon1} dropped
    assert any("honorific" in p for p in probs)  # 様 after a glossary name needs -sama
    assert batches.problems(entry, "Oh, Maho-sama!{icon1}", terms) == []
    # Required control codes must preserve exact order as well as count (glossary.md).
    icon_entry = {"jp": "カメラ{icon1}{icon0}{icon0}", "en": "", "box": "script_msg"}
    assert batches.problems(icon_entry, "A camera{icon1}{icon0}{icon0}", []) == []
    reordered = batches.problems(icon_entry, "A camera{icon0}{icon0}{icon1}", [])
    assert any("control codes differ" in p for p in reordered)
    entry2 = {"jp": "彼の番号{var:0115}", "en": "", "box": "script_msg"}
    assert any("ordinal" in p for p in batches.problems(entry2, "His number is {var:0115}th.", terms))
    assert batches.problems(entry2, "His number is No. {var:0115}.", terms) == []
    assert batches.problems({"jp": "お客様", "box": "script_msg"}, "Customers", terms) == []


def test_check_runner_runs_lint_without_work_tl(tmp_path, monkeypatch):
    """tools/check.py must run batches.py lint and propagate failure even when work/tl is absent."""
    import check
    import pytest

    tools_dir = tmp_path / "tools"
    tools_dir.mkdir()
    log = tmp_path / "ran.txt"
    (tools_dir / "batches.py").write_text(
        "import os, pathlib, sys\n"
        f"pathlib.Path({str(log)!r}).write_text(' '.join(sys.argv[1:]), encoding='utf-8')\n"
        "sys.exit(int(os.environ['STUB_LINT_RC']))\n",
        encoding="utf-8",
    )
    (tools_dir / "check_boxes.py").write_text("import sys; sys.exit(0)\n", encoding="utf-8")
    (tools_dir / "romdiff.py").write_text("import sys; sys.exit(0)\n", encoding="utf-8")

    monkeypatch.setattr(check, "ROOT", tmp_path)
    assert not (tmp_path / "work" / "tl").exists()

    monkeypatch.setenv("STUB_LINT_RC", "1")
    with pytest.raises(SystemExit) as exc:
        check.main()
    assert exc.value.code == 1
    assert log.read_text(encoding="utf-8") == "lint"

    log.unlink()
    monkeypatch.setenv("STUB_LINT_RC", "0")
    with pytest.raises(SystemExit) as exc:
        check.main()
    assert exc.value.code == 0
    assert log.read_text(encoding="utf-8") == "lint"


def test_whole_entry_glossary_keys(tmp_path, monkeypatch):
    terms = batches.glossary()
    label = {"jp": "声", "box": "script_msg"}
    assert batches.problems(label, "Voice", terms) == []
    assert any("Voice" in s for s in batches.problems(label, "Noise", terms))
    choice = {"jp": "声をかけてみよう", "box": "script_msg"}
    assert batches.problems(choice, "Go talk to her", terms) == []
    monkeypatch.setattr(batches, "ROOT", tmp_path)
    (tmp_path / "build").mkdir()
    batches.write_terms("labels", [choice["jp"], label["jp"]], terms)
    assert "声\tVoice\n" in (tmp_path / "build/terms_labels.txt").read_text(encoding="utf8")


def test_embedded_terms_do_not_hide_standalone_occurrences():
    for short, compound in (("キモ", "キモ悪"), ("キモ", "キモい"), ("メイドさん", "あやメイドさん")):
        assert not batches.has_term(compound, short)
        assert batches.has_term(compound + "、" + short, short)
        assert batches.has_term(compound, compound)


def test_refresh_terms_keeps_drafts_untouched(tmp_path, monkeypatch):
    monkeypatch.setattr(batches, "ROOT", tmp_path)
    monkeypatch.setattr(batches, "TL", tmp_path)
    (tmp_path / "b027.tsv").write_text("id\t\tscript_msg\tlimit\t天使の書\n", encoding="utf8")
    draft = tmp_path / "b027.out.tsv"
    draft.write_bytes(b"id\tDraft\n")
    batches.refresh_terms()
    terms = (tmp_path / "build/terms_b027.txt").read_text(encoding="utf8")
    assert "天使の書\tAngel's Book\n" in terms
    assert draft.read_bytes() == b"id\tDraft\n"


def test_typewriter_line_byte_boundaries_dialogue_and_novel():
    """CMsgWindow line buffers are 56B (55B + NUL), and ARM9 copies 2B {br} into the preceding buffer."""
    import check_boxes

    en_tbl = batches._en_table()
    rules = check_boxes.load_box_rules()
    widths = check_boxes.load_widths()

    for box in ("script_msg", "script_novel"):
        entry = {"id": f"test:{box}", "jp": "テスト", "en": "", "box": box}
        # 53B before {br} + 2B {br} = 55B stored (fits), followed by 55B last line (fits; 'i' is 3px -> 165px <= 216px)
        ok_text = ("i" * 53) + "{br}" + ("i" * 55)
        assert batches.width_problems(entry, ok_text) == []
        assert check_boxes.check_entry_fit(entry, ok_text, rules, widths, en_tbl) == []

        # 54B before {br} + 2B {br} = 56B stored -> wipes trailing NUL (must fail)
        bad_before_br = ("i" * 54) + "{br}ok"
        assert any("line limit" in p for p in batches.width_problems(entry, bad_before_br))
        assert any("line limit" in p for p in check_boxes.check_entry_fit(entry, bad_before_br, rules, widths, en_tbl))

        # 56B on last line -> overflows 55B buffer (must fail in both dialogue and novel)
        bad_last = "i" * 56
        assert any("line limit" in p for p in batches.width_problems(entry, bad_last))
        assert any("line limit" in p for p in check_boxes.check_entry_fit(entry, bad_last, rules, widths, en_tbl))


def test_joined_prompt_budgets():
    """Runtime-joined ARM9 prompts (Free Sweet reset, Free Battle/Sweet confirm) enforce pixel & byte limits."""
    reset_entry = {"id": "a:0217AB18", "jp": "との歩みをやり直しますか？", "en": "", "box": "arm9_rodata"}
    assert batches.width_problems(reset_entry, " -- restart your path?") == []
    # Previous 145px suffix pushes 5 heroines over 200px (Merry Watabiki -> 220px)
    over = batches.width_problems(reset_entry, " -- restart your shared path?")
    assert len(over) == 5 and all("sweet_reset" in p and "200px" in p for p in over)

    # Free Sweet reset heroine name buffer is 16 bytes (15B + NUL at 0x021527F4..0x02152808)
    heroine = {"id": "a:0217A924", "jp": "綿引メリー", "en": "", "box": "arm9_rodata"}
    assert batches.width_problems(heroine, "Merry Watabiki") == []
    assert batches.width_problems(heroine, "i" * 15) == []
    assert any("15B" in p for p in batches.width_problems(heroine, "i" * 16))

    # Free Battle confirm (%s into "Against %s+:" max 123px)
    fb_member = {"id": "t:FreeBattleMember:0000", "jp": "相手", "en": "", "box": "free_battle_member"}
    assert batches.width_problems(fb_member, "Merry Watabiki") == []
    assert any("fb_confirm" in p for p in batches.width_problems(fb_member, "Merry Watabiki!"))

    # Free Sweet confirm (%s into "Visit %s:" max 123px)
    room = {"id": "t:SweetSelect:0164", "jp": "イブ先生の家", "en": "", "box": "sweet_room_name"}
    assert batches.width_problems(room, "Eve-sensei's House") == []
    assert any("sweet_confirm" in p for p in batches.width_problems(room, "Eve-sensei's House!!"))


def test_control_token_restrictions_and_embedded_terminators():
    """Reject {end}, {cr}, and box-invalid line controls while preserving item_caption colour switches."""
    import check_boxes

    en_tbl = batches._en_table()
    rules = check_boxes.load_box_rules()
    widths = check_boxes.load_widths()

    dlg = {"id": "s:test:0000", "jp": "テスト", "en": "", "box": "script_msg"}
    for bad in ("Hi{end} there.", "Hi{cr} there.", "Hi{br}No{br}Yes{nl}More."):
        assert batches.problems(dlg, bad, []), f"batches.problems should reject {bad!r}"
        assert check_boxes.check_entry_fit(dlg, bad, rules, widths, en_tbl), f"check_boxes should reject {bad!r}"

    # item_caption keeps {br} (1B 01 colour switch), {c_def} (1B 02), and {nl} (newline), but rejects {end}/{cr}
    item = {"id": "t:ItemCaption_00:0000", "jp": "アイテム", "en": "", "box": "item_caption"}
    assert batches.problems(item, "{br}Title{c_def}{nl}Body line.", []) == []
    assert check_boxes.check_entry_fit(item, "{br}Title{c_def}{nl}Body line.", rules, widths, en_tbl) == []
    assert batches.problems(item, "Title{end}Body", [])
    assert batches.problems(item, "Title{cr}Body", [])

    # arm9_dialog_bar allows {nl} only, never {br} or {end}
    bar = {"id": "a:0215F438", "jp": "エラー", "en": "", "box": "arm9_rodata"}
    assert batches.problems(bar, "Line one.{nl}Line two.", []) == []
    assert batches.problems(bar, "Line one.{br}Line two.", [])
    assert batches.problems(bar, "Line one.{end}Line two.", [])
