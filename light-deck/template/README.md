# light-deck template

Source for a light, two-accent slide design
(visual card + explain card, system fonts, auto-play animations, named slide pills, Replay, notes, clicker keys).
Design rules and the build/convert workflow live in the `light-deck` skill that ships this folder (`../SKILL.md`, `../references/`).

## Start a new deck

```bash
cp -R <path to light-deck>/template path/to/my-deck/src && find path/to/my-deck/src/examples -delete   # exemplars stay in the skill
cd path/to/my-deck/src
# edit deck.json (title, brand, lang, dir, out: "../my-deck.html"), order.txt, frag/*.html, notes/*.txt
python3 assemble.py            # writes the deck to deck.json "out"
```

Keep `src/` in git next to the built deck so the fragments stay editable. The built HTML is self-contained
(no web fonts, no network), so it runs from `file://` on stage.

## Layout

| Path | What |
|---|---|
| `head.html` | tokens (`:root`), chrome, component CSS, animation CSS. `{{LANG}}`, `{{DIR}}`, `{{TITLE}}`, `{{BRAND}}`, `{{UI_*}}` labels and `/*BATCH_CSS*/` are filled by `assemble.py`. Edit the shared look here. |
| `tail.html` | footer nav, notes panel, blackout, deck engine (go/stages/notes/keys). `{{UI_*}}` labels, `/*NOTES*/`, `/*BATCH_JS*/` are filled in. |
| `frag/<id>.html` | one `<section class="step" id="<id>" data-chapter data-title>` per slide |
| `notes/<id>.txt` | the speaker note for that slide (one paragraph, HTML allowed) |
| `order.txt` | slide ids in presentation order |
| `css/*.css` | slide-specific CSS, every rule scoped by `#id`, tokens only (no hex). Exception: `css/aa-brand-tokens.css`, a `:root { ... }` block that overrides the palette and font for a brand |
| `js/anim.js` | animation engine + per-slide `CFG` (bars, count-ups, pulses) |
| `js/core.js` | optional slide-specific JS (e.g. an interactive demo); concatenated first |
| `assemble.py` | builds the deck; fails on missing fragment/note, warns on hex colours, old dark-theme names, long slide names, bad CFG keys |
| `verify-snippet.js` | paste into Playwright `browser_evaluate` for the overflow/notes/stage check |
| `examples/` | reference only, not copied into decks: six exemplar slides from a worked deck (reveal stages, pipeline, interactive chips, bars, rings), their notes, `core-demo.js`, `f-thinking.css`, and the example animation `CFG` |

## Language and direction

`deck.json` `lang` sets the language (`en` by default); `he`, `ar`, `fa` and `ur` switch the deck to right-to-left automatically
(or set `"dir": "rtl"`). The layout uses logical CSS properties, so it mirrors without extra CSS. Button labels come with English
and Hebrew defaults; set `"ui": {"back": ..., "next": ..., "replay": ..., "notes": ..., "speaker_notes": ...}` for any other language.

## Optional component

`../components/zoom-map/`: a Prezi-style zoom map (one canvas, one camera position per slide). See its README.

## Keys

Right/PageDown/Space next, Left/PageUp back (reveal stages first; in right-to-left decks Left is next and Right is back), Home/End, `F`/F5 fullscreen, `.`/`b` blackout
(any key restores), `N` notes, `R` replay animation. Typing in an input/textarea never triggers these.
