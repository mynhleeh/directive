"""Unit tests for the shared KTCT syllabus table and noise-filtered keyword extractor (ktct_syllabus)."""

from __future__ import annotations

from collections import Counter

import pytest

import ktct_syllabus as s


def test_real_syllabus_has_121_units_by_chapter():
    units = s.load_units()
    assert len(units) == 121
    per_chapter = dict(sorted(Counter(u["chapter"] for u in units).items()))
    assert per_chapter == {1: 28, 2: 21, 3: 25, 4: 21, 5: 12, 6: 14}
    c6 = [u for u in units if u["chapter"] == 6 and u["unit_id"] == "P1-K1"][0]
    joined = " ".join(c6["keywords"]).lower()
    assert "cách mạng công nghiệp" in joined or "cmcn" in joined


def test_keywords_drop_noise_and_expand_acronyms():
    kws = s.unit_keywords("Khái niệm & vai trò NSLĐ, CĐLĐ và lượng giá trị")
    joined = " | ".join(kws).lower()
    assert "khái niệm" not in kws and "vai trò" not in kws
    assert "năng suất lao động" in joined and "cường độ lao động" in joined
    assert all(len(k.split()) >= 2 for k in kws)


def test_keywords_split_comparison_titles_and_strip_math():
    kws = s.unit_keywords("Tư bản bất biến $c$ vs. khả biến $v$")
    assert "tư bản bất biến" in kws and "khả biến" in kws
    assert all("$" not in kw for kw in kws)


def test_parse_unit_ref_variants():
    assert s.parse_unit_ref("C3 P1-K5", None) == (3, "P1-K5")
    assert s.parse_unit_ref("P2-K1", 4) == (4, "P2-K1")
    with pytest.raises(ValueError):
        s.parse_unit_ref("P2-K1", None)
    with pytest.raises(ValueError):
        s.parse_unit_ref("bogus", 1)


def test_en_dash_separates_keyword_phrases():
    assert s.unit_keywords("NSLĐ – CĐLĐ") == ["năng suất lao động", "cường độ lao động"]
