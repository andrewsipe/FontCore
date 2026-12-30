"""An OTF has its names a second time in the CFF table; they follow the name table."""

import io

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

from FontCore.core_name_policies import sync_cff_names_binary


def test_the_names_in_the_cff_table_follow_and_are_saved():
    fb = FontBuilder(1000, isTTF=False)
    fb.setupGlyphOrder([".notdef"])
    fb.setupCharacterMap({})
    glyph = T2CharStringPen(500, None).getCharString()
    fb.setupCFF("Old-Bold", {"FullName": "Old Bold", "FamilyName": "Old"}, {".notdef": glyph}, {})
    fb.setupHorizontalMetrics({".notdef": (500, 0)})
    fb.setupHorizontalHeader()
    fb.setupNameTable({"familyName": "Probe", "fullName": "Probe Bold", "psName": "Probe-Bold"})
    fb.setupOS2()
    fb.setupPost()
    assert sync_cff_names_binary(fb.font)
    saved = io.BytesIO()
    fb.font.save(saved)
    font = TTFont(saved)
    cff = font["CFF "].cff
    assert (cff.fontNames, cff[0].FullName, cff[0].FamilyName) == (["Probe-Bold"], "Probe Bold", "Probe")
    assert not sync_cff_names_binary(font)
