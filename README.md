# presentation-skills

> **Disclaimer:** This code is provided "as-is" as a demonstration only to illustrate a potential solution. The code does not constitute a Google product or service of any kind, and Google offers no support, warranties, or liability of any kind with its regard. Whoever chooses to use this code accepts all responsibility related to it, including for its implementation, use, and ongoing maintenance. For the avoidance of doubt, this code is not eligible for the Google Open Source Software Vulnerability Rewards Program.

Skills for AI assistants that build presentations.

## light-deck

[`light-deck/`](light-deck/) builds a presentation deck as **one self-contained HTML file** and can **export it to PowerPoint (`.pptx`)**.

- **HTML deck:** 1600x900 canvas, visual card + explain card, auto-play animations with Replay, staged click reveals,
  speaker notes, presenter-clicker keys, and an optional Prezi-style zoom map (an overview of a flow, then a camera zoom into
  each box). Runs offline from `file://`.
- **Any language:** asks which language to use; right-to-left languages (Hebrew, Arabic) mirror the layout and the arrow keys.
- **Your design language:** share your organisation's website or upload your own template (PowerPoint, PDF, brand guide or
  slide screenshots) and the assistant maps your colours, font and logo onto the design. Without one, a clean base palette is used.
- **PowerPoint export:** `light-deck/pptx-export/run.sh deck.html` writes `deck.pptx`: cards become pictures, headlines,
  bullets and takeaways become editable text, speaker notes are kept, and reveal stages become clicks. `--mode image` gives
  pictures only (pixel-identical), `--no-anim` gives static slides. Needs Playwright with Chromium; python-pptx installs itself
  on first run. Details: [`light-deck/references/pptx-export.md`](light-deck/references/pptx-export.md).
- **With or without a shell:** with a shell it builds the deck from fragments; in a chat-only assistant it assembles the
  single HTML file from the shipped engine files.

### Install
Copy the `light-deck` folder (with `SKILL.md` at its top) to where your assistant loads skills, start a new session, and ask,
for example: "create a presentation about X", "convert deck.html to the light design" or "make a pptx of deck.html".

### Try it by hand
```bash
cd light-deck
cp -R template /tmp/my-deck-src && find /tmp/my-deck-src/examples -delete
python3 /tmp/my-deck-src/assemble.py --out /tmp/my-deck.html     # build the HTML deck
pptx-export/run.sh /tmp/my-deck.html                             # -> /tmp/my-deck.pptx
```

See [`light-deck/README.md`](light-deck/README.md) and [`light-deck/DISCLAIMER.md`](light-deck/DISCLAIMER.md).
