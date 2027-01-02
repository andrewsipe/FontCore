"""The weight and width numbers of a family, from how thick and how wide its letters are."""

import pytest

from FontCore.core_class_numbers import axis_numbers, class_numbers, width_step
from FontCore.core_slope_resolver import FontEvidence, _split_name, width_number


def numbers(**fonts):
    """style: (weight number, width number, stem thickness, letter width). Returns ({style: (weight, width)}, notes)."""
    some = [FontEvidence(f"Probe-{s}", "", static=True, name=f"Probe-{s}.ttf", named="Italic" in s, weight=(weight, width_number(f"Probe-{s}", width), width),
                         thickness=thick, letters=wide, names=(_split_name("Probe", s),)) for s, (weight, width, thick, wide) in fonts.items()]
    got, notes = class_numbers(some)
    return {path.partition("-")[2]: n for path, n in got.items()}, notes


def weights(**fonts):
    got, notes = numbers(**{s: (weight, 5, thick, 0.5) for s, (weight, thick) in fonts.items()})
    return {s: n[0] for s, n in got.items()}, notes["weight"]


def widths(**fonts):
    got, notes = numbers(**{s: (400, width, 0.1, wide) for s, (width, wide) in fonts.items()})
    return {s: n[1] for s, n in got.items()}, notes["width"]


@pytest.mark.parametrize("fonts, expected", [
    # only Regular and Bold are fixed, and the letters place the others between and around them
    ({"Light": (400, 0.07), "Regular": (400, 0.10), "Semibold": (400, 0.16), "Bold": (400, 0.19), "Black": (400, 0.25)}, [300, 400, 600, 700, 900]),
    ({"Thin": (250, 0.02), "Light": (300, 0.07), "Regular": (400, 0.10), "Bold": (700, 0.19)}, [100, 300, 400, 700]),
    # numbers that already go up stay, however the letters are drawn
    ({"Light": (200, 0.07), "Regular": (400, 0.10), "Medium": (500, 0.17), "Bold": (700, 0.19)}, [200, 400, 500, 700]),
    # a true in-between gets a 50, past Thin there is 1 and past Black 1000
    ({"Light": (300, 0.07), "Book": (400, 0.085), "Regular": (400, 0.10), "Bold": (700, 0.19)}, [300, 350, 400, 700]),
    ({"Hairline": (100, 0.001), "Thin": (100, 0.01), "Regular": (400, 0.10), "Bold": (700, 0.19), "Black": (900, 0.25), "Fat": (900, 0.33)},
     [1, 100, 400, 700, 900, 1000]),
    # an italic takes the number of its upright, though its stems measure thicker
    ({"Regular": (400, 0.10), "Semibold": (400, 0.16), "SemiboldItalic": (600, 0.20), "Bold": (700, 0.19)}, [400, 600, 600, 700]),
])
def test_weights_follow_the_letters(fonts, expected):
    got, notes = weights(**fonts)
    assert (list(got.values()), notes) == (expected, [])


@pytest.mark.parametrize("fonts, note", [
    ({"Regular": (400, 0.10), "Light": (300, 0.13), "Bold": (700, 0.19)},
     "Probe-Regular.ttf has thinner letters than Probe-Light.ttf, but its name says it's heavier. They have weight numbers 400 and 300. "
     "By their letters they'd be 400 and 500"),
    ({"Light": (400, 0.07), "Bold": (600, 0.19)}, "Probe-Bold.ttf has weight number 600. Bold is usually 700"),  # no Regular to measure from
    ({"Bold": (600, 0.19), "BoldItalic": (600, 0.19)}, "Probe-Bold.ttf and 1 more have weight number 600. Bold is usually 700"),
    ({"Light": (0, 0.07)}, "Probe-Light.ttf has weight number 0. Weights go from 1 to 1000, and measuring one needs a Regular and a Bold beside it"),
])
def test_a_weight_that_cannot_be_settled_is_kept_and_noted(fonts, note):
    assert weights(**fonts) == ({s: n for s, (n, _) in fonts.items()}, [note])


@pytest.mark.parametrize("fonts, expected", [
    ({"Regular": (5, 0.5), "Condensed": (5, 0.33), "Narrow": (5, 0.44), "Wide": (5, 0.64)}, [5, 2, 4, 7]),
    ({"Regular": (9, 0.5), "Condensed": (9, 0.4)}, [5, 3]),
    ({"Regular": (5, 0.5), "Condensed": (4, 0.33)}, [5, 4]),  # in order already
    ({"Regular": (5, 0.5), "Condensed": (3, 0.4), "CondensedBold": (5, 0.4), "Bold": (5, 0.5)}, [5, 3, 3, 5]),  # one number for every weight
    ({"Condensed": (5, 0.4)}, [3]),  # nothing to measure against: the standard word
])
def test_widths_follow_the_letters(fonts, expected):
    got, notes = widths(**fonts)
    assert (list(got.values()), notes) == (expected, [])


def test_a_width_its_letters_contradict_is_kept_and_noted():
    assert widths(Regular=(5, 0.5), Condensed=(5, 0.5)) == ({"Regular": 5, "Condensed": 5}, [
        "Probe-Condensed.ttf has letters 100% as wide as the normal width, but its name says it's narrower. It has width number 5. "
        "By its letters it'd be 5"])


def test_width_steps_are_opentypes_percentages():
    assert [int(width_step(p) + 0.5) for p in (30, 50, 80, 82, 100, 115, 122, 150, 300)] == [1, 1, 3, 4, 5, 6, 7, 8, 9]


@pytest.mark.parametrize("axes, expected", [
    ([("wght", 100, 300, 900), ("wdth", 75, 80, 125)], (300, 3)),
    ([("wght", 20, 88, 200)], (None, None)),  # counts in stem units
    ([("wdth", 0, 0, 1000), ("opsz", 8, 12, 72)], (None, None)),
])
def test_a_variable_font_takes_its_axis_defaults(axes, expected):
    from fontTools.ttLib import TTFont, newTable
    from fontTools.ttLib.tables._f_v_a_r import Axis

    font = TTFont()
    font["fvar"] = newTable("fvar")
    for tag, low, default, high in axes:
        axis = Axis()
        axis.axisTag, axis.minValue, axis.defaultValue, axis.maxValue = tag, low, default, high
        font["fvar"].axes.append(axis)
    assert axis_numbers(font) == expected
