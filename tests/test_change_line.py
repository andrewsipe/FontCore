"""An old → new line stays beside its label, and stays readable when the window is too narrow for it."""

import re

import pytest

import FontCore.core_console_styles as cs


def _lines(monkeypatch, width, indicator):
    monkeypatch.setattr(cs.get_console(), "_width", width)
    with cs.get_console().capture() as shown:
        indicator.emit()
    return [line.rstrip() for line in re.sub(r"\x1b\[[\d;]*m", "", shown.get()).splitlines()]


@pytest.mark.parametrize("dry_run", [False, True])
def test_a_change_is_on_the_line_of_its_label(monkeypatch, dry_run):
    old, new = "ProbeWide-Bold.otf", "Probe-WideBold.otf"
    line, = _lines(monkeypatch, 120, cs.StatusIndicator("updated", dry_run=dry_run).add_values(old_value=old, new_value=new))
    assert "UPDATED" in line and line.endswith(f"{old} → {new}")
    first, second = _lines(monkeypatch, 45, cs.StatusIndicator("updated", dry_run=dry_run).add_values(old_value=old, new_value=new))
    assert first.index(old) == second.index(new)  # the names line up


def test_a_change_goes_below_a_message(monkeypatch):
    first, second = _lines(monkeypatch, 120, cs.StatusIndicator("updated").add_message("Why").add_values(old_value="a", new_value="b"))
    assert first.endswith("Why") and second.strip() == "a → b"
