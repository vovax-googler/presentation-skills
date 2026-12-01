# Zoom map (optional component)

One 1500x700 canvas, filmed by a camera per slide, Prezi-style: Next zooms out just enough to frame the current and the next
part, then zooms in; the part's details fade in when the camera arrives. Use it to walk through a process, a pipeline or a
system one part at a time.

## Add it to a deck

```bash
Z=<skill folder>/components/zoom-map
cp $Z/css/zoom-map.css <deck>/src/css/
cp $Z/js/zoom-map.js   <deck>/src/js/
cp $Z/frag/*.html      <deck>/src/frag/      # example slides: overview + 3 zooms (rename or replace their text)
cp $Z/notes/*.txt      <deck>/src/notes/
cat $Z/order.txt >> <deck>/src/order.txt     # the overview (sMap) must come before its zoom slides
cd <deck>/src && python3 assemble.py
```

Single-file mode (no shell): paste `css/zoom-map.css` with the other CSS where `/*BATCH_CSS*/` sits, and `js/zoom-map.js` with
the other JS where `/*BATCH_JS*/` sits.

## How it works

- Overview slide (`sMap`): `.step.solo.zoom` with `.zm-host[data-focus="all"]`, and the canvas defined **once** in
  `<template id="zmTpl">`. Never copy the canvas markup into other slides.
- Parts are `.zm-n[data-node="NAME"]` boxes positioned with `left/top` (variants `.b` blue, `.o` orange, `.ly` wide layer box).
  Inside: `.zh > b` title, `.zs` one line, `.zo` chips (overview only), `.zd` details (shown on arrival) ending in `.zk`.
  Arrows `.zm-a`, dashed loops `.zm-loop.top/.fix`, label `.zm-lbl`.
- Zoom slides (`sMapPlan`, ...): `.zm-host[data-focus="NAME"]`, optional `.zm-mini[data-focus="NAME"]` mini-map and
  `.zm-chip` step chip (hidden by default in `zoom-map.css`).
- `js/zoom-map.js` clones the template into every host, skips the generic stagger animation on zoom slides, and respects
  reduced motion. Details are canvas pixels: at about 3x zoom, 9 px reads as 27 px.
- Right-to-left decks: box positions are canvas coordinates, so mirror the flow yourself (first box on the right, `←` arrows
  between boxes). The map title and step chip follow the deck direction by themselves. Keep each box title to one line: the
  details start at a fixed height under it.
- If you draw SVG arrows with `<marker>` inside the canvas, define the `<defs>` once in a hidden top-level `<svg>` outside the
  template, so cloned slides don't duplicate marker ids.
