# Export to PowerPoint (.pptx)

Turns a light-deck HTML deck into a `.pptx`. It ships in the skill's `pptx-export/` folder: `pptx-export/run.sh` (entry point,
installs python-pptx into `pptx-export/.deps` on first run) and `pptx-export/html2pptx.py` (the converter). Paths below are relative
to the skill folder (wherever your assistant keeps its skills).

The result is for handing out or presenting from PowerPoint or any app that opens `.pptx`. The HTML deck stays the source of truth:
fix wording in the fragments, rebuild, re-export. Never hand-edit the PPTX and the HTML separately.

## What the export does

Headless Chromium opens the deck and, for each slide:

| Deck part | In the PPTX |
|---|---|
| each `.card` (diagrams, tables, boxes, bullet markers) | picture at its exact position, 2x resolution, reveal stage 0 |
| `.rv1`, `.rv2`, ... elements | separate pictures / text boxes that fade in **on click**, one click per `data-reveal-stages` step |
| explain card eyebrow, `h2`, each `li`, `.takeaway`; card titles `.vtitle`; title slide `h1` / `.title-sub` | **native, editable text**: same position, size, colour, weight, letter spacing |
| `NOTES` array (or a hidden `.notes` div per slide, in older decks) | speaker notes |
| header pills, progress bar, Back/Next footer | dropped; native "Brand · Chapter" header and slide number instead |
| auto-play animations | fade transition, then cards and text fade in, staggered. Diagrams fade in as one picture; count-ups, bars and pulses show their final state |

Slide size 16:9 (13.333 x 7.5 in), 1:1 with the 1600x900 canvas (1 px = 0.6 pt).

## Steps

1. **Find the deck.** Either the built HTML (`deck.json` → `out`) or the `src/` folder. A src folder is assembled to a
   temp file first, so the built deck in the repo is not touched. If the user just edited fragments, prefer the src folder.
2. **Export.**
   ```bash
   <skill folder>/pptx-export/run.sh path/to/deck.html                 # -> path/to/deck.pptx (next to the HTML)
   <skill folder>/pptx-export/run.sh path/to/deck/src                  # -> next to the built deck named in deck.json
   <skill folder>/pptx-export/run.sh a.html b.html -o exports/         # several decks into one folder
   <skill folder>/pptx-export/run.sh -o ~/Desktop/talk.pptx deck.html  # explicit file
   ```
   Options: `--full-bleed` (one full-slide picture per slide instead of one per card: keeps art that bleeds past cards, logos and the page colour; editable text still goes on top), `--mode image` (pictures only, pixel-identical to the browser, nothing editable), `--no-anim` (static, final
   state), `--font` (default Arial) / `--mono-font` (default Consolas), `--native "<selectors>"` (which text becomes
   editable), `--no-chrome` (no header / slide number), `--scale` (screenshot density, default 2), `--wait` (ms per slide,
   default 150; raise it if a slide's JS chart is still drawing).
   The script prints one line per slide (`N card(s), N text box(es), N click reveal(s)`); check the slide count and that
   the slides you know have reveal stages show them.
3. **Verify.** Do not report done from the log alone.
   - Notes parity: every slide should have notes if the deck has them.
     ```bash
     python3 -c "import sys; sys.path.insert(0, '<skill folder>/pptx-export/.deps'); from pptx import Presentation; p = Presentation('deck.pptx'); print(len(p.slides), sum(bool(s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip()) for s in p.slides))"
     ```
   - Render and look at every slide (needs LibreOffice + poppler; on Debian/Ubuntu
     `sudo apt-get install --no-install-recommends libreoffice-impress poppler-utils`, ask before installing):
     ```bash
     mkdir -p /tmp/pptx-check && cd /tmp/pptx-check
     soffice --headless --convert-to pdf /abs/path/deck.pptx && pdftoppm -r 60 -png deck.pdf s
     ```
     Read each PNG. Look for text overlapping the picture below it, text running outside its card, missing diagram parts.
     The PDF shows the final state (every click revealed).
   - Clean up: `find /tmp/pptx-check -delete`.
4. **Report** where the file is, the slide count, notes count, which slides have click reveals, and the limits below.
   Ask before committing the `.pptx` (decks are large binaries; the project may prefer to keep only the HTML in git).

## Full-bleed decks

A deck can mark itself with `<html data-deck-full-bleed>` (for example a branded deck whose art bleeds off the cards and whose
chrome overlays the stage). The exporter then switches on `--full-bleed --no-chrome` by itself. Text inside the zoom-map canvas
(`.zm-canvas`, scaled by a CSS transform) is never made native: it stays in the picture at the right size. Gradient-filled
text (`background-clip: text`) cannot be native in PowerPoint: keep such headlines out of `--native` so they stay in the picture.

## Limits to tell the user

- Native text uses PowerPoint's font engine, so line breaks can shift slightly (boxes get 8 px of extra width to avoid
  added wraps). The local render uses whatever font replaces Arial on this machine, so it is a worst case.
- Text inside SVG diagrams is part of the picture: edit it in the HTML and re-export.
- Interactive slides (chips, live demos, quizzes) are captured in their initial state.
- Animations are verified by importing into LibreOffice, not PowerPoint: suggest one run-through in PowerPoint before presenting.
- Other slide apps import the PPTX too; some drop part of the animation timing.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `does not look like a light-deck (no go() / steps)` | not a light deck (the script drives the deck's own `go(n)` and `steps`; `--mode image` needs them too). Convert it first ("Convert an existing deck" in SKILL.md) |
| `Playwright is missing` | `pip install --user playwright && python3 -m playwright install chromium` |
| Chromium fails: `libxkbcommon.so.0` (or another `.so`) not found | `sudo apt-get install libxkbcommon0` (or `python3 -m playwright install-deps chromium`); ask first |
| `pip` refuses (externally managed env) | run.sh already installs into `pptx-export/.deps` with `--target`; check network access |
| a chart or count-up is half drawn | `--wait 1500` |
| text box covers part of the diagram or wraps badly | narrow `--native` for that deck, or `--mode image` |
| slide in dark mode | the script forces the light colour scheme; if a deck has its own theme toggle stored elsewhere, reset it in the HTML |
