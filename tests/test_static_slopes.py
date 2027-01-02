"""Static fonts: the comparison with an upright of the family decides, or the name and the lean together when there is none."""

import pytest

from FontCore.core_slope_resolver import _STATIC_WORD, _split_name, FontEvidence, family_key, filename_slope, gather_evidence, italic_links, resolve_slopes, weight_order_notes, width_number, width_order_notes


def ev(name, lean, clean=True, folder="f", weight=(400, 5), names=None):
    path = f"/{folder}/{name}.otf"
    head, _, style = name.partition("-")
    return FontEvidence(path=path, key=family_key(path), static=True, signed=lean, clean=clean, named=bool(_STATIC_WORD.search(style)),
                        names=names or (_split_name(head, style),), weight=weight)


def decide(*fonts):
    return {d.path.split("/")[-1][:-4]: d for d in resolve_slopes(fonts, [])}


@pytest.mark.parametrize("word, lean", [("Turbo", -8), ("Back", 6), ("Left", 20), ("Adagio", -8), ("Italique", -9)])
def test_a_cut_that_leans_from_its_upright_is_italic_whatever_it_is_called(word, lean):
    d = decide(ev("Probe-Bold", 0.0), ev(f"Probe-Bold{word}", lean))
    assert d[f"Probe-Bold{word}"].slope == "italic" and d["Probe-Bold"].slope == "upright"
    assert d["Probe-Bold"].role == "pair"


def test_the_pair_is_found_when_every_font_has_its_own_folder():
    d = decide(ev("Probe-Regular", 0.0, folder="a"), ev("Probe-RegularItalic", -9, folder="b"))
    assert d["Probe-RegularItalic"].slope == "italic" and d["Probe-Regular"].partner


def test_the_pair_in_the_same_folder_comes_first():
    d = decide(ev("Probe-Bold", 0.0, folder="a"), ev("Probe-Bold", -1.5, folder="b"), ev("Probe-BoldItalic", -9, folder="b"))
    assert d["Probe-BoldItalic"].partner == "/b/Probe-Bold.otf"


def test_a_script_and_a_family_with_one_shared_lean_are_regular():
    d = decide(ev("Probe-Regular", -25), ev("Probe-Bold", -25, weight=(700, 5)), ev("Doodad-Script", -18))
    assert all(x.slope == "upright" and x.role == "lone" and not x.review for x in d.values())


def test_with_no_upright_in_the_run_the_name_and_the_lean_must_agree():
    d = decide(ev("Probe-LightItalic", -12), ev("Probe-BoldItalic", 12), ev("Gadget-Italic", 0.0), ev("Widget-Italic", None))
    assert [d[k].slope for k in ("Probe-LightItalic", "Probe-BoldItalic", "Gadget-Italic", "Widget-Italic")] == ["italic", "italic", "upright", "upright"]
    assert "hardly lean" in d["Gadget-Italic"].reasons[-1] and "can't be measured" in d["Widget-Italic"].reasons[-1]


@pytest.mark.parametrize("fonts, noted", [
    ({"Regular": 400, "Medium": 500, "Bold": 700}, None),
    ({"Regular": 400, "Medium": 400}, "Probe-Medium.otf has weight number 400, and the lighter Probe-Regular.otf has 400"),
    ({"SemiBold": 600, "Bold": 400}, "Probe-Bold.otf has weight number 400, and the lighter Probe-SemiBold.otf has 600"),
    ({"Thin": 250, "Extralight": 200}, None),  # families disagree about which is lighter
    ({"Regular": 400, "CondensedBold": 300}, None),  # another width
    ({"Black": 900, "Extrablack": 900}, None),  # 900 is the usual top
    ({"Heavy": 100, "Book": 900}, None),  # no clear place in the order
])
def test_weight_numbers_that_are_out_of_order_are_listed(fonts, noted):
    assert weight_order_notes([ev(f"Probe-{k}", 0.0, weight=(w, 5)) for k, w in fonts.items()]) == ([noted] if noted else [])


@pytest.mark.parametrize("name, stored, number", [
    ("Probe-Condensed", 5, 3), ("Probe-CondensedBold", 5, 3), ("Probe-SemiCondensedBold", 5, 4), ("Probe-Semicondensed~001", 5, 4),
    ("Probe-UltraCondensedLight", 5, 1), ("Probe-ExtendedItalic", 5, 7), ("Probe-ExtraExpanded", 5, 8),
    ("Probe-ExtraBoldCondensed", 5, 3),  # Extra belongs to Bold
    ("Probe-Condensed", 2, 2),  # someone chose 2
    ("Probe-XXCondensed", 5, 5), ("Probe-Narrow", 5, 5), ("Probe-Wide", 5, 5),  # not OpenType's words
    ("ProbeCondensed-Bold", 5, 5), ("Probe-Bold", 5, 5),  # part of the family name, or no width
    ("Probe-Condensed", 0, 3), ("Probe-Bold", 0, 5), ("Probe-Narrow", 65529, 5),  # not widths
    ("Probe-Bold", 1, 1), ("Probe-Bold", 9, 9),
])
def test_a_standard_width_word_gives_its_number_to_a_font_that_still_says_normal(name, stored, number):
    assert width_number(f"/f/{name}.otf", stored) == number


