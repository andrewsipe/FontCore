"""The weight and width numbers (``usWeightClass`` and ``usWidthClass``) a font should have, from measuring its family.

Names don't say how heavy or wide a style is: designers disagree about Narrow, Compact or Ultra. So no list here gives a word a number.
A word only says that it is a weight or a width, and the letters say how much. Three things are fixed: Regular is 400, Bold is 700 and
the normal width is 5. Read-only. The policy is in DECISIONS.md, "Weight number" and "Width number".
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, replace
from itertools import combinations
from pathlib import Path
from statistics import median
from typing import Any, Iterable, Optional

from FontCore.core_font_style_dictionaries import WEIGHT_WORDS
from FontCore.core_slope_resolver import _WEIGHT_NAME, _WEIGHT_RANK, _WIDTH_NAME, FontEvidence, _out_of_order, _width_rank

WIDTH_PERCENT = (50, 62.5, 75, 87.5, 100, 112.5, 125, 150, 200)  # OpenType's own, for 1 to 9
# What a number costs beside the distance from the measured one. The hundreds come first. 1 and 1000 are for what lies past Thin and Black.
WEIGHT_STEPS = {n: 0 if n % 100 == 0 or n == 1 else 60 if n % 50 == 0 else 90 for n in (1, *range(25, 1001, 25))}
WIDTH_STEPS = dict.fromkeys(range(1, 10), 0)
MOVE = 1000  # more than any distance
SAME = 1.01  # measures this close are the same: the names then give the order
KINDS = ("weight", "width")
_WEIGHT = re.compile(rf"\b(?:(?:x+|extra|ultra|super|semi|demi) )?(?:{'|'.join(sorted(WEIGHT_WORDS, key=len, reverse=True))})\b")


@dataclass(frozen=True)
class NumberNote:
    """Numbers that a person has to settle. ``line`` is for a list of a whole run, and ``why`` for beside one of the fonts."""

    line: str
    why: str
    suggests: dict  # path of each font it is about -> the number its letters give it, or None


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


def class_numbers(evidence: Iterable[FontEvidence], typed: Optional[dict] = None) -> tuple[dict[str, tuple[int, int]], dict[str, list[NumberNote]]]:
    """path -> (weight number, width number) for the static fonts, and the notes for a person, by "weight" and "width".

    A weight is measured between the Regular and the Bold of its own width, a width against the normal width of its own weight. Without those
    it keeps its number. Italics take the numbers of their upright. ``typed`` has the numbers a person set, as path -> (weight or None, width
    or None). Those are settled: they get no note, and the others go around them where they can."""
    typed = typed or {}
    fonts = [(e, _words(e)) for e in evidence if e.static and not e.error and e.names and e.weight]
    now = {e.path: e.weight[0] for e, _ in fonts}, {e.path: e.weight[2] if 1 <= e.weight[2] <= 9 else e.weight[1] for e, _ in fonts}
    settled = [{path: own[at] for path, own in typed.items() if own[at]} for at in (0, 1)]
    numbers = {e.path: e.weight[:2] for e, _ in fonts}
    notes: dict[str, list[NumberNote]] = {kind: [] for kind in KINDS}
    groups: dict = defaultdict(lambda: defaultdict(list))  # (family, other words) -> (width, weight) -> its fonts
    for e, (width, weight, rest) in fonts:
        groups[e.names[0][0], rest][width, weight].append(e)
    left: tuple[list[FontEvidence], list[FontEvidence]] = [], []
    for group in groups.values():
        # An upright is measured where there is one: a slanted stem is a little thicker across.
        measured = {style: [e for e in some if not e.named] or some for style, some in group.items()}
        for at, look in enumerate((_weights, _widths)):
            done, held = look(group, measured, settled[at], now[at])
            notes[KINDS[at]] += held
            for style, some in group.items():
                if style not in done:
                    left[at].extend(some)
                    continue
                for e in some:  # a style that a person has to look at keeps the number it has
                    number = done[style] or now[at][e.path]
                    numbers[e.path] = (number, numbers[e.path][1]) if at == 0 else (numbers[e.path][0], number)
    for path in numbers.keys() & typed.keys():
        numbers[path] = tuple(own or number for own, number in zip(typed[path], numbers[path]))
    doubtful: dict = defaultdict(list)  # (family, number, what's wrong, a better one) -> its fonts, so that a family gets one line
    for e in left[0]:
        number = numbers[e.path][0]
        if not 1 <= number <= 1000:
            doubtful[e.names[0][0], number, "Weights go from 1 to 1000, and measuring one needs a Regular and a Bold beside it", None].append(e)
        elif _words(e)[1] == "bold" and number != 700 and e.path not in settled[0]:
            doubtful[e.names[0][0], number, "Bold is usually 700", 700].append(e)
    for (_, number, why, better), some in doubtful.items():
        has = f" and {len(some) - 1} more have" if len(some) > 1 else " has"
        notes["weight"].append(NumberNote(f"{_name(some[0])}{has} weight number {number}. {why}", why, {e.path: better for e in some}))
    for at, word, rank, top, less in ((0, _WEIGHT_NAME, _WEIGHT_RANK.get, 900, "lighter"), (1, _WIDTH_NAME, _width_rank, 10, "narrower")):
        # 900 is the usual top, so Black and Extrablack may share it.
        for (low, lower, _), (high, higher, e) in _out_of_order([replace(e, weight=numbers[e.path]) for e in left[at]], word, rank, at, top):
            if e.path not in settled[at]:
                why = f"the {less} {lower} has {low}"
                notes[KINDS[at]].append(NumberNote(f"{higher} has {KINDS[at]} number {high}, and {why}", why[0].upper() + why[1:], {e.path: None}))
    return numbers, notes


def _name(e: FontEvidence) -> str:
    return Path(e.name or e.path).name


def _measure(some: list[FontEvidence], of: str) -> Optional[float]:
    found = [getattr(e, of) for e in some if getattr(e, of)]
    return median(found) if found else None


def _settled(some: list[FontEvidence], typed: dict) -> Optional[int]:
    """The number a person gave all of these fonts."""
    return typed[some[0].path] if all(e.path in typed for e in some) else None


def _around(order: list[tuple], steps: dict[int, int], tie: float) -> dict[str, int]:
    """style -> number, for (measured, number now, fixed number, settled number, style) in measured order. The settled ones are left out when
    the others can't go around them."""
    for some in (order, [font for font in order if not font[3]]):
        if found := _place([(measured, now, own or pin) for measured, now, pin, own, _ in some], steps, tie):
            return {font[4]: number for font, number in zip(some, found)}
    return {}


