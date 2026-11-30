import pytest

from FontCore.core_font_utils import sanitize_filename_stem, sanitize_folder_name


@pytest.mark.parametrize(
    "raw, folder, stem",
    [
        ("Foo Bar", "Foo_Bar", "FooBar"),
        ("Probe-Regular", "Probe-Regular", "Probe-Regular"),
        ("Probe Display-Italic", "Probe_Display-Italic", "ProbeDisplay-Italic"),
        ("Foo:Bar", "Foo_Bar", "FooBar"),
        ("", "Unknown", ""),
    ],
)
def test_the_acceptance_examples(raw, folder, stem):
    assert sanitize_folder_name(raw) == folder
    assert sanitize_filename_stem(raw) == stem


def test_a_vendor_prefix_underscore_is_kept():
    assert sanitize_filename_stem("ABC_Arizona Mix-Variable") == "ABC_ArizonaMix-Variable"
    assert sanitize_filename_stem("PP__Playground") == "PP_Playground"


def test_hyphens_are_kept_collapsed_and_trimmed_never_added():
    assert sanitize_filename_stem("-Foo--Bar-") == "Foo-Bar"
    assert "-" not in sanitize_filename_stem("Foo Bar Baz")


def test_whitespace_only_and_forbidden_only_are_empty():
    assert sanitize_filename_stem("   ") == ""
    assert sanitize_filename_stem('<>:"/\\|?*') == ""


def test_tabs_and_control_characters_go():
    assert sanitize_filename_stem("Foo\tBar\x00-Bold") == "FooBar-Bold"


def test_the_cap_is_200_and_leaves_no_dangling_hyphen():
    out = sanitize_filename_stem("A" * 199 + "-Bold")
    assert len(out) <= 200 and not out.endswith("-")


def test_periods_are_removed_anywhere():
    assert sanitize_filename_stem("Lto.UnicoreLab-Variable") == "LtoUnicoreLab-Variable"
    assert sanitize_filename_stem(".Foo..Bar.") == "FooBar"
    assert sanitize_filename_stem("No.1-Regular") == "No1-Regular"
