"""The weight and width numbers (``usWeightClass`` and ``usWidthClass``) a font should have, from measuring its family.

Names don't say how heavy or wide a style is: designers disagree about Narrow, Compact or Ultra. So no list here gives a word a number.
A word only says that it is a weight or a width, and the letters say how much. Three things are fixed: Regular is 400, Bold is 700 and
the normal width is 5. Read-only. The policy is in DECISIONS.md, "Weight number" and "Width number".
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
from statistics import median
from typing import Any, Iterable, Optional

from FontCore.core_font_style_dictionaries import WEIGHT_WORDS
from FontCore.core_slope_resolver import _WEIGHT_RANK, _WIDTH_NAME, FontEvidence, _width_rank, weight_order_notes, width_order_notes

WIDTH_PERCENT = (50, 62.5, 75, 87.5, 100, 112.5, 125, 150, 200)  # OpenType's own, for 1 to 9
# What a number costs beside the distance from the measured one. The hundreds come first. 1 and 1000 are for what lies past Thin and Black.
WEIGHT_STEPS = {n: 0 if n % 100 == 0 or n == 1 else 60 if n % 50 == 0 else 90 for n in (1, *range(25, 1001, 25))}
WIDTH_STEPS = dict.fromkeys(range(1, 10), 0)
MOVE = 1000  # more than any distance
SAME = 1.01  # measures this close are the same: the names then give the order
_WEIGHT = re.compile(rf"\b(?:(?:x+|extra|ultra|super|semi|demi) )?(?:{'|'.join(sorted(WEIGHT_WORDS, key=len, reverse=True))})\b")


def width_step(percent: float) -> float:
    """Where a percentage of the normal width falls between 1 and 9."""
    for step, (low, high) in enumerate(zip(WIDTH_PERCENT, WIDTH_PERCENT[1:]), 1):
        if percent <= high:
            return max(1.0, step + (percent - low) / (high - low))
    return 9.0


def _place(fonts: list[tuple[float, Optional[int], Optional[int]]], steps: dict[int, int], tie: float) -> Optional[list[int]]:
    """Numbers for (measured, number now, fixed number), lightest or narrowest first: the closest ones that go up. A good number a font
    already has is left only when it has to be, so only what is out of order moves. ``tie`` is the cost of sharing a number."""
    fixed = {pin for *_, pin in fonts if pin}
    best: dict[int, tuple[float, list[int]]] = {0: (0, [])}
    for measured, now, pin in fonts:
        good = steps.get(now) == 0
        reached = {}
        for step in [pin] if pin else steps.keys() - fixed:
            cost = 0 if pin or good and step == now else abs(step - measured) + steps[step] + (MOVE if good else 0)
            before = [(total + (tie if last == step else 0), path) for last, (total, path) in best.items() if last <= step]
            if before:
                total, path = min(before)
                reached[step] = (total + cost, [*path, step])
        best = reached
    total, path = min(best.values(), default=(float("inf"), []))
    return path if total < float("inf") else None


def _words(e: FontEvidence) -> tuple[str, str, str]:
    """The width, the weight and the other words of a style, without its slope words."""
    from FontCore.core_slope_resolver import _STATIC_WORD

    text = " ".join(w for w in e.names[0][1] if not _STATIC_WORD.fullmatch(w.capitalize()))
    found = []
    for kind in (_WIDTH_NAME, _WEIGHT):
        m = kind.search(text)
        found.append(m[0].replace(" ", "") if m else "")
        text = " ".join(kind.sub(" ", text, count=1).split())
    return (*found, text)


def _out_of_line(order: list[tuple[float, Any]]) -> Optional[tuple]:
    """Two fonts whose names say the opposite of their letters: (measure, rank in the order of names or None, ...), in measured order."""
    ranked = [font for font in order if font[1] is not None]
    return next(((a, b) for i, a in enumerate(ranked) for b in ranked[i + 1:] if a[1] > b[1] and b[0] > a[0] * SAME), None)


def class_numbers(evidence: Iterable[FontEvidence]) -> tuple[dict[str, tuple[int, int]], dict[str, list[str]]]:
    """path -> (weight number, width number) for the static fonts, and the lines for a person to look at, by "weight" and "width".

    A weight is measured between the Regular and the Bold of its own width, a width against the normal width of its own weight. Without those
    it keeps its number. Italics take the numbers of their upright."""
    fonts = [(e, _words(e)) for e in evidence if e.static and not e.error and e.names and e.weight]
    numbers = {e.path: e.weight[:2] for e, _ in fonts}
    notes: dict[str, list[str]] = {"weight": [], "width": []}
    groups: dict = defaultdict(lambda: defaultdict(list))  # (family, other words) -> (width, weight) -> its fonts
    for e, (width, weight, rest) in fonts:
        groups[e.names[0][0], rest][width, weight].append(e)
    left: dict[str, list[FontEvidence]] = {"weight": [], "width": []}
    for group in groups.values():
        # An upright is measured where there is one: a slanted stem is a little thicker across.
        measured = {style: [e for e in some if not e.named] or some for style, some in group.items()}
        for at, kind, look in ((0, "weight", _weights), (1, "width", _widths)):
            done = look(group, measured, notes[kind])
            for style, some in group.items():
                if style not in done:
                    left[kind] += some
                    continue
                for e in some:  # a style that a person has to look at keeps the number it has
                    number = done[style] or (e.weight[0], e.weight[2])[at]
                    numbers[e.path] = (number, numbers[e.path][1]) if at == 0 else (numbers[e.path][0], number)
    doubtful: dict = defaultdict(list)  # (family, number, what's wrong) -> its fonts, so that a family gets one line
    for e in left["weight"]:
        number = e.weight[0]
        if not 1 <= number <= 1000:
            doubtful[e.names[0][0], number, "Weights go from 1 to 1000, and measuring one needs a Regular and a Bold beside it"].append(e)
        elif _words(e)[1] == "bold" and number != 700:
            doubtful[e.names[0][0], number, "Bold is usually 700"].append(e)
    for (_, number, why), some in doubtful.items():
        has = f" and {len(some) - 1} more have" if len(some) > 1 else " has"
        notes["weight"].append(f"{_name(some[0])}{has} weight number {number}. {why}")
    notes["weight"] += weight_order_notes(left["weight"])
    notes["width"] += width_order_notes([replace(e, weight=numbers[e.path]) for e in left["width"]])
    return numbers, notes


def _name(e: FontEvidence) -> str:
    return Path(e.name or e.path).name


def _measure(some: list[FontEvidence], of: str) -> Optional[float]:
    found = [getattr(e, of) for e in some if getattr(e, of)]
    return median(found) if found else None


def _within_hundreds(measured: float) -> float:
    """Thin is 100 and Black 900 however far out they measure. The hundredth part that's left says which of two goes further."""
    edge = min(900, max(100, measured))
    return edge + (measured - edge) / 100


