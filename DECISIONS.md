# FontCore decisions walkthrough

Working draft, 2026-11-20. Each area lists what the code decides today (with real outputs), then the questions that need
your call. **Answers to Q1–Q10 are recorded in "Decided" below.** Answer by number ("Q1 yes, Q2 b, Q4 a"). Your answers become the "How it decides" page on the docsite, so
anything marked **keep** is written down as intended, and anything you change gets a test first.

**When is a font Regular, Italic or Bold?** See [the policy](#policy-regular-italic-and-bold-2026-12-23). It wins over anything older on this page.

Areas: **1. Style vocabulary** and **2. How names are built** (done). **3. File collection, 4. Extension checks, 5. Variable-font filenames and
6. The console contract** are written up in "Areas 3 to 6" at the end (2026-11-25), each question with a recommended answer.

---

## Area 1: Style vocabulary (`core_font_style_dictionaries.py`)

One module holds the words the tools recognize: weights, widths, slopes, optical sizes, a few decorative terms, hyphen
placement, and how compounds are spelled. `SLOPE_BASES`, `WIDTH_BASES` and `OPTICAL_BASES` are meant to be the single
source for the other modules and the tools.

### What it decides today

| Group | Terms |
|---|---|
| Widths (8 bases) | Condensed, Compressed, Compact, Narrow, Tight, Extended, Expanded, Wide; plus Semi/Demi/Extra/Ultra/Super and 1–7 X prefixes, generated |
| Slopes (11) | Italic, Oblique, Slanted, Slant, Inclined, Backslanted, Backslant, Reverse, Retalic, Cursive, Kursiv; compounds `Reverse Italic`, `Reverse Slanted` |
| Optical sizes (10) | Caption, Display, Text, Poster, Headline, Subhead, Title, Deck, Micro, Banner |
| Weights | listed in `STYLE_WORDS` only (Hairline … Ultrablack, plus 100–1000) |
| Compound spelling | `SemiBold → Semibold`, `ExtraLight → Extralight`, `SmallCaps → Smallcaps` (weights are one lowercase word) |
| Hyphen left (`Foo-Condensed`) | width terms. Hyphen right: optical sizes and Round/Rounded/Mono/Sans/Slab/Serif |

### Where it disagrees with itself or with the tools

1. **Slopes are defined four times inside FontCore**: the dictionary (`SLOPE_BASES`), a regex list in `core_name_policies`
   (`_STYLE_SLOPE_EXTRACTORS`), a hard-coded regex in `_strip_trailing_slope_tokens`, and an alias map in the variable
   filename parser. Add a term to one and the others don't know.
2. **The tools drifted from the dictionary.** `reorder-slopes` doesn't know `Cursive` or `Kursiv`. `regular` knows 5 slope
   terms and has `Expand` where the dictionary has `Compact` and `Tight`. `reorder-optical` has 17 optical terms (adds
   Big, Fine, Head, Large, Small, Tall) against the dictionary's 10.
3. **Optical sizes are inconsistent in the dictionary itself.** `STYLE_WORDS` lists Titling, Fine, Large, Small, Big and
   Tall as style words, but `OPTICAL_BASES` doesn't include them.
4. **Weight compounds are spelled two ways.** The dictionary and `filenametools compound` turn `SemiBold` into `Semibold`.
   The name builders turn a `Probe-SemiBold` filename into `Semi Bold` and leave `Probe-Semibold` as `Semibold`.
   Widths keep their CamelCase (`SemiCondensed`).
5. **`Book` and `Normal` are kept by default** ("Probe Book"), while the STAT lists `ELIDABLE_WEIGHT_NAMES` and
   `ELIDABLE_WIDTH_NAMES` (Regular, Normal, Roman, Plain, Standard, Book, Text) treat them as the default name. Those two
   lists aren't used by anything today.

### Questions

**Q1. One source of truth for slope, width and optical terms?** Derive the regexes from the dictionary, make the tools
import the lists, and add tests so they can't drift. (a) yes, (b) keep separate copies. *Recommend (a).*

**Q2. Which words are optical sizes?** (a) all of: Caption, Display, Text, Poster, Headline, Subhead, Title, Titling, Deck, Micro,
Banner, plus Fine, Large, Small, Big, Tall, Head (what `reorder-optical` uses today); (b) keep the dictionary's 10 and
treat the rest as ordinary style words; (c) your list. *Note: Small, Large, Big and Tall are also plain adjectives; if a
family is named "Big Shoulders", a match on Big could misfire. I'd lean (b) unless you rely on those in filenames.*

**Q3. `Cursive` / `Kursiv` as slopes everywhere**, including `reorder-slopes` and the `STYLE_WORDS` list. Your rule: after the
hyphen it's a slope; inside a family name it's part of the name. (a) yes, (b) no. *Recommend (a).*

**Q4. Canonical spelling of weight compounds** (SemiBold, ExtraLight, DemiBold, UltraBlack…): (a) `Semibold` one word (the
dictionary today), (b) `Semi Bold` two words (what a `SemiBold` filename becomes in names today), (c) keep whatever the file
says and never rewrite it. And the same question for widths (`SemiCondensed` vs `Semi Condensed`).

**Q5. Which "regular" words does ID1/ID4 drop?** Today only `Regular` and `Roman` ("Probe Book", "Probe Normal" stay).
(a) keep that, (b) also drop `Book`, (c) also drop `Normal`, (d) both. The replacers already have `--regular-synonyms`
(`regular_only`, `conservative`, `loose`); this is about the default.

**Q6. The unused STAT lists** (`ELIDABLE_WEIGHT_NAMES`, `ELIDABLE_WIDTH_NAMES`) put `Text` in the weights list although `Text` is
an optical size. Nothing reads them. (a) delete them, (b) keep and remove `Text`, (c) keep as is. *Recommend (a); they come
back when STAT building needs them.*

---

## Area 2: How names are built (`core_name_policies.py`)

Real outputs for `(family "Probe", modifier, style, slope)`:

| Input | ID1 family | ID4 full name | ID17 subfamily |
|---|---|---|---|
| Bold | Probe Bold | Probe Bold | Bold |
| Bold Italic | Probe Bold | Probe Bold Italic | Bold Italic |
| Regular Italic | Probe | Probe Italic | Regular Italic |
| Italic only | Probe | Probe Italic | Italic |
| Roman | Probe | Probe | Roman |
| Book | Probe Book | Probe Book | Book |
| Normal | Probe Normal | Probe Normal | Normal |
| Condensed Bold Oblique | Probe Condensed Bold Oblique | same | Condensed Bold Oblique |
| Light Cursive | Probe Light Cursive | same | Light Cursive |
| Regular Cursive | Probe Cursive | Probe Cursive | Regular Cursive |
| Wide Regular Backslanted | Probe Wide Backslanted | same | Wide Regular Backslanted |

Filenames to family and subfamily: `Probe-SemiBold → (Probe, Semi Bold)`, `Probe-Semibold → (Probe, Semibold)`,
`Probe-BoldCondensed → (Probe, Bold Condensed)`, `Probe-CondensedBold → (Probe, Condensed Bold)`,
`ProbeCondensed-Bold → (Probe Condensed, Bold)`.

### What it decides today

- **ID1** drops `Italic` (so Bold and Bold Italic share a family, the RIBBI link), but keeps `Oblique`, `Cursive`,
  `Backslanted` and the other slopes in the family name. So "Probe Cursive" becomes its own family.
- **ID1 and ID4 drop `Regular` and `Roman`**; ID17 keeps `Regular` and `Roman`.
- **ID17 falls back to `Regular`** when empty.
- **Word order is whatever the filename says** (`Bold Condensed` stays `Bold Condensed`); reordering is the filename tools' job.

### Questions

**Q7. Only Italic is dropped from the family name.** Oblique, Cursive and the others stay and form their own family. (a) keep,
(b) also drop Oblique, (c) your rule. *This matches your Cursive rule (a slope after the hyphen, but a separate family
once it reaches ID1).*

**Q8. ID17 for a regular italic.** Today `Regular` + `Italic` gives "Regular Italic" but an Italic-only file gives "Italic".
(a) always "Italic", (b) keep as is, (c) always "Regular Italic". *Most families name it "Italic"; (a) would make the two
cases agree.*

**Q9. ID17 keeps "Regular" in the middle** ("Wide Regular Backslanted"). (a) drop it when other words are present
("Wide Backslanted"), (b) keep.

**Q10. Word order.** Names keep the filename's order. (a) keep, and leave ordering to the filename tools, (b) also order words in
names (width, weight, slope).

---

## Decided (2026-11-20)

These are the author's house conventions, not rules of OpenType: there is no hard rule for font naming, and these choices exist to
add consistency where there is little. The docsite should say so.

| # | Decision |
|---|---|
| Q1 | **One source of truth** for slope, width and weight terms. Regexes derive from the dictionary; tools import it; tests stop drift. |
| Q2 | **No closed list of optical-size words.** There are too many possible names to maintain. Optical size is recognized by position in the name (`Family {Optical Size} - {Width} {Weight} {Slope}`), not by vocabulary. |
| Q3 | **`Cursive` is a slope** after the hyphen, in every tool. `Kursiv` stays; other non-English terms are added as they occur. |
| Q4 | **Weight compounds are one word**: `SemiBold → Semibold`, `ExtraLight → Extralight`. **Width and other compounds are joined with no space and keep their capitals**: `Semi Condensed → SemiCondensed`. Example: `Ultra Condensed SemiBold → UltraCondensed Semibold`. |
| Q5 | *(superseded, see Revised decisions)* **ID1/ID4 drop only `Regular` and `Roman`.** The family-relative "regular equivalent" (Plain, Normal, Book, Light, Medium, Text when there is no Regular) is a long-standing convention that is hard to maintain; to be reconsidered (see follow-ups). |
| Q6 | **`Text` is context-sensitive**: an optical size when it appears with a weight word (or beside an `opsz` axis plus a weight axis); a weight name only when it is the only style word. The unused STAT "elidable" lists go away. |
| Q7 | **The RIBBI model**: ID2 is only Regular, Italic, Bold or Bold Italic. Bold and Bold Italic are the stand-alone pair, used only for the family's bold weight. ID1 may be more explicit; ID4 is the full name. Every other weight is named in ID1, and ID2 says only whether it is the Regular or the Italic of that pair. Non-Italic slopes (Oblique, Cursive…) stay in ID1 as naming. *(Changed 2026-12-23: not when the font is the italic linked to its upright.)* |
| Q8 | **ID17 keeps `Regular`**: a regular italic is `Regular Italic`, never plain `Italic`, so it can't be mistaken for another style (for example in a variable font). |
| Q9 | **ID17 keeps `Regular` in the middle** ("Wide Regular Backslanted"), and adds it when there is no weight word ("Wide Regular Italic"). |
| Q10 | **Order is `Family {Optical Size} - {Width} {Weight} {Slope}`.** The filename tools put names in that order; the name builders keep the order they are given. |

## What the real replacers do today (`fontnameid 1/2/4/16/17 -fp`, synthetic family "Probe")

| File | ID1 | ID2 | ID4 | ID17 |
|---|---|---|---|---|
| Probe-Regular | Probe | Regular | Probe | Regular |
| Probe-Italic | Probe | Italic | Probe Italic | **Italic** (Q8 wants `Regular Italic`) |
| Probe-Bold | Probe | Bold | Probe Bold | Bold |
| Probe-BoldItalic | Probe | Bold Italic | Probe Bold Italic | Bold Italic |
| Probe-Light | Probe Light | Regular | Probe Light | Light |
| Probe-LightItalic | Probe Light | Italic | Probe Light Italic | Light Italic |
| Probe-Black | Probe Black | Regular | Probe Black | Black |
| Probe-Book | Probe Book | Regular | Probe Book | Book |

The RIBBI model in Q7 is what happens for these. The filenames below are where the compound rule (Q4) is missing:

| File | ID1 | ID4 | ID17 | Problem |
|---|---|---|---|---|
| Probe-SemiBold | **Probe Semi** | Probe Semi Bold | Semi Bold | `Semi` and `Bold` are split, then `Bold` is treated as the RIBBI bold and dropped from ID1 |
| Probe-ExtraBold | **Probe Extra** | Probe Extra Bold | Extra Bold | same |
| Probe-DemiBold | **Probe Demi** | Probe Demi Bold | Demi Bold | same |
| Probe-ExtraLight | **Probe Extra** | **Probe Extra** | Extra Light | `Light` is taken as the family's "regular equivalent" and dropped, leaving `Extra` |
| Probe-CondensedSemiBold | **Probe Condensed Semi** | Probe Condensed Semi Bold | Condensed Semi Bold | same as SemiBold |
| Probe-UltraCondensedSemiBold | **Probe Ultra Condensed Semi** | … | Ultra Condensed Semi Bold | same |
| Probe-Semibold (one word) | Probe Semibold | Probe Semibold | Semibold | correct, and what Q4 asks for |

The cause is one step: the filename parser splits PascalCase into separate words (`SemiBold → Semi Bold`) before the weight is
identified. Treating `modifier + weight` as one token (Q4) fixes the truncated ID1, the lost `Light` and the spelling together.

## Implementation list (derived from the answers)

Each item gets a test first. Items are ordered by how much they fix.

1. **Weight compounds as one token** (Q4) in `core_filename_parts_parser` and the name builders. Width and other compounds
   join with no space and keep capitals. Fixes the truncated ID1/ID4 above.
2. **ID17 always carries a weight** (Q8, Q9): `Italic → Regular Italic`, `Wide Italic → Wide Regular Italic`.
3. **One vocabulary** (Q1, Q3): regexes derived from `SLOPE_BASES`; `reorder-slopes`, `regular` and the rest import it;
   `Cursive`/`Kursiv` in `STYLE_WORDS`.
4. **Optical sizes by position** (Q2): remove the closed list from the shared vocabulary; decide how `reorder-optical` finds them.
5. **`Text` by context** (Q6); delete the unused STAT lists.
6. **Regular equivalent** (Q5): redesign, see follow-ups.
7. **Docs**: the RIBBI model, the house order, the compound rules, written as the author's conventions.

## Revised decisions (2026-11-20, after F3): the "regular equivalent" convention is retired

This supersedes Q5 and the F3 reading. The author's reasons: the convention was built for FontExplorerX (a font with no weight
word is listed first and used as the default preview). It is not honest naming, and it matters less every year.