@pytest.mark.parametrize("fonts, noted", [
    ({"Condensed": 3, "Regular": 5, "Extended": 7}, None),
    ({"Narrow": 5, "Regular": 5}, "Probe-Regular.otf has width number 5, and the narrower Probe-Narrow.otf has 5"),
    ({"WideBold": 3, "Bold": 5}, "Probe-WideBold.otf has width number 3, and the narrower Probe-Bold.otf has 5"),
    ({"Compressed": 3, "Condensed": 3}, None),  # families disagree about which is narrower
    ({"Narrow": 5, "Bold": 5}, None),  # another weight
])
def test_width_numbers_that_are_out_of_order_are_listed(fonts, noted):
    assert width_order_notes([ev(f"Probe-{k}", 0.0, weight=(400, w)) for k, w in fonts.items()]) == ([noted] if noted else [])


@pytest.mark.parametrize("slants, linked", [
    ({"LightItalic": -9, "LightOblique": -9}, "LightItalic"),
    ({"LightReverseSlant": 9}, "LightReverseSlant"),  # the only one
    ({"LightUltraSlant": -30, "LightSlant": -9, "LightReverseSlant": 9, "LightSuperSlant": -20, "LightSuperReverseSlant": 20}, "LightSlant"),
    ({"Light45Slanted": -45, "Light15Slanted": -15, "LightNegative15Slanted": 15}, "Light15Slanted"),  # the least forward lean
    ({"LightReverseSlant": 9, "LightSuperReverseSlant": 20}, None),  # none leans forward
    ({"LightUprightItalic": -9}, None),
    ({"MediumSlant": -9}, None),  # its own upright isn't there
])
def test_one_italic_of_each_upright_is_linked_to_it(slants, linked):
    fonts = [ev("Probe-Light", 0.0), *(ev(f"Probe-{k}", v) for k, v in slants.items())]
    links = italic_links(fonts, resolve_slopes(fonts, []))
    assert links == ({f"/f/Probe-{linked}.otf": "/f/Probe-Light.otf"} if linked else {})


def test_roman_and_regular_each_link_their_own_italic():
    fonts = [ev(f"Probe-{k}", v) for k, v in {"Roman": 0.0, "Regular": 0.0, "RomanOblique": -9, "RegularOblique": -9}.items()]
    assert italic_links(fonts, resolve_slopes(fonts, [])) == {f"/f/Probe-{k}Oblique.otf": f"/f/Probe-{k}.otf" for k in ("Roman", "Regular")}


def test_another_weight_of_the_family_can_show_that_an_italic_leans():
    d = decide(ev("Probe-Regular", 0.0), ev("Probe-LightItalic", -12, weight=(300, 5)))
    assert d["Probe-LightItalic"].slope == "italic"


def test_an_italic_with_upright_letters_is_italic_beside_its_upright():
    assert decide(ev("Probe-Bold", 0.0), ev("Probe-BoldItalic", 0.0))["Probe-BoldItalic"].slope == "italic"


def test_swapped_names_are_left_for_a_person():
    d = decide(ev("Probe-Thin", -12), ev("Probe-ThinItalic", 0.0))
    assert all(x.role == "swap" and x.review and x.partner for x in d.values())


def test_a_swash_that_only_looks_slanted_stays_regular():
    d = decide(ev("Probe-Regular", 0.0), ev("Probe-Swash", -40, clean=False))["Probe-Swash"]
    assert d.slope == "upright" and "clear slant" in d.reasons[0]


def test_in_a_family_of_several_leans_the_most_upright_is_the_regular():
    d = decide(ev("Probe-Regular", -6), ev("Probe-Slanted", -15), ev("Probe-Steep", -24))
    assert {k: x.slope for k, x in d.items()} == {"Probe-Regular": "upright", "Probe-Slanted": "italic", "Probe-Steep": "italic"}


def test_the_italic_word_can_come_before_the_weight():
    d = decide(ev("Probe-Stencil-Bold", 0.0), ev("Probe-Stencil-Italic-Bold", -8))
    assert d["Probe-Stencil-Italic-Bold"].slope == "italic"