def _weights(group: dict, measured: dict, notes: list[str]) -> dict:
    """(width, weight) -> number, for the widths with a Regular and a Bold. None for a style that a person has to look at."""
    done: dict = {}
    for width in {width for width, _ in group}:
        styles = {weight: _measure(some, "thickness") for (w, weight), some in measured.items() if w == width}
        thin, thick = styles.get(""), styles.get("bold")
        if not thin or not thick or thick <= thin * SAME:
            continue
        styles = {weight: value for weight, value in styles.items() if value}
        rank = {weight: _WEIGHT_RANK.get(weight) for weight in styles}
        order = sorted(((value, rank[weight], weight) for weight, value in styles.items()), key=lambda s: (s[0], s[1] or 0))
        found = _place([(_within_hundreds(400 + 300 * (value - thin) / (thick - thin)), group[width, weight][0].weight[0], {"": 400, "bold": 700}.get(weight))
                        for value, _, weight in order], WEIGHT_STEPS, float("inf"))
        if not found:
            continue
        numbers = {weight: number for (_, _, weight), number in zip(order, found)}
        wrong = _out_of_line(order)
        if wrong:
            lighter, heavier = (group[width, style[2]][0] for style in wrong)
            notes.append(f"{_name(lighter)} has thinner letters than {_name(heavier)}, but its name says it's heavier. "
                         f"They have weight numbers {lighter.weight[0]} and {heavier.weight[0]}. By their letters they'd be {numbers[wrong[0][2]]} and {numbers[wrong[1][2]]}")
            numbers = dict.fromkeys(styles)
        done |= {(width, weight): number for weight, number in numbers.items()}
    return done


def _widths(group: dict, measured: dict, notes: list[str]) -> dict:
    """(width, weight) -> number, for the widths with a normal width of the same weight. Every weight of one width gets the same."""
    shares = defaultdict(list)
    for (width, weight), some in measured.items():
        own, normal = _measure(some, "letters"), _measure(measured.get(("", weight), []), "letters")
        if width and own and normal:
            shares[width].append(100 * own / normal)
    if not shares:
        return {}
    done: dict = {}
    order = []
    for width, percents in shares.items():
        percent, fonts = median(percents), [e for (w, _), some in group.items() if w == width for e in some]
        if (percent - 100) * _width_rank(width) <= 0:
            notes.append(f"{_name(fonts[0])} has letters {percent:.0f}% as wide as the normal width, but its name says it's "
                         f"{'wider' if _width_rank(width) > 0 else 'narrower'}. It has width number {fonts[0].weight[2]}. By its letters it'd be {int(width_step(percent) + 0.5)}")
            done |= {style: None for style in group if style[0] == width}
            continue
        now = {e.weight[2] for e in fonts} - {5}
        order.append((width_step(percent), percent, now.pop() if len(now) == 1 else None, width))
    order = sorted([*order, (5.0, 100.0, 5, "")], key=lambda s: s[1])
    found = _place([(step, now, None if width else 5) for step, _, now, width in order], WIDTH_STEPS, 1)
    for (*_, width), number in zip(order, found or ()):
        done |= {style: number for style in group if style[0] == width}
    return done


def axis_numbers(font: Any) -> tuple[Optional[int], Optional[int]]:
    """A variable font's weight and width numbers, which OpenType ties to the defaults of its axes. None without the axis, or when the
    axis counts in another unit, such as stem thickness: its range then has no Regular (400) or no normal width (100) in it."""
    axes = {axis.axisTag: axis for axis in font["fvar"].axes}
    weight, width = axes.get("wght"), axes.get("wdth")
    return (
        round(weight.defaultValue) if weight and 1 <= weight.minValue <= 400 <= weight.maxValue <= 1000 else None,
        int(width_step(width.defaultValue) + 0.5) if width and 25 <= width.minValue <= 100 <= width.maxValue <= 250 else None,
    )


__all__ = ["axis_numbers", "class_numbers", "width_step"]
