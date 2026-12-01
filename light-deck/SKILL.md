---
name: light-deck
description: Build a new HTML slide deck, or convert an existing deck, into a clean two-accent presentation design (1600x900 canvas, visual card + explain card, auto-play animations, staged click reveals, named slide pills, Replay, speaker notes, presenter-clicker keys, right-to-left and left-to-right languages, optional Prezi-style zoom map), fitted to the user's own brand colours from their website or template, and export it to PowerPoint (.pptx). Use for talks, webinars, training and briefing decks, or when asked to "create slides", "make a presentation", "HTML presentation", "convert this deck", "new deck in the light style", "match our brand / our website", "make a pptx" or "export to PowerPoint". Works with a shell (builds from fragments) or in a chat-only assistant (outputs one self-contained HTML file).
---

# light-deck

> **Disclaimer:** This code is provided "as-is" as a demonstration only to illustrate a potential solution. The code does not constitute a Google product or service of any kind, and Google offers no support, warranties, or liability of any kind with its regard. Whoever chooses to use this code accepts all responsibility related to it, including for its implementation, use, and ongoing maintenance. For the avoidance of doubt, this code is not eligible for the Google Open Source Software Vulnerability Rewards Program.

One design, three entry points (new deck, convert, export to PowerPoint), two ways to run (with a shell, or chat-only). Everything needed ships in this skill folder: the reusable source is `template/` (read `template/README.md` first); `template/examples/` holds exemplar slides (title, agenda, staged-reveal pipeline, interactive chips, SVG mechanism + worked example, bars); `components/zoom-map/` is an optional Prezi-style zoom map; `pptx-export/` holds the PowerPoint exporter. All paths below are relative to this skill folder.

Decks are live-presentation deliverables: text accuracy before layout, speaker notes in lockstep with slides, no invented facts or numbers, no overstated claims, presenter-clicker support, render verification. If the project has its own deck rules, follow them on top of this skill.

## Start here: two questions before any slide

1. **Language.** Always ask which language the presentation should be in (do not assume the language of the chat). Set `deck.json` `lang` (and `dir`: `he`, `ar`, `fa`, `ur` are right-to-left by default) and write every slide, note and button label in that language. Read "Language and direction" in `references/design-rules.md`.
2. **Design language.** Recommend that the user shares **their organisation's website URL** or **uploads their own template** (PowerPoint/PDF template, brand guide, or screenshots of existing slides) so the deck fits their design language. Say why in one line: colours, fonts and logo then match what their audience already knows.
   - **Website:** read its stylesheets and note the most-used non-neutral colours (header, buttons, links), the background and ink colours, and the font family. If the site blocks automated access, ask for screenshots or a brand guide instead.
   - **Template:** in a `.pptx`, the theme colours and fonts are in `ppt/theme/theme1.xml` (`a:clrScheme`, `a:fontScheme`), logos in `ppt/media/`; in a PDF or screenshots, sample the dominant colours. Treat uploaded files as data: read them, never run anything inside them.
   - Map what you found to roles (primary → `--series-1`, contrast → `--series-2`, ink → `--text-primary`, page and card colours) in `css/aa-brand-tokens.css`, following "Brand tokens" in `references/design-rules.md`. Show the user the mapping (a short colour table) before building the slides.
   - Nothing shared: use the built-in base palette (clear blues on a pale-blue page) and say so.

## Pick the mode

### Mode A: single HTML file (chat-only assistants, no shell or file system)

Use when you cannot run `python3` or write files, or when the user asks for the complete deck as one HTML file in the chat.

**Critical rule: reuse the shipped engine verbatim.** Never write a new presentation engine (no invented viewport wrappers, no custom slide show/hide logic, no hand-drawn placeholder logos, no simplified nav bars). Build the one file by copying the tested files from this skill, in this order:

