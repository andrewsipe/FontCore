"""Static fonts: Regular unless the comparison with an upright of the family shows an italic."""

import pytest

from FontCore.core_slope_resolver import _STATIC_WORD, _split_name, FontEvidence, family_key, resolve_slopes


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


def test_an_italic_with_no_upright_to_compare_is_regular():
    d = decide(ev("Probe-LightItalic", -12), ev("Probe-BoldItalic", -12))
    assert all(x.slope == "upright" and "no upright to compare" in x.reasons[0] for x in d.values())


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
