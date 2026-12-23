"""ID2 is Regular, Italic, Bold or Bold Italic: Bold from the word, Italic from the run's comparison
(DECISIONS.md, "Policy: Regular, Italic and Bold")."""

from __future__ import annotations

import pytest
from fontTools.fontBuilder import FontBuilder

from FontCore.core_name_policies import build_id1, id1_style
from FontCore.core_nameid_replacer_base import set_slope_decisions, short_style_name
from FontCore.core_slope_resolver import is_bold


def font(style="Regular", id17=None, fs=0x40, weight=400):
    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder([".notdef"])
    fb.setupNameTable({"familyName": "Probe", "styleName": style, **({"typographicSubfamily": id17} if id17 else {})})
    fb.setupCharacterMap({})
    fb.setupHorizontalMetrics({".notdef": (500, 0)})
    fb.setupOS2(fsSelection=fs, usWeightClass=weight)
    fb.setupPost()
    return fb.font


@pytest.fixture(autouse=True)
def no_decisions():
    yield
    set_slope_decisions({})


@pytest.mark.parametrize("stem, bold", [
    ("Probe-Bold", True), ("Probe-BoldItalic", True), ("Probe-BOLDITALIC", True), ("Probe-CondensedBold", True), ("Probe-BoldTurbo", True),
    ("Probe-Stencil-Italic-Bold", True), ("Probe-Semibold", False), ("Probe-SemiBoldItalic", False), ("Probe-Semi-Bold", False),
    ("Probe-Extrabold", False), ("Probe-CondensedXXBoldItalic", False), ("Probe-Black", False), ("ProbeBold-Light", False),
])
def test_bold_is_the_word_bold_and_not_a_flag_a_number_or_an_old_short_name(stem, bold):
    f = font("Regular" if bold else "Bold", fs=0x40 if bold else 0x20, weight=400 if bold else 700)
    assert is_bold(f, f"/x/{stem}.ttf") is bold


@pytest.mark.parametrize("own, bold", [({"id17": "Bold"}, True), ({"id17": "Semi Bold", "style": "Bold"}, False), ({"style": "Bold Italic"}, True)])
def test_the_style_name_says_bold_when_the_filename_names_no_weight(own, bold):
    assert is_bold(font(**own), "probebd.ttf") is bold


def test_the_filename_wins_over_an_old_style_name():
    assert not is_bold(font(id17="Bold"), "Probe-Semibold.ttf")


@pytest.mark.parametrize("decided, expected", [("italic", "Bold Italic"), ("upright", "Bold")])
def test_the_comparison_decides_italic_whatever_the_flag_and_the_name_say(decided, expected):
    set_slope_decisions({"/x/Probe-BoldItalic.ttf": decided})
    assert short_style_name(font("Bold Italic", fs=0x21), "/x/Probe-BoldItalic.ttf") == expected


@pytest.mark.parametrize("fs, expected", [(0x01, "Italic"), (0x40, "Regular")])
def test_a_font_left_for_a_person_keeps_its_setting(fs, expected):
    assert short_style_name(font(fs=fs), "/x/Probe-ThinItalic.ttf") == expected


def test_italic_stays_in_id1_when_id2_does_not_say_it():
    assert (id1_style("Light Italic"), id1_style("Light Italic", italic=False)) == ("Light", "Light Italic")
    assert id1_style("Regular Italic", italic=False) == "Italic"
    assert build_id1("Probe", None, "Bold Italic", None, italic=False) == "Probe Italic"
