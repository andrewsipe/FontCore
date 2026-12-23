# FontCore

**Version 0.27.0** · [Docs](https://andrewsipe.github.io/FontCore/)

FontCore is the shared engine behind a small set of font tools for collecting and cleaning up fonts. You don't install it yourself: each tool carries its own copy of the parts it needs. It's what makes the tools look alike in the terminal and agree on how a font should be named.

If you're here to clean up fonts, start with one of the tools below. If you want to know why a tool named a font the way it did, the [naming rules](https://andrewsipe.github.io/FontCore/naming-rules.html) page explains it, and the [run order](https://andrewsipe.github.io/FontCore/run-order.html) page says which tool to run when.

## The tools

| Tool | What it does |
|---|---|
| [FontCatalyst](https://github.com/andrewsipe/FontCatalyst) | Turns web fonts (WOFF, WOFF2) back into fonts you can install |
| [Filename_Tools](https://github.com/andrewsipe/Filename_Tools) | Tidies filenames into one pattern |
| [FileRenamer](https://github.com/andrewsipe/FileRenamer) | Renames font files from the names inside them, and sets aside duplicates |
| [FontNameID](https://github.com/andrewsipe/FontNameID) | Fixes the names inside the fonts |
| [FontFixer](https://github.com/andrewsipe/FontFixer) | Fixes italic, bold and other technical settings |
| [Ebrium](https://github.com/andrewsipe/Ebrium) | Evens out line spacing across a family |

The [run order](https://andrewsipe.github.io/FontCore/run-order.html) page explains why. For variable fonts, [VarFontStudio](https://github.com/andrewsipe/VarFontStudio) is a Mac app for the step after these: planning instances and their names.

The rest of this page is for people changing FontCore itself. The reasons behind each naming decision are in [`DECISIONS.md`](DECISIONS.md), and product notes in `PRODUCT_REFINEMENT_NOTES.md`.

## How the tools use it

Each tool **vendors** the slice of FontCore it needs, so a tool installs from GitHub on its own: no symlink, no sibling clone, no extra install step. A tool lists its modules in its own `pyproject.toml`:

```toml
[tool.fontcore-vendor]
modules = ["core_console_styles", "core_file_collector"]
```

and `tools/vendor_fontcore.py` copies those modules, plus every FontCore module they import, into the tool's `FontCore/` folder and records which FontCore commit it came from in `FontCore/VENDOR.md`:

```bash
python tools/vendor_fontcore.py check            # every sibling project with the table (read-only)
python tools/vendor_fontcore.py check ../Ebrium  # one project
python tools/vendor_fontcore.py sync ../Ebrium   # copy, stamp, remove stale modules
```

`check` exits 1 when a project is out of sync. For each differing file it says whether the vendored copy is **BEHIND** FontCore (it matches an older revision) or has **LOCAL CHANGES** (it matches no revision; fold the fix back into FontCore). Never edit a vendored copy; fix it here, tag, and re-sync.

Workflow for a change: edit `src/FontCore/`, run the tests, bump `version` in `pyproject.toml` and `src/FontCore/__init__.py`, commit, tag `vX.Y.Z`, then `sync` the consumers whose modules changed (`check` shows which) and release them.

### Consumers (as of 2026-12-23, FontCore 0.27.0)

| Tool | Version | FontCore it carries | Modules declared → vendored |
|---|---|---|---|
| [FontNameID](https://github.com/andrewsipe/FontNameID) (`fontnameid`) | 0.16.0 | 0.27.0 | 16 → 20 |
| [FontFixer](https://github.com/andrewsipe/FontFixer) (`fontfixer`) | 3.2.0 | 0.27.0 | 8 → 10 |
| [Filename_Tools](https://github.com/andrewsipe/Filename_Tools) (`filenametools`) | 0.11.0 | 0.23.2 | 4 → 8 |
| [Ebrium](https://github.com/andrewsipe/Ebrium) (`ebrium`) | 4.4.0 | 0.23.2 | 6 → 6 |
| [FontCatalyst](https://github.com/andrewsipe/FontCatalyst) (`fontcatalyst`) | 2.0.0 | 0.23.2 | 6 → 7 |
| [FileRenamer](https://github.com/andrewsipe/FileRenamer) (`fontrenamer`) | 0.14.2 | 0.26.0 | 12 → 17 |
| [FontExtractor](https://github.com/andrewsipe/FontExtractor) (`fontextractor`) | 0.2.4 | 0.21.2 (behind) | 9 → 16 |

Run `python tools/vendor_fontcore.py check` for the live answer; this table is a snapshot.

### Conventions that the tests enforce

- **Fonts keep their `head.modified` timestamp.** fontTools stamps the current time on every save unless the font was opened with `recalcTimestamp=False`. `tests/test_timestamp_guard.py` fails when a `TTFont(...)` open omits the flag; read-only opens are listed by function name in that test.
- **Python 3.10+, `fonttools` and `rich` only.** No optional prompt UI packages (the old `use_questionary` setting is `False` and unused).

## Layout

Installable package under `src/FontCore/` (import name **`FontCore`**, distribution name **`fontcore`**):

```
FontCore/
  pyproject.toml
  src/FontCore/          # import package: core_*.py
  tests/
  tools/vendor_fontcore.py
  CoreDemoTool.py
```

## Developing FontCore itself

```bash
cd FontCore
python3 -m pip install -e ".[dev]"
pytest
```

### Wording

The words people read (help text, messages, prompts, docs) follow the rules in `.claude/skills/cli-writing/SKILL.md`: who the reader is, the voice, standard flag wording, and a short list of preferred terms. It applies to every tool in the set.

Not on PyPI. A tool under development can use this checkout directly with `pip install -e ../FontCore`; released tools use their vendored copy instead.

## Modules

Every module lives in `src/FontCore/` as `core_*.py`. The [modules page](https://andrewsipe.github.io/FontCore/modules.html) lists what each one does, grouped by job: console output, finding and reading fonts, names, and tables and features.

```python
import FontCore.core_console_styles as cs
from FontCore.core_file_collector import collect_font_files
from FontCore.core_filename_parts_parser import parse_filename

parts = parse_filename("Probe-Bold.otf")
fonts = collect_font_files("/path/to/fonts", recursive=True)
```

## Demo Tool

Run `CoreDemoTool.py` from the FontCore repo root (with the package on `PYTHONPATH` or installed editable):

```bash
PYTHONPATH=src python CoreDemoTool.py console
PYTHONPATH=src python CoreDemoTool.py sorter /path/to/fonts/
PYTHONPATH=src python CoreDemoTool.py parser "Probe-Bold.otf"
PYTHONPATH=src python CoreDemoTool.py all
```

## Usage in tools

Inside a tool, `import FontCore...` resolves to the tool's own vendored `FontCore/` folder.