def test_a_heavier_weight_is_not_a_slanted_cut():
    assert decide(ev("Probe-Regular", 0.0), ev("Probe-Bold", 4.0, weight=(700, 5)))["Probe-Bold"].slope == "upright"


def test_the_name_records_find_the_partner_when_the_filename_cannot():
    d = decide(ev("probebd", 0.0, names=(("probebd", ()), ("probe", ("bold",)))),
               ev("probebi", -9, names=(("probebi", ()), ("probe", ("bold", "slanty")))))
    assert d["probebi"].slope == "italic"


@pytest.mark.parametrize("style, words", [("BoldItalic", ("bold", "italic")), ("BOLDITALIC", ("bold", "italic")), ("Regular", ()),
                                          ("SemiBoldIta", ("semi", "bold", "ita")), ("Digital", ("digital",))])
def test_style_words(style, words):
    assert _split_name("Probe", style) == ("probe", words)


def test_a_variable_pair_is_found_across_folders():
    def var(name, folder, lean):
        path = f"/{folder}/{name}.ttf"
        return FontEvidence(path=path, key=family_key(path), lean=lean, filename="italic" if "Italic" in name else None)

    d = {x.path: x for x in resolve_slopes([var("Probe-Variable", "a", 0.0), var("Probe-VariableItalic", "b", 9.0)], [])}
    assert d["/b/Probe-VariableItalic.ttf"].role == "pair" and d["/b/Probe-VariableItalic.ttf"].slope == "italic"


def var(name, lean=None, **kw):
    """A variable font."""
    path = f"/v/{name}.ttf"
    return FontEvidence(path=path, key=family_key(path, tuple(kw.pop("axes", ()))), lean=lean, filename=filename_slope(path),
                        names=((name.partition("-")[0].lower(), ()),), **kw)


@pytest.mark.parametrize("upright", [
    ev("Probe-Bold", -1.05, weight=(700, 5)),  # another weight, not quite upright
    ev("Probe-Bold", 0.4, clean=False, weight=(700, 5)),  # no straight stems
    var("Probe-VariableUpright", 0.0),
    var("Probe-Variable", free_slope=True),
])
def test_any_upright_of_the_family_shows_that_an_italic_leans(upright):
    d = decide(ev("Probe-LightItalic", -9, weight=(300, 5)), upright)
    assert d["Probe-LightItalic"].slope == "italic" and d["Probe-LightItalic"].role == "pair"


@pytest.mark.parametrize("upright", [
    ev("Probe-Bold", 0.0),
    var("Probe-VariableUpright", 0.0, axes=(("wght", 100, 700),)),  # other axis ranges, so not a pair by name
])
def test_a_variable_italic_finds_an_upright_too(upright):
    d = decide(var("Probe-VariableItalic", 9.0, axes=(("wght", 100, 900),)), upright)
    assert d["Probe-VariableItalic"].slope == "italic" and d["Probe-VariableItalic"].partner == upright.path


@pytest.mark.parametrize("mate, why", [
    (ev("Probe-Bold", -9.5, weight=(700, 5)), "name may be wrong"),
    (ev("Probe-Bold", -4, weight=(700, 5)), "leans too"),
])
def test_a_lone_italic_says_why_it_is_regular(mate, why):
    d = decide(ev("Probe-LightItalic", -10, weight=(300, 5)), mate)["Probe-LightItalic"]
    assert (d.slope, d.role) == ("upright", "lone") and why in d.reasons[-1]


def test_an_upright_italic_beside_other_weights_stays_regular():
    d = decide(ev("Probe-LightItalic", 0.0, weight=(300, 5)), ev("Probe-Bold", 0.0, weight=(700, 5)))["Probe-LightItalic"]
    assert d.slope == "upright" and "hardly lean" in d.reasons[-1]


def test_a_variable_italic_that_leans_like_its_family_keeps_its_slope_for_the_file_name():
    d = decide(var("Probe-VariableItalic", 28.0), ev("Probe-Bold", -28.0))["Probe-VariableItalic"]
    assert (d.slope, d.role) == ("italic", "lone") and "name may be wrong" in d.reasons[-1]  # FileRenamer must not drop the word


def test_a_file_name_gives_the_family_of_a_variable_font(tmp_path):
    from fontTools.fontBuilder import FontBuilder

    fb = FontBuilder(1000, isTTF=True)
    fb.setupGlyphOrder([".notdef"])
    fb.setupNameTable({"familyName": "Probe Sans Variable", "styleName": "Italic"})
    fb.setupFvar([("wght", 100, 400, 900, "Weight")], [])
    fb.save(tmp_path / "ProbeSans-WidthVariableItalic.ttf")
    assert {f for f, _ in gather_evidence(str(tmp_path / "ProbeSans-WidthVariableItalic.ttf")).names} == {"probesans"}