def _within_hundreds(measured: float) -> float:
    """Thin is 100 and Black 900 however far out they measure. The hundredth part that's left says which of two goes further."""
    edge = min(900, max(100, measured))
    return edge + (measured - edge) / 100


def _weights(group: dict, measured: dict, typed: dict, now: dict) -> tuple[dict, list[NumberNote]]:
    """(width, weight) -> number, for the widths with a Regular and a Bold. None for a style that a person has to look at, with the notes."""
    done: dict = {}
    notes = []
    for width in {width for width, _ in group}:
        styles = {weight: _measure(some, "thickness") for (w, weight), some in measured.items() if w == width}
        thin, thick = styles.get(""), styles.get("bold")
        if not thin or not thick or thick <= thin * SAME:
            continue
        styles = dict(sorted(((weight, value) for weight, value in styles.items() if value), key=lambda s: (s[1], _WEIGHT_RANK.get(s[0]) or 0)))
        own = {weight: _settled(group[width, weight], typed) for weight in styles}
        found = _around([(_within_hundreds(400 + 300 * (value - thin) / (thick - thin)), now[group[width, weight][0].path], {"": 400, "bold": 700}.get(weight), own[weight], weight)
                         for weight, value in styles.items()], WEIGHT_STEPS, float("inf"))
        if not found:
            continue
        suggests = {weight: {e.path: number for e in group[width, weight] if e.path not in typed and now[e.path] != number} for weight, number in found.items()}
        ranked = [weight for weight in styles if weight in _WEIGHT_RANK and not own[weight]]
        # Two styles whose names say the opposite of their letters, when a number hangs on it.
        wrong = next(((a, b) for a, b in combinations(ranked, 2) if _WEIGHT_RANK[a] > _WEIGHT_RANK[b] and styles[b] > styles[a] * SAME and (suggests[a] or suggests[b])), None)
        if wrong:
            lighter, heavier = (group[width, weight][0] for weight in wrong)
            why = f"{_name(lighter)} has thinner letters than {_name(heavier)}, but its name says it's heavier"
            notes.append(NumberNote(f"{why}. They have weight numbers {now[lighter.path]} and {now[heavier.path]}. By their letters they'd be {found[wrong[0]]} and {found[wrong[1]]}",
                                    why, {path: number for some in suggests.values() for path, number in some.items()}))
        done |= {(width, weight): None if wrong else number for weight, number in found.items()}
        done |= {(width, weight): number for weight, number in own.items() if number}
    return done, notes


