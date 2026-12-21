"""Numbered drafts must map to exactly one English line per requested row."""
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import translate_queue as queue


def test_parse_preserves_layout_and_ignores_notes():
    answer = "81| {br}{xoff:15}*Smack!*\nNEW TERM: くま太郎 -> Kumataro"
    assert queue.parse(answer, [81]) == {81: " {br}{xoff:15}*Smack!*"}


@pytest.mark.parametrize("answer", ["1|One", "1|One\n1|Two", "1|One\n2|Two\n3|Three"])
def test_parse_rejects_bad_coverage(answer):
    with pytest.raises(ValueError):
        queue.parse(answer, [1, 2])


def test_context_interleaves_thoughts_with_their_dialogue(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for folder, entries in [
        ("script", '[{"id":"s:a:01","jp":"A","en":"","offset":1},'
                   '{"id":"s:a:03","jp":"C","en":"","offset":3}]'),
        ("ecg", '[{"id":"s:a:02","jp":"B","en":"","offset":2}]'),
    ]:
        target = Path("script", folder, "a.json")
        target.parent.mkdir(parents=True)
        target.write_text('{"entries":' + entries + '}', encoding="utf8")
    assert queue.context([["s:a:02"]]).splitlines() == ["a", "01 A ", "02 B ", "03 C "]