1. **Weight names always appear in filenames.** A single-weight file with no hyphen gets `-Regular`; `Font-Italic` gets the
   weight too (`Font-RegularItalic`). The tools keep doing this.
2. **ID1 drops only `Regular`, `Italic`, `Bold` and `Bold Italic`** (the RIBBI words). Regular equivalents (Book, Normal, Plain,
   Medium, Light, Text…) **stay in ID1, whether or not a Regular exists in the family.**
3. **ID4 gets `Regular` and its equivalents back.** The aggressive removal of `Regular` from ID4 ends.
4. **ID17 is unchanged** (it always kept `Regular`).
5. **`Variable` stays in ID1.** It is currently stripped.
6. **The family-relative "regular equivalent" detection goes away**: no nearest-neighbor pick, no `--regular-synonyms` modes
   (`regular_only`, `conservative`, `loose`).

### What changes (spec, not yet built) for family "Probe"

| File | ID1 today → new | ID4 today → new |
|---|---|---|
| Probe-Regular | Probe → Probe | Probe → **Probe Regular** |
| Probe-RegularItalic | Probe → Probe | Probe Italic → **Probe Regular Italic** |
| Probe-Bold / Probe-BoldItalic | Probe → Probe | Probe Bold / Probe Bold Italic → unchanged |
| Probe-Light (family has a Regular) | Probe Light → Probe Light | Probe Light → Probe Light |
| Probe-Light (family has **no** Regular) | Probe → **Probe Light** | Probe → **Probe Light** |
| Probe-Book | Probe Book → Probe Book | Probe Book → Probe Book |
| Probe-Roman (standalone) | Probe → **Probe Roman** | Probe → **Probe Roman** |
| Probe-Roman + Probe-Italic (a pair) | rename to Probe-Regular / Probe-RegularItalic first | then as the Regular rows |
| Variable file (upright or italic) | Probe → **Probe Variable** | unchanged |

