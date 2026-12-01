# Converting an existing deck (workflow recipe)

Proven on a 31-slide deck, 8 slide batches + the companion playground, each with an independent reviewer (18 agents, ~6 minutes).
Run it as a workflow only if your environment supports it and the user opted in; otherwise convert batch by batch with plain subagents or inline.

## Before launching
1. Scaffold `<deck>/src/` from the template without its exemplars (`cp -R <skill folder>/template <deck>/src && find <deck>/src/examples -delete`), clear `frag/`, `notes/`, `order.txt`. Agents read the exemplars from `<skill folder>/template/examples/`.
2. List the original deck's slide ids in presentation order (`grep -n '<section class="slide"' deck.html`) and write them to `src/order.txt`. Note which slides use staged reveals and which have interactive JS.
3. Choose batches of 3-5 related slides. Give each a one-line hint (what it is, which colours are categorical, anything fragile: QR codes, photos, reveal stages, API facts).
4. Decide the "chapter" naming (`Intro`, `Agenda`, `Concept N · …`, `Wrap-up`) and the one/two word `data-title` per slide.
5. Companion pages (playgrounds) are separate jobs: copy the original, edit in place in several passes, keep ids/anchors/JS, map the old hues to the new tokens, remove web-font links. Update "Try it live" links to the new file name.

## Fragment contract (what each converter agent writes)
`src/frag/<id>.html` (one `<section class="step" id="<original id>" data-chapter data-title>`), `src/notes/<id>.txt` (original note updated for new layout/colours/reveal stages),
`src/css/<batch>.css` (only if needed; scoped `#id`; tokens only), `src/js/<batch>.js` (rare). Agents must not edit `head.html`, `tail.html`, `assemble.py`, other batches' files or the original deck, and must not launch a browser or server.

## Reviewer (fresh agent per batch, static)
Compare against the original line by line: no fact dropped or invented; headings match their content; captions/aria-labels match the new diagram; absolutes softened and listed; classes exist in `head.html` or the batch css; no hex/old theme names; structure and reveal markup consistent with the note; overflow estimate; fix in place.

## Script (for environments with a scriptable multi-agent workflow; adapt `agent()` / `pipeline()` to yours; pass args)
`args = { src: "<abs path to deck>/src", orig: "<abs path to original deck.html>", skill: "<abs path to the light-deck skill folder>", batches: [{key, ids:[...], hint}] }`

```js
export const meta = {
  name: 'light-deck-conversion',
  description: 'Convert a deck to the light two-accent design, then statically review each batch',
  phases: [{ title: 'Convert' }, { title: 'Review' }],
}
const { src: SRC, orig: ORIG, skill: SKILL, batches: BATCHES } = args
const BRIEF = `You are converting slides of a live-presentation HTML deck to the light two-accent design (skill "light-deck", rules in ${SKILL}/references/design-rules.md — read it).
Text accuracy matters more than anything. READ-ONLY: ${ORIG} (the original deck: slides, NOTES array, CSS). READ FIRST: ${SRC}/head.html (design system CSS), ${SKILL}/template/examples/frag/*.html and ${SKILL}/template/examples/notes/*.txt (exemplars), ${SRC}/README.md.
For every slide id you own write, one file per slide with the Write tool (never one giant write): ${SRC}/frag/<id>.html, ${SRC}/notes/<id>.txt, and ${SRC}/css/<batch>.css / ${SRC}/js/<batch>.js only if needed.
Layout: visual card + explain card (solo card only for title/divider/closing). Colours: blue = structure/where we end up, orange = contrast; aqua/violet only for categorical data with direct labels; -ink variants for text; no hex; SVG via classes. Preserve every fact; flag illustrative values in the note; keep original ids; keep reveal stages (rv1/rv2 + data-reveal-stages); demo links point at the new companion file name.
Integrity: grep the original text of your slides for absolutes (always, never, 100%, identical, guaranteed, only, every, exactly) and soften minimally when an exception exists; record each change (original -> new) in claimsFlagged; flag any fact you cannot verify instead of guessing. Do not launch a browser. Return the structured object only.`
const CONV = { type: 'object', properties: { slides: { type: 'array', items: { type: 'object', properties: { id: { type: 'string' }, title: { type: 'string' }, overflowRisk: { type: 'string' }, textChanges: { type: 'array', items: { type: 'string' } } }, required: ['id', 'title', 'overflowRisk', 'textChanges'] } }, claimsFlagged: { type: 'array', items: { type: 'string' } } }, required: ['slides', 'claimsFlagged'] }
const REV = { type: 'object', properties: { fixes: { type: 'array', items: { type: 'string' } }, unresolved: { type: 'array', items: { type: 'string' } }, claimsFlagged: { type: 'array', items: { type: 'string' } } }, required: ['fixes', 'unresolved'] }
phase('Convert')
const out = await pipeline(
  BATCHES,
  b => agent(`${BRIEF}\n\nBATCH "${b.key}", slide ids in order: ${b.ids.join(', ')}.\nHints: ${b.hint}`, { label: `convert:${b.key}`, phase: 'Convert', schema: CONV }),
  (conv, b) => agent(`Independent static reviewer for batch "${b.key}" (${b.ids.join(', ')}). Converter report: ${JSON.stringify(conv)}\nRead ${ORIG}, ${SRC}/head.html and the new fragments/notes/css. Check, in order and FIX in place: (1) text vs original line by line, headings/captions/aria-labels truthful for the new diagram; (2) absolutes and unverifiable claims; (3) classes exist, no hex/old theme names, colour rules; (4) one section per slide with original id, data-chapter, short data-title (1-2 words), reveal markup consistent with the note; (5) note describes the slide as it is now; (6) overflow estimate. Return the structured object only.`, { label: `review:${b.key}`, phase: 'Review', schema: REV }).then(r => ({ batch: b.key, convert: conv, review: r }))
)
return out.filter(Boolean)
```

## After the workflow
1. `python3 assemble.py` (fix warnings), serve, run `verify-snippet.js`, screenshot and read every slide (see SKILL.md "Verify").
2. Collect every `claimsFlagged` / `unresolved` item from the journal (`journal.jsonl` in the workflow transcript dir) and walk them with the user one at a time: short explanation, 2-4 options, a recommended default; look facts up in primary sources first and cite them. Apply all decisions in one batch to fragments/notes, reassemble, re-verify.
3. Add the animation extras to `js/anim.js` `CFG` (bars, count-ups, rings) and give every slide a short `data-title`.
4. Only then: archive the original (`git mv` into `archive/`, fix relative asset paths), update links that pointed at it, ask before committing/pushing.