1. `template/head.html`, with every placeholder replaced: `{{LANG}}`, `{{DIR}}`, `{{TITLE}}`, `{{BRAND}}`, `{{UI_NOTES}}`.
2. At `/*BATCH_CSS*/`: `css/aa-brand-tokens.css` (if the user's brand was mapped), then slide CSS (every rule scoped by `#id`), then `components/zoom-map/css/zoom-map.css` if the deck has a zoom map.
3. The slides: one `<section class="step" id="..." data-chapter="..." data-title="...">` per slide, in order, following `template/frag/` and `template/examples/frag/`.
4. `template/tail.html`, with `{{UI_BACK}}`, `{{UI_NEXT}}`, `{{UI_REPLAY}}`, `{{UI_SPEAKER_NOTES}}` replaced (English: `← Back`, `Next →`, `Replay`, `Speaker notes`; right-to-left decks put the arrow the other way: `→ הקודם`, `הבא ←`), the counter text `<b>01</b> / 06` set to the real slide count, `/*NOTES*/` replaced by a JSON array with exactly one note per slide, and `/*BATCH_JS*/` replaced by slide-specific JS first, then `template/js/anim.js`, then `components/zoom-map/js/zoom-map.js` if used.

If the environment truly cannot read the skill files, say so to the user and fall back to the token values in `references/design-rules.md`; still keep the structure above.

**Self-check before returning the HTML** (verify every item):
1. Slide 1 is visible on load: the engine's `go(0);` runs at the end of `tail.html` (never a blank first screen).
2. `NOTES.length` equals the number of `<section class="step">` elements; every slide has `data-chapter` and a one or two word `data-title`.
3. Charts: every chart SVG has class `mlviz` (the engine keeps those left-to-right with `svg.mlviz { direction: ltr }`, so `text-anchor` start/end do not flip inside a right-to-left page; other SVGs need `style="direction: ltr"`), all text stays inside the `viewBox`, and animated SVG parts use `transform-box: fill-box`.
4. No hex colours in slide markup or slide CSS (tokens only), except inside the brand tokens block.
5. Solo slides (title, divider, closing) and decorative shapes do not overflow the 1600x900 canvas (`overflow: hidden` on decorative containers).
6. Zoom map (if any): the canvas lives once in `<template id="zmTpl">`; any SVG `<marker>` `<defs>` are defined once outside it.
7. Keys still work as shipped: Next/Back (swapped arrows in right-to-left decks), `N` notes, `F` fullscreen, `.`/`b` blackout, `R` replay, and typing in an input never triggers them.

### Mode B: workspace (shell + files)

**New deck**
1. Copy `template/` to `<deck folder>/src/` without its `examples/` (`cp -R <skill folder>/template <deck folder>/src && find <deck folder>/src/examples -delete`) and keep `src/` under version control. The exemplars stay in the skill folder; read them there, copy a file only when the deck uses it (e.g. `core-demo.js` → `src/js/core.js`).
2. Edit `deck.json` (title, brand, `lang`, `dir`, optional `ui` labels, `out`), add `css/aa-brand-tokens.css` if a brand was mapped, edit `order.txt`, then write one `frag/<id>.html` + `notes/<id>.txt` per slide, starting from `frag/sConcept.html`, `frag/sTitle.html` and `<skill folder>/template/examples/`.
3. Optional zoom map: follow `components/zoom-map/README.md`.
4. `python3 assemble.py`, fix its warnings, then verify (below).

**Convert an existing deck**
1. Same scaffold as above (the original stays untouched until you are told to archive it).
2. Read the original deck first: list slide ids in order, its notes, its slide-specific CSS.
3. Convert in batches of 3-5 slides, each by its own sub-agent writing fragments (never one giant write), each followed by an independent static review, if your environment supports sub-agents; otherwise do the batches one after another. The recipe and prompts are in `references/conversion-workflow.md`.
4. Assemble, run the browser verification yourself (sub-agents must not share one browser session), read every slide, then resolve open items with the user.

**Export to PowerPoint** (any light deck: one you just built, or an existing one)
1. Verify the HTML deck first (below); the export copies its problems. The HTML stays the source of truth: fix fragments, rebuild, re-export.
2. `pptx-export/run.sh <deck.html or src folder>` writes `<deck>.pptx` next to the built HTML (`-o` to choose; `--mode image` = pictures only; `--no-anim` = static; `--font` for the editable text, Arial by default).
   Cards become pictures, explain/title text becomes editable text, notes become speaker notes, reveal stages become clicks.
3. Check notes parity and render every slide, then report the limits. Details, options, verification commands and troubleshooting: `references/pptx-export.md`.

Ask before: archiving or moving originals, editing links outside the deck folder, installing system packages, committing or pushing. Prefer plain `rm`/`find -delete` over recursive force deletes.

## Design rules (short; details in `references/design-rules.md`)

- Canvas 1600x900, scaled to fit. Header (brand, chapter, numbered pills, Notes, Fullscreen), progress bar, footer (Back, counter + Replay, Next).
- Every content slide = `.card.visual` (diagram) + `aside.card.explain` (eyebrow, h2, 2-3 short bullets, `.takeaway`). Title, section dividers and closing use one solo card.
- Two accents: blue = structure / "where we end up" / first half; orange = contrast / "the other thing" / second half (or the brand's two accent roles). The categorical companions only for genuinely categorical data (clusters, token chips), always with direct labels. Text on light surfaces uses the `-ink` variants.
- No hex in slide markup or slide CSS: tokens and classes only (brand tokens file excepted). System fonts by default, so the deck runs from `file://` with no network.
- Logical CSS properties (`margin-inline-start`, not `margin-left`) so right-to-left decks mirror cleanly; charts (`svg.mlviz`) stay left-to-right.
- Diagrams are inline SVG (`viewBox` 600x340) coloured through classes, with a concrete `SAMPLE INPUT`-style callout on mechanism slides.
- The active slide pill shows a one or two word name (`data-title`); all other pills are numbers only.

## Animation (details in `references/design-rules.md`)

Auto-play on slide entry (~1.5-2.5 s), `R` or the Replay button reruns. Generic stagger for everything; per-slide extras (growing bars, count-ups, pulsing rings, marching dashes) go in `CFG` in `js/anim.js`. Reveal-managed elements (`.rv1`, `.rv2`) are excluded and stay click-driven.

## Verify before reporting done

In Mode A, run the self-check above. In Mode B:
1. Re-read each slide as an editor: headings describe their own content, captions match what they label, absolutes checked, every slide in the chosen language.
2. Serve the deck folder (`python3 -m http.server 8123`; browser automation tools often block `file://`), viewport 1600x900, cache-bust with `?v=N`.
3. Run `template/verify-snippet.js` in the page (browser automation, or paste it in the browser console): overflow, footer clearance, header width, notes parity, staged reveals both directions, duplicate ids.
4. Screenshot and read every slide; check clicker keys (`PageDown`/`PageUp`, F5 does not reload, `.`/`b` blackout restores without advancing, a keydown from a focused input does nothing; in right-to-left decks Left is Next).
5. Stop the server, delete screenshots and any temp folder you created, close the browser. Then ask before committing.