**What a re-run does to a collection already processed.** IDs 1 and 4 change for: every Regular font (ID4 gains `Regular`),
families that relied on the nearest-neighbor rule (the "regular" font gets its weight word back), Roman files, and variable
fonts (ID1 gains `Variable`). ID2, ID3, ID6 and ID17 don't change. `fontrenamer -N full` (which uses ID4) will start producing
`ProbeRegular` instead of `Probe` until you pick another stem, and `-N legacy` (ID1+ID2) is unaffected.

### Answers

| # | Answer |
|---|---|
| C1 | **Yes: ID4 is `Probe Regular Italic`** (Regular goes back in). This departs from the original "Family + Style" idea, where ID2 is just `Italic`, but it matches ID17 and the `-RegularItalic` filename. |
| C2 | **`Roman` is a style (upright), not a weight.** If the font is standalone, or the family has no Italic files, `Roman` stays (`Probe Roman`). If it is half of a pair with an Italic, `Roman` becomes `Regular` and the italic is `Regular Italic` (never `Roman Italic`). A `Roman` inside a family name (a very upright or serif style) is part of the name and untouched. |
| C3 | **Purge `--regular-synonyms`** and the machinery behind it. Anyone else using the scripts will see bigger changes than a synonym difference, so no deprecation period. |
| C4 | **`Variable` in ID1 is `Probe Variable`** for the upright and the italic variable file. The rest of the variable policy is area 5. |

### Where the Roman pairing rule lives (my recommendation)

The rule needs family context ("does this family have an Italic?"). Put it in **one place, the filename step**: `filenametools regular`
turns `Probe-Roman` into `Probe-Regular` (and `Probe-Italic` into `Probe-RegularItalic`) when the family has both, the same
way it already adds a missing `Regular`. The name builders then treat `Roman` as an ordinary style word. That matches how you
already work (filenames carry the weight, and the names follow the filenames) and keeps the builders free of family lookups.
The cost: names are only right once the filenames are.

## Follow-up answers (2026-11-20)

