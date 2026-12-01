# Design rules and lessons (light-deck)

## Tokens (in `head.html` `:root`)
Base palette (clear public-service blues): `--page #f1f7ff` (pale blue page), `--surface-1 #ffffff` (cards), `--surface-2 #eaf1fb`,
text `--text-primary #0c3058` (deep navy) / `--text-secondary #2c4566` / `--text-muted #496482`, `--border`, `--grid #c3cfe7`,
`--series-1` blue `#0068f5` (text-safe `--series-1-ink #0053c4`, wash `--accent-wash #deebfe`),
`--series-2` warm orange `#e8730c` (text-safe `--series-2-ink #a84f00`, wash `--accent-wash-2 #fdeedd`).
Categorical-only companions: `--series-3` teal `#12877a` (`-ink #0b6b60`, `--accent-wash-3`), `--series-4` indigo `#3161e6` (`--accent-wash-4`).
Font: `--font` (system fonts with Hebrew and Arabic fallbacks; no web fonts, so decks run offline). Teal and indigo are close to the
blues: never rely on colour alone, label directly.

## Brand tokens (fit the deck to an organisation's design language)
Override the palette and font in `css/aa-brand-tokens.css`: one `:root { ... }` block, the only slide CSS file where hex is allowed
(`assemble.py` skips its hex lint). Map the brand's colours to roles, not one to one: primary action colour → `--series-1`,
a contrasting brand colour → `--series-2`, headline/ink colour → `--text-primary`, page background → `--page`, card colour →
`--surface-1`. Recompute the `-ink` variants so small labels keep at least 4.5:1 contrast on the surfaces, and keep two accents:
if the brand has only one hue, pick a contrasting second one rather than a second shade of the first. A brand web font can go in
`--font` only if it is embedded (base64 `@font-face`) or installed on every presenting machine; otherwise keep the system stack.
Logos: embed as a data URI in the tokens file (`--img-logo: url(data:image/png;base64,...)`) so the deck stays one file.

## Language and direction
`deck.json` `lang` (default `en`) and `dir` (`he`, `ar`, `fa`, `ur` default to `rtl`). Layout CSS uses logical properties
(`margin-inline-start`, `padding-inline-start`, `inset-inline-start`, `border-inline-start`, `text-align: end`): use them in slide
CSS too, never `left`/`right` margins or borders, so the deck mirrors cleanly. Charts are the exception: `head.html` keeps every
`svg.mlviz` left-to-right (`direction: ltr`; the SVG `dir` attribute alone is not honoured), so `text-anchor` start/end and x positions
keep their meaning inside a right-to-left page. Give other SVGs `style="direction: ltr"`. Chart labels can still be in the deck language. In right-to-left
decks the Left arrow key is Next. Button labels: English and Hebrew defaults, `deck.json` `"ui"` for other languages.

## Colour roles
- Blue: the thing you end up with (assistant, correct, selected, active class, ML half). Orange: the contrast (base model, problem, caution, held-out, LLM half). Neutral for everything else.
- Eyebrow is blue; add class `llm` on the eyebrow for the second half of a deck (orange).
- h2 colour spans: `<span class="b">` / `<span class="o">`. Tags: `.tag.b/.o/.g/.v/.k`.

## Components in `head.html`
`.card`, `.visual` (`.vhead > .vtitle`, `.body`), `.explain` (`.eyebrow`, `h2`, `ul`, `.takeaway`), `.legend`, `.tag`, `.ghost-btn` (e.g. "Try it live" link in `.vhead`),
`.title-slide` + `.hero-title` + `.title-sub` + `.pill`, `.ag-*` agenda rows, `.pipe/.pnode/.pstep/.define` pipeline, `.chips/.chip/.democard` interactive demo,
`svg.mlviz` classes: `.ax .axl .boundary .p1-.p4 .ld1 .ld2 .ldk .si .c1 .c2 .ck .cn .newring` (text has a surface-coloured halo so it stays legible over lines).
Slide-specific shapes go in `css/<batch>.css`, every rule scoped by `#id`.

## Layout limits (1600x900)
Card inner area about 640 px tall; visual card about 870 px wide; explain card about 470 px wide. Explain card: h2 at most 3 lines at 42 px, 2-3 bullets of at most 3 lines at 23 px, one takeaway. Dense slides: tighten the diagram, never delete facts silently. Minimum 15 px stage text.

## Header pills
The active pill shows `N Name`; others show `N` only (width 24, gap 3). With ~31 slides this fits; the header must stay exactly 1600 px wide (a wider pill row stretches the whole grid and shifts the slide). Names: one or two words.

## Animation engine (`js/anim.js`)
- On entry the engine marks "units" (layout wrappers are looked through, bordered/filled boxes and text leaves animate as one piece) in the visual card then the explain card, and sets `--ad` (delay). Class `play` on the `.step` starts the CSS animations; Replay removes and re-adds it.
- Classes: `a-u` pop, `a-pt` point drop, `a-f` fade, `a-draw` line draw (sets `pathLength=1`; only solid, unfilled lines/paths), `a-gx/a-gy` bar growth, `a-pulse`, `a-march`.
- Always `animation-fill-mode: backwards` (never `both`/`forwards`): a held end state would override the `.rv1/.rv2` reveal opacity.
- Never use CSS `transform` animations on SVG elements that carry a `transform` attribute (rotated axis labels): they get fade-only.
- `CFG[slideId]`: `gx`/`gy` (selectors of bars, staggered), `pulse`, `march`, `count: [selector, target, template with {n}, optional index]`. Count-ups restore their original text on exit and under reduced motion.
- Respect `prefers-reduced-motion`; print shows the finished slide.

## Staged reveals
`data-reveal-stages="N" data-stage="0"` on the section; reveal elements get `.rv1` / `.rv2` (cumulative). Next/PageDown consume stages before changing slide, Back reverses them. The note must say which click reveals what.

## Lessons from converting a 31-slide deck
- 4 neon hues do not map to 2 accents: decide per slide what the colour means; add aqua/violet only for categories.
- Agents drafting fragments must not use the shared Playwright browser; render checks happen once, after assembly, by one session.
- Review the text first. Typical catches: title/body mismatches, labels that no longer match the redrawn diagram, absolutes ("never", "every", "exactly"), claims that were false (post-training changes weights; "same weights" is wrong), API facts that age (look them up, cite the source, hedge with version scope).
- Product and API names change: decide once per deck which name the audience knows, and look up version-specific facts in primary sources (cite them, scope claims by version) instead of trusting memory.
- Check cross-references after any change: concept numbers, agenda rows, "carries forward" lists, notes that name other slides or sessions.