def _widths(group: dict, measured: dict, typed: dict, now: dict) -> tuple[dict, list[NumberNote]]:
    """(width, weight) -> number, for the widths with a normal width of the same weight. Every weight of one width gets the same. None for a
    style that a person has to look at, with the notes."""
    shares = defaultdict(list)
    for (width, weight), some in measured.items():
        own, normal = _measure(some, "letters"), _measure(measured.get(("", weight), []), "letters")
        if width and own and normal:
            shares[width].append(100 * own / normal)
    if not shares:
        return {}, []
    found: dict = {}
    notes = []
    order: list[tuple] = [(5.0, 5, 5, None, "")]
    for width, percents in shares.items():
        percent, fonts = median(percents), [e for (w, _), some in group.items() if w == width for e in some]
        own = _settled(fonts, typed)
        if (percent - 100) * _width_rank(width) <= 0 and not own:
            number = int(width_step(percent) + 0.5)
            suggests = {e.path: number for e in fonts if e.path not in typed and now[e.path] != number}
            found[width] = None if suggests else number
            if suggests:
                first = next(e for e in fonts if e.path in suggests)
                name = "wider" if _width_rank(width) > 0 else "narrower"
                notes.append(NumberNote(f"{_name(first)} has letters {percent:.0f}% as wide as the normal width, but its name says it's {name}. "
                                        f"It has width number {now[first.path]}. By its letters it'd be {number}",
                                        f"Letters are {percent:.0f}% as wide as the normal width, but the name says {name}", suggests))
            continue
        has = {e.weight[2] for e in fonts} - {5}
        order.append((width_step(percent), has.pop() if len(has) == 1 else None, None, own, width))
    found |= _around(sorted(order, key=lambda font: font[0]), WIDTH_STEPS, 1)
    return {style: found[style[0]] for style in group if style[0] in found}, notes


def axis_numbers(font: Any) -> tuple[Optional[int], Optional[int]]:
    """A variable font's weight and width numbers, which OpenType ties to the defaults of its axes. None without the axis, or when the
    axis counts in another unit, such as stem thickness: its range then has no Regular (400) or no normal width (100) in it."""
    axes = {axis.axisTag: axis for axis in font["fvar"].axes}
    weight, width = axes.get("wght"), axes.get("wdth")
    return (
        round(weight.defaultValue) if weight and 1 <= weight.minValue <= 400 <= weight.maxValue <= 1000 else None,
        int(width_step(width.defaultValue) + 0.5) if width and 25 <= width.minValue <= 100 <= width.maxValue <= 250 else None,
    )


__all__ = ["NumberNote", "axis_numbers", "class_numbers", "width_step"]