| # | Answer | What it means |
|---|---|---|
| F1 | **`Smallcaps`** (no strong preference; reads clearer than `SmallCaps`). | The dictionary keeps `Smallcaps` and `ItalicSmallCaps → SmallcapsItalic`. The Q4 "keep capitals" rule has this one exception, and the docs say so. |
| F2 | **A word list supplied at the time of use** (`-F "Display,Text,Sans"`), moving those words before or after the family name depending on the options. A saved preference list is an advanced extra: an empty list that ships with the tool and that you can fill in. | No built-in optical words. See "F2 finding" below. |
| F3 | The convention comes from **FontExplorerX**, which lists a font with no weight word first in its family and uses it as the default preview weight. The tools were built around that. Newer apps and variable fonts are making it matter less. | It is a listing and preview convention, not a naming standard. See "F3 reading" below. |

**F2 finding.** `filenametools reorder-replace` already works this way: `--prehyphen TERM` moves a term before the hyphen and
`--posthyphen TERM` moves it after, repeatable and case-sensitive. It has no comma list and no saved list.
`reorder-optical` still carries its own 17 built-in words (plus `--add-optical`). Proposed shape:

- Both commands take the words the same way: repeatable `--prehyphen` / `--posthyphen`, plus a comma list (`-F "Display,Text,Sans"`).
- `reorder-optical` ships with **no** built-in words. It reads an optional preference list (an empty file you can fill in, for
  example `optical-terms.txt` in the tool's config folder) and anything you pass with `-F`. Same engine as `reorder-replace`, so
  there is one implementation, not two.

**F3 reading (superseded: the convention is retired, see above).** Keep the convention, but make it explicit and stable instead of name-guessing:

- Only when a family has no `Regular` or `Roman`, and for **exactly one font**: the one whose weight class is nearest 400. Its
  weight word is left out of ID1/ID4, so apps like FontExplorerX list it first.
- The name list (Plain, Normal, Book, Light, Medium, Text) breaks ties; it is no longer matched against pieces of a compound, so
  `ExtraLight` can't lose `Light`.
- A switch to turn it off for apps that don't need it, and a note in the docs saying why it exists. Default stays on until you
  say otherwise.

## Still open

**F4. Variable fonts.** You called the variable-font policies "not great". That is its own area (5) in the walkthrough.

## Build order

Each stage: tests first (showing the current behavior fail), then the change, then the old-versus-new comparison so only
the intended names move. FontCore and FontNameID get a minor version bump (0.3.0) and a changelog entry that says plainly
that names change.

1. **Weight compounds as one token** (Q4) and `Smallcaps`: fixes `Probe Semi`, `Probe Extra`, and the `Light` lost from `ExtraLight`.
2. **Retire the regular-equivalent machinery** (Q5 and F3 revised, C3). ID1 keeps equivalents and `Variable`; ID4 gets `Regular` and
   `Regular Italic`; ID17 always carries a weight. Removes `--regular-synonyms`.
3. **One vocabulary** (Q1, Q3): derived regexes, shared lists, `Cursive` everywhere; no optical list (Q2); `Text` by context (Q6).
4. **Filename tools**: `regular` adds `-Regular` / `-RegularItalic` and applies the Roman pairing rule; `reorder-optical` and
   `reorder-replace` take `-F "Display,Text,Sans"`, with an empty preference list.
5. **Docs**: the house conventions, the RIBBI model, and the compound rules.

## Policy: Regular, Italic and Bold (2026-12-23)

**Status: in use.** FontFixer and FontNameID both follow it, through `core_slope_resolver` and `short_style_name`.

This is the one place that says when a font is Regular, Italic, Bold or Bold Italic. It replaces "Q7 revisited", "Name wins over the
angle", "Regular unless the family shows an Italic" and "Oblique flags", which are in this file's Git history.

It is written for current software: the full family and style names, the weight number, the slope and style linking. Nothing here is
kept only for old apps.

### The groups

Fonts are linked in small groups. Each width of a family has its own.

| Font | Linked to |
|---|---|
| Bold, Regular Italic, Bold Italic | the Regular of its width |
| any other italic, such as Semibold Italic | its own upright, here Semibold |
| everything else | nothing |

Glyphs 4 recommends the same groups. Every font is Regular unless one of the rules below gives it another place.

### Italic

An Italic is the slanted alternative to an upright of its family. A script that leans has no upright, so it is Regular.

1. **When the run has an upright to compare with, the comparison decides.** The upright is the font whose name is the same without a word
   or two. No list of slope words is needed, and the folder doesn't matter. When no upright has its weight, the most upright font of the
   exact same family stands in. Similar family names are never matched.
   - It leans 3 degrees or more, and at least 2.5 more than its upright: Italic, whatever its name.
   - It is named Italic, but its letters stand upright: still Italic. Upright italics exist.
   - It is named Italic, but leans about as much as the rest of its family: Regular, and listed.
   - The whole family leans: its most upright font is the Regular.
   - It is named Italic and stands upright, and its partner leans: the names may be swapped. Both are left alone and listed.
2. **When there is no upright in the run, the name and the lean must agree.** A font named Italic that leans 3 degrees or more is Italic.
   Any other is Regular. A font named Italic that doesn't lean is listed.

"Named Italic" means any slope word in the style: Italic, Oblique, Slanted, Cursive and so on. The style is read from the
filename and from nameID 17, or from nameID 2 when there is no nameID 17. The lean is always measured from the outlines. A static font's
stored flags and angle are never evidence, because the tools write them.

### Bold

**Bold is the font whose style has the word Bold**, on its own. Semibold, Extrabold and Black are Regular in groups of their own. A Bold
whose family has no Regular is still Bold. The filename's style decides. When it names no weight, the font's own style name does (nameID 17, or
nameID 2 when there is no nameID 17). The flags and the weight number are never evidence.

### Every field says the same thing

| Field | Regular | Italic |
|---|---|---|
| Short style name (nameID 2) | Regular, or Bold | Italic, or Bold Italic |
| Italic flags (`fsSelection`, `macStyle`) | off | on |
| Italic angle (`post`, `CFF`) | **exactly 0**, even for a script that leans | the measured angle, or 0 for upright letters |
| Text cursor slant (`hhea`) | upright | matches the italic angle |

- macOS reads any angle other than 0 as Italic, even 0.1 degrees (tested on macOS 27.3.1).
- The Bold flags are on for Bold and Bold Italic only.
- The Oblique flag is optional. A font named Oblique gets it together with the Italic flag.
- **The short family name (nameID 1) drops Italic only when the short style name says it.** Otherwise a font named Italic but marked Regular
  would have the same name as its upright. Regular and Bold are always dropped.
- **The italic of an upright gets the upright's short family name, whatever its slope word.** So `Probe-LightSlant` is "Probe Light" and
  "Italic". An upright has one Italic place, and the owner set who gets it (2026-12-23):
  1. The only slanted font of that upright.
  2. Of several, the one named Italic, else the one with a plain word (Slant, Slanted, Oblique, not SuperSlant or Backslant).
  3. Otherwise the one that leans forward the least. The lean is measured. A forward lean is a negative angle in the font, so the word
     Negative in a filename isn't used. With no forward lean, none gets it.

  The others keep their words in nameID 1. So does an italic whose upright isn't in the run. The upright must have the same style words, numbers
  included, so 46 Light Oblique isn't linked to 45 Light. On FontVault this links 2,412 fonts in 281 families that would keep their word.
- **Two fonts never share a place in a group.** When they would, FontNameID lists both.
- The full names (nameID 4, 16 and 17) and the filename keep the designer's words. Italic is never added to them.

### Weight number

The weight number (`usWeightClass`) is what current software uses to order weights and to find the Bold. FontFixer sets it by measuring, in
`core_class_numbers`. (2027-01-02, replaces "listed, not corrected")

- **Only two names have a number: Regular is 400 and Bold is 700.** No list gives the others one. Designers disagree about them.
- **The letters place every other weight.** The stem thickness of a style is compared with the Regular and the Bold of the same family, width
  and other style words. An italic takes the number of its upright.
- **The hundreds come first.** 1 is for a weight thinner than Thin, and 1000 for one heavier than Black. A 50 is for a weight that truly falls
  between two others, such as a Book. A 25 is the last resort.
- **A good number stays.** A hundred that is already in order moves only when it has to.
- **When the names and the letters disagree, a person decides.** Nothing in that set changes. The note gives the reason, both numbers and the
  numbers the letters suggest.
- **Without a Regular and a Bold, nothing changes.** A Bold that isn't 700 and a number outside 1 to 1000 are noted.
- **A number a person typed is settled.** It gets no note, and the other weights go around it where they can. Fauntry passes these in.
- **A wrong name isn't noted when the number is right.** Only a number that the letters would change needs a person.
- **Optical sizes are measured apart**, because their names differ. A Text and a Display don't share a ladder.

### Width number

The width number (`usWidthClass`) orders the widths of a family. Adobe menus sort by it before the weight number. It stands for a percentage of
the normal width: 50, 62.5, 75, 87.5, 100, 112.5, 125, 150 and 200 for 1 to 9. (2027-01-02, replaces the rules of 2026-12-23)

- **The normal width is 5, and the letters give the others.** The average letter width is compared with the normal width at the same weight.
  Every weight of one width gets the same number. Two widths that are drawn nearly alike can share one.
- **A good number stays**, as for weights. Only 5 doesn't count as good for a style with a width word.
- **When the name and the letters disagree, a person decides**, as for weights.
- **Without the normal width in the run, a standard width word decides**, when the font still says 5. The words are OpenType's own: Condensed and
  Expanded, alone or with Semi, Extra or Ultra. Extended counts as Expanded. Any other number from 1 to 9 stays, and one outside that counts as 5.

**Variable fonts** aren't measured. OpenType ties both numbers to the defaults of the axes, so they come from there. An axis that counts in
another unit, such as stem thickness, is left alone. One shows itself when its range has no 400, or no 100 for width.

Checked on 227,562 static FontVault fonts, read-only: 19,385 get a new weight number and 9,569 a new width number. 617 and 54 lines ask for a
person. A second run changes nothing.

### Why these rules

Measured on 76,756 static FontVault fonts in complete families (2026-12-23):

- The comparison finds 29,168 italics. With every font run alone, rule 2 still finds 28,780 of them. The old rule ("no upright means Regular")
  finds none, and in this library every font has its own folder. The sample is a third of the library.
- With every font run alone, rule 2 marks 26 of 47,588 Regular fonts Italic. All of them are named Italic and lean.
- 8,521 of the Regular fonts have an angle that isn't 0. About 2,000 of those really lean 3 degrees or more.
- In 1,613 groups, two or more fonts have the same short family and style names.
- In 294 of 4,481 families, a heavier style has the same weight number as a lighter one, or a lower one.

Considered and not chosen:

- **Every short style is Regular.** The simplest, but it gives up style linking, which current apps and font editors still use.
- **Leave a font alone when it can't be compared.** The result would depend on what an earlier tool wrote.
- **Save the decision in each font, or keep an index of the library.** Both can go out of date.

### Where it is built

- **FontCore:** `resolve_slopes` compares the fonts of a run. `is_bold` reads the word Bold. `short_style_name` puts them together.
- **FontFixer:** sets the flags, the angle, nameID 2, the weight number and the width number, and lists doubtful fonts and numbers.
- **FontNameID:** writes nameID 1 and 2.
- **FileRenamer:** uses the comparison for variable fonts, as before.
- **Classifonter:** doesn't need it. It only asks whether a font read as a Script is a named italic of a text family. It leaves Cursive out on
  purpose, since a family's own Cursive can be a real script.
- **`FontNameID/bench/pipeline.py`:** runs the tools twice on copies, and fails when one changes what another wrote.

Variable fonts keep their own slope rules (Area 5). When the comparison can't settle one, its tables decide, in both tools. An italic angle of 0 for an upright one applies there too.

### Later

- The rules were compared with Glyphs 4 on 2026-12-23. An Oblique is now linked to its upright, as Glyphs
  recommends. FontFixer always sets embedding to installable, which Glyphs treats as the font maker's choice. Its
  README says so plainly.
- NameID 18 is out of scope. Some apps may still read it, but the tools don't write, update or remove it.
- NameIDs 21 and 22 are never written. Since 2026-12-29 FontNameID removes them when they don't spell the same name as 16 and 17,
  because a renamed font would keep its old family name there.

## Smaller naming rules (2026-11-21)

- **Reverse Italic:** `Black Reverse Italic` gives ID1 `Probe Black Reverse`. Reverse is a slope name in its own right and the
  designer may intend it without Italic, so ID1 drops only the exact word `Italic`. ID4 and ID17 keep `Reverse Italic` whole. (Settled. Since
  2026-12-23 ID1 is `Probe Black` when it's the italic linked to Black.)
- **SemiMono:** modifier + Mono joins like the width compounds, in the family and the style (`Semi Mono` -> `SemiMono`).
- Known splits such as `Mega Type` (for MegaType) and `3 D` are caught by the NameID find-and-replace script, not by the naming rules.

## Missing weights (2026-11-21)

- **A missing Regular is accounted for when possible; a missing Italic is not.** `Regular` is a weight, so it keeps the weight
  scheme continuous even when it is the only weight. `Italic` is never appended.

### Proposed (revised 2026-11-21): where a missing Regular goes

Evidence: the Gadget Grid family names its fonts `Gadget Grid Double Regular Circle Italic`, `... Regular Line Square Italic`,
`... Regular Plus Italic`. The weight sits right after the family and width, **before** the bespoke modifiers (Circle, Line,
Square, Plus) and the slope. A rule that puts Regular next to the slope would get all five wrong.

Decision tree (no slope list, no slanted signal needed):

1. The style already has a weight word: leave it.
2. The style is empty: `Regular`.
3. Otherwise insert `Regular` after any leading **width** words (a bounded list), or at the start: `Circle Italic` -> `Regular Circle Italic`,
   `Condensed Oblique` -> `Condensed Regular Oblique`, `Reverse Italic` -> `Regular Reverse Italic`, `Condensed` -> `Condensed Regular`.
4. With family context (the filename step), the weight position seen in the siblings wins over this default.
5. When Regular is added with no family pattern to confirm it, warn and say how to override. A `usWeightClass` far from 400 is a
   second reason to warn (a hint only).

Single-font runs are safe: nothing is ever removed or rewritten on the strength of a pattern (the old "regular equivalent" rule dropped
Book and Light when a font was run alone). A pattern may only *place an addition*.

### Overrides (so a special case is never stuck)

Applies to the replacers that add a weight (4, 17, and `batch`):

- `--weight-word WORD`: add WORD instead of `Regular`; `--weight-word none` adds nothing.
- `--weight-position {after-width,start,end}`: where it goes (default `after-width`).
- Every warning names the flag that changes it. `-str` (exact text) remains the last resort.
- Standing choices can live in a preferences file later (same mechanism as the optical word list); a flag on the command line wins.

## Weight overrides (2026-11-21)

When a filename style has no known weight word, the tool does not guess; it prints a note. `--weight-word WORD` answers the
question for the whole run, and `--weight-position last|first` says where the word goes.

- `--weight-word Light` adds Light to every style that has no weight word. A style that already names a weight is never touched.
- `--weight-word none` adds nothing and silences the note (the unknown word is the weight, like `Air`).
- Position `last` (default) puts the word at the end, before a trailing Italic: `Carved Italic` -> `Carved Light Italic`.
  Position `first` puts it at the front, for bespoke words that follow the weight: `Carved` -> `Light Carved`.
- The choice applies to IDs 1, 2, 4, 16 and 17 together, because it is made where the filename style is read, so the names cannot
  disagree. `--weight-word Regular` follows the usual Regular rules (ID1 drops it, ID4 and ID17 keep it); `--weight-word Bold` makes ID2 Bold.

## Areas 3 to 6 (2026-11-25): what the code does today, and the questions

Each question has a recommended answer (**Rec**). "accept all" takes every recommendation; otherwise answer by number.

### Area 3: File collection (`core_file_collector.py`)

Probed on a tree with `top.ttf`, `UPPER.TTF`, `sub/deep.otf`, `w.woff`, a symlink to `top.ttf`, `._appledouble.ttf`, `__MACOSX/._junk.otf`,
`.hidden/h.ttf`, `_archive/old.ttf`, `a.ttc` and `notes.ttf.bak`:

| Behavior | `iter_font_files` | `collect_font_files` |
|---|---|---|
| Default for `recursive` | **True** | **False** |
| `._appledouble.ttf`, `__MACOSX/._junk.otf` | returned (not fonts; opening them fails) | not returned (it skips dot files) |
| `.hidden/h.ttf` | returned | not returned |
| `_archive/old.ttf` (a folder the tools create) | returned | returned |
| The symlink and its target | `top.ttf` returned **twice** (the link is resolved) | both kept as separate paths |
| The same folder given twice | every font twice (10 for 4) | de-duplicated (4) |
| A path that does not exist | silently ignored | silently ignored |
| `.ttc`, `.dfont`, `.eot` | ignored without a word | ignored without a word |
| `.ttx` | included in the default set | included |

FontCatalyst has its own rule for folders from an earlier run (`_archive`, `_quarantine`, `_converted`, `_converted_top`, `_ttx`, `_ttx_top`);
no other tool does.

| # | Question | Rec |
|---|---|---|
| Q11 | One default for recursion. | **Not recursive** in both; a tool asks for recursion with `-r`. |
| Q12 | Skip macOS junk and hidden items in both functions: `._*` files, `__MACOSX` folders, dot folders (`.fontvault`, `.git`, `.Trash`). | **Yes**, with `include_hidden=True` for a tool that needs them. |
| Q13 | Move FontCatalyst's earlier-run-folder rule into FontCore as a shared option. | **Yes**, off by default (`skip_output_dirs=...`); the folder a person names is always the source. |
| Q14 | Each real file once: de-duplicate by resolved path in both functions (symlinked directories are still not followed). | **Yes.** |
| Q15 | A missing input path is reported, not ignored. | **Yes**: a `missing` callback plus a helper the tools use to print "path not found". |
| Q16 | Extension sets: default is the four binary formats; `.ttx` only when a tool asks (`fontnameid` and `fontcatalyst` do). Recognized-but-unsupported (`.ttc`, `.dfont`, `.eot`) are counted so a tool can say "skipped 3 collections". | **Yes.** |

### Area 4: Extension checks (`core_font_extension.py`)

Probed with a TrueType font named `.otf`, a CFF font named `.ttf`, a WOFF named `.ttf`, a file with no extension, a TTC named `.ttf`, a name clash,
a truncated file and a TTX:

- The format is read from the first four bytes only. A file cut off right after a valid header counts as valid (`trunc.ttf` is "TTF").
- With `auto_fix` on (the default) it renames in place: `.otf` to `.ttf`, `.ttf` to `.otf`, a WOFF to `.woff`, no extension to `.ttf`,
  a clash gets `~001` (`dup2~001.otf`).
- **A TTC named `.ttf` is renamed `.ttc`, which no tool collects**, so the file silently drops out of every later run.
- `.TTX` and other unknown content are trusted ("valid").

| # | Question | Rec |
|---|---|---|
| Q17 | Never rename into an extension the tools skip: leave a TTC alone and say so. | **Yes.** |
| Q18 | Keep renaming a wrong extension (it is a fact, not a naming choice), but only in the tool whose job is renaming (`fontrenamer`); the others report the mismatch and carry on. | **Yes.** |
| Q19 | A file with a valid header that does not open is reported as **damaged** (a separate check that opens the font), not as valid. | **Yes**: new `is_readable()` helper; the tools that quarantine use it. |
| Q20 | Keep `~001` for a name clash (same suffix the conflict model uses). | **Keep.** |

### Area 5: Variable-font filenames and IDs (decided 2026-11-25, refined 2026-11-26, third form 2026-11-26)

A variable font is a family (or a slice of one), not a single face. What is **fixed** about it says which family it is; what **varies**
is the subfamily. The font's tables decide whether it is variable and which axes are free; the filename supplies the family, the locked
words and the designer's slope word. Variable fonts have their own name engine (`core_variable_*`), separate from the static one.

**Filename:** `Family{OpticalSize}{Width}{Variant}{Weight}-{FreeExtras}Variable{Slope}`

- **Before the hyphen is what is fixed**, in the static order: optical size, width, weight. A design variant (Alt, Cut, Swash, Capitals...)
  is part of the family too. Locked values are family words, not style words.
- **After the hyphen is what varies.** `Variable` is the marker. Left of it, the free extra axes: `Width`, `OpticalSize`, then `Custom`
  for any unregistered axis. Right of it, a locked slope: `Upright`, or the designer's own word (`Italic`, `Oblique`, `Slant`, `Backslant`,
  `Reclined`, `Rotalic`...), kept as spelled. Read it as a phrase: "Width Variable Upright".
- **`Variable` means weight and slope, whichever of them is not fixed elsewhere.** No weight word in the family means the weight is free; no
  slope word after `Variable` means the slope is free. Bare `Variable` is therefore the purest single family (weight + free slope).
  There is no `Slope` word and there are no axis counts.
- **Collection:** a font with all four registered axes free (weight, width, optical size, slope) is a collection or super family:
  `ProbeCollection-Variable`.
- **Weight words:** a locked weight is written in the family (`ProbeLight-WidthVariable`), **only when the filename already states it**.
  The name table and `usWeightClass` are not evidence of a weight (one font says Regular in ID17 and looks Black; `usWeightClass` is 400 on 81% of
  weight-less fonts). **`Regular` is a weight word here**: a locked Regular is a different font from a free weight, so
  `ProbeRegular-WidthVariable` is not `Probe-WidthVariable`. `Normal` is not read as a weight. A weight-less font whose filename
  states no weight gets no weight word and no placeholder (`Probe-CustomVariableUpright`): it reads as a free weight, which the tools report
  as a warning for an optional review list, never as a prompt per font.
- **A font with no free axes** at all is static in effect and is named as a static font, with a flag.
- **A placeholder filename** (added 2026-12-17) gives no family: a bare number or a generic word with a number (`File 8`, `File101`,
  `2`, `Untitled 3`). The family then comes from the font: ID16, else ID1, without the words `VF`, `Var`, `Variable` and `subset`. A real family in the
  filename still wins over the font's own name.
- **`Variable` inside the family part** (added 2026-12-28) moves behind the hyphen, and the static style after it is dropped:
  `ProbeVariable-Medium` becomes `Probe-Variable`. A slope word beside the marker moves with it (`ProbeObliqueVariable-ThinOblique` becomes
  `Probe-VariableOblique`). A locked weight stays, in the family (`ProbeVariable-Black` with no weight axis is `ProbeBlack-Variable`).
  `VF` at the end of the family, or before a slope word, is the same marker and goes too (`ProbeVF-Variable` becomes `Probe-Variable`). So does a
  marker written twice (`ProbeVariable-WidthVariable`). `VF` at the start (`VFProbe`) is part of the name. A static style with its own hyphen is dropped
  (`Probe-Medium-Variable`). A number glued to the marker (`Probe-100Variable`) isn't read, because it may be all that tells two fonts apart.
- **Fonts that get the same name are copies** (added 2026-12-17). The name already spells out the family, the free axes and the slope,
  so two variable fonts that share it are copies or subsets of one font (a foundry's basic-Latin web cut, say). fontrenamer ranks them
  like static duplicates: higher version first, then more glyphs, languages and features. The best one keeps the clean name, the rest
  get `~001`. Static fonts that share a PostScript name are ranked the same way when they match in weight and slant (glyph count
  no longer splits them, refined 2026-12-17). A different weight or slant still means a different font, left alone.
- Examples: `Probe-Variable`, `Probe-VariableUpright`, `Probe-VariableItalic`, `Probe-WidthVariable`, `Probe-WidthVariableItalic`,
  `ProbeLight-WidthVariable`, `ProbeLight-WidthVariableUpright`, `ProbeCondensed-VariableItalic`, `ProbeDisplay-Variable`,
  `Probe-OpticalSizeCustomVariable`, `ProbeCollection-Variable`, `ProbeAlt-Variable`.

**IDs** (`Variable` stays in the family name; ID16 and ID17 are always written because the vault list uses them):

- ID16: the fixed family spec plus `Variable` ("Probe Light Variable").
- ID1: ID16 plus the free extras and an angle word other than Italic.
- ID17: the filename's words after the hyphen, spaced and without `Variable`, with the slope written out: `Upright`, the designer's word, or
  `Upright Italic` when the slope is free (bare `Variable` is "Upright Italic"; `WidthVariable` is "Width Upright Italic"). `Regular` never appears
  outside ID2.
- ID25: ID6 without its hyphen and any underscore (`ProbeVariableItalic`), written with ID6. Apps build instance names from it. Without it they
  use ID16, which the upright and italic files share.
- ID4: ID16 plus ID17. ID2 follows the existing ID2 rule (it is tied to `fsSelection` and `macStyle`, which this work does not change).

| File | ID1 / ID2 | ID16 | ID17 | ID4 |
|---|---|---|---|---|
| `Probe-Variable` | Probe Variable / Regular | Probe Variable | Upright Italic | Probe Variable Upright Italic |
| `Probe-VariableItalic` | Probe Variable / Italic | Probe Variable | Italic | Probe Variable Italic |
| `Probe-WidthVariableUpright` | Probe Variable Width / Regular | Probe Variable | Width Upright | Probe Variable Width Upright |
| `Probe-CustomVariable` | Probe Variable Custom / Regular | Probe Variable | Custom Upright Italic | Probe Variable Custom Upright Italic |
| `ProbeLight-WidthVariable` | Probe Light Variable Width / Regular | Probe Light Variable | Width Upright Italic | Probe Light Variable Width Upright Italic |
| `ProbeCollection-Variable` | Probe Collection Variable / Regular | Probe Collection Variable | Upright Italic | Probe Collection Variable Upright Italic |

**Slope: how the builder decides** (checked against all 5,284 variable fonts in the vault):

1. A free `ital` or `slnt` axis in `fvar` (min below max): the slope is free.
2. Otherwise it is fixed. Votes: STAT (`ital` value 1 only = italic, 0 only = upright), the italic bits (`fsSelection` bit 0 or 9, `macStyle` bit 1),
   name cues (ID2, ID17, ID4, ID6, filename), and the named instances (all end in a slope word = italic; otherwise no vote: the absence of a slope
   word is not evidence of upright). The majority decides; a tie goes to the name cue and is reported.
3. STAT contradicting the bits and the names is a warning, not a decision (STAT said upright on about 7% of italic fonts).
4. `italicAngle` and the caret slope are **not** used: FontFixer wrote positive angles on upright fonts until 1.5.1.
5. The slope word comes from the named instances' trailing word first, then the name cues, then `fsSelection` bit 9 (Oblique), then `Italic` with a warning.

**Plausible, not exact:** a font with no weight axis and no weight word in its filename (about 98% of the 387 weight-less fonts) reads as free-weight.
Named instances are never used for ID17: the default instance would give two files in 23% of multi-file families the same ID16 + ID17.

#### Filename stems vs folder names (2026-11-30, FontCore 0.22.0; periods removed in 0.22.1)

Two sanitizers in `core_font_utils.py`, not one:

- `sanitize_folder_name` is for directories: forbidden characters and spaces become `_` ("Sharp Type" -> "Sharp_Type"); empty is "Unknown". Unchanged.
- `sanitize_filename_stem` is for font filename stems. A single `-` is the family/subfamily hinge, so it never adds one: spaces are removed ("Foo Bar" -> "FooBar"), forbidden characters and periods are dropped ("Foo:Bar" -> "FooBar", "Acme.Sans" -> "AcmeSans"; a mid-name period reads as an extension), existing `-` and `_` are kept (runs collapsed, none at the ends), so a vendor prefix such as "ABC_" survives. Empty stays "".


### Area 6: The console contract (`core_console_styles.py` and each tool's summary)

Each tool was run on a folder with one good font and one corrupt font (a valid header followed by zeros):

| Tool | Summary line | Exit code | The corrupt font |
|---|---|---|---|
| `fontnameid 8 -man X -y` | `updated: 1 \| unchanged: 1 \| errors: 0` | 0 | counted **unchanged**, no error |
| `fontcatalyst` | `Done. pass 1, fail 1, error 0.` | 0 | `fail 1` |
| `fontrenamer` | a boxed Summary: Renamed / Skipped / Invalid | 0 | not counted |
| `fontfixer` | handler statistics and a family survey | 0 | quarantine (or an error) |
| `filenametools`, `fontdeduper` | their own wording | 0 | n/a |

Four summary formats, and no run exits non-zero because a file failed.

| # | Question | Rec |
|---|---|---|
| Q28 | Exit codes for every tool: **0** all done, **1** at least one file failed or errored, **2** wrong usage. | **Yes.** |
| Q29 | A font that cannot be read is always an **error** with its reason, never "unchanged" or silently skipped. | **Yes.** |
| Q30 | One summary line shape from a shared helper, each tool supplying its own verb: `Renamed 12, skipped 3, 1 problem.` | **Yes** (as the writing skill says). |
| Q31 | Per file, every tool prints one block in this order: header (`PARSING File n of N`), what changed, the result (`SAVED TO`, `NO CHANGE`, ...), including with `-j`. FontFixer now does; the others are checked. | **Yes.** |
| Q32 | Output that is not a terminal (a pipe or a file): no color, no progress bar, one line per event; `NO_COLOR` is honored. | **Yes.** |

### Feedback and what was built (2026-11-25)

- **Q13 withdrawn.** A shared "earlier-run folder" skip assumes too much: a file added to a folder called `_archive` or `_converted` would be treated as
  processed without checking it. The collector never skips a folder by its name. FontCatalyst keeps its own rule for now; a per-file check is the better
  design and is on the list.
- **Area 5 decided (2026-11-25):** see "Area 5: Variable-font filenames and IDs" above; built in FontCore 0.9.0, refined in 0.10.x, third form in 0.11.0.
- **Area 6 reopened** as a design discussion (see the proposal in the conversation): a better uniform layout system than one shared style module.
- **Built (FontCore 0.7.0):** Q11, Q12, Q14, Q15, Q16 (one walker behind every collector function; not recursive by default; junk and hidden items skipped;
  each real file once; `on_missing` and `on_unsupported`; TTX only when a tool asks) and Q17, Q18, Q19, Q20 (collections never renamed, only `fontrenamer`
  renames an extension, `is_readable()` and `describe_extension_mismatch()`).
