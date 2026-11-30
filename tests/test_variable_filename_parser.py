

def test_a_term_inside_a_word_is_not_peeled_off_the_family():
    from FontCore.core_variable_filename_parser import parse_variable_filename

    subtext = parse_variable_filename("Subtext-VariableUpright")
    assert (subtext.root_family, subtext.optical) == ("Subtext", None)
    mix = parse_variable_filename("AB_DoodadMixCompressed-Variable")
    assert (mix.root_family, mix.width) == ("AB Doodad Mix", "Compressed")
    assert parse_variable_filename("FooText-Variable").optical == "Text"


def test_a_period_is_dropped_from_a_name_except_in_a_number():
    from FontCore.core_filename_parts_parser import format_pascal_words

    assert format_pascal_words("Acme.SansLab") == "Acme Sans Lab"
    assert format_pascal_words("No.1") == "No 1"
    assert format_pascal_words("Mr.Smith") == "Mr Smith"
    assert format_pascal_words("Version1.2") == "Version 1.2"
