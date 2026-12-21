"""Phase 6 requires an explicit disposition even outside the redraw table."""
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_translation import check_survey


SURVEY = (ROOT / "docs/re/graphics.md").read_text(encoding="utf8")
DECISIONS = (ROOT / "docs/decisions.md").read_text(encoding="utf8")


def test_survey():
    check_survey(SURVEY, DECISIONS)


@pytest.mark.parametrize("addition", [
    "| Confirmation | `_Data/UI.NCBR` | 1 | はい / いいえ | redraw |",
    "- Investigate Japanese buttons in `_Data/UI.NCBR`.",
    "| E8 | Prompt | `_Data/UI.NCBR` | 1 | **no text** | Pending investigation |",
    "| E8 | Prompt | `_Data/UI.NCBR` | 1 | **already English** | はい |",
    "| L2 | Gate | `_Data/UI.NCBR` | 1 | **keep Japanese logo (D5)** | plaque |",
])
def test_unresolved_asset(addition):
    with pytest.raises(ValueError):
        check_survey(SURVEY + "\n" + addition, DECISIONS)


def test_logo_ruling_and_paths():
    with pytest.raises(ValueError, match="D5"):
        check_survey(SURVEY, "")
    with pytest.raises(ValueError, match="D5"):
        check_survey(SURVEY.replace("MainTitle01_00.NCBR", "Extra.NCBR"), DECISIONS)
