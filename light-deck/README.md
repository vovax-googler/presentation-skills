# light-deck (agent skill)

> **Disclaimer:** This code is provided "as-is" as a demonstration only to illustrate a potential solution. The code does not constitute a Google product or service of any kind, and Google offers no support, warranties, or liability of any kind with its regard. Whoever chooses to use this code accepts all responsibility related to it, including for its implementation, use, and ongoing maintenance. For the avoidance of doubt, this code is not eligible for the Google Open Source Software Vulnerability Rewards Program.

A skill for AI assistants that builds presentation decks as one self-contained HTML file: a 1600x900 canvas, visual card +
explain card, auto-play animations with Replay, staged click reveals, a named current-slide pill, speaker notes and
presenter-clicker keys. It works in any language, including right-to-left ones (Hebrew, Arabic), and fits the deck to your
own design language: share your website or upload your template and the assistant maps your colours, font and logo onto the
design. It also exports any deck to PowerPoint (`pptx-export/`: editable text, speaker notes, reveal stages as clicks).
Optional component: a Prezi-style zoom map (`components/zoom-map/`).

## Install
Put the `light-deck` folder (with `SKILL.md` at its top) where your assistant loads skills, then start a new session and ask,
for example: "create a presentation about X", "convert deck.html to the light design" or "make a pptx of deck.html".
In a chat-only assistant without a shell, upload the skill files and ask for the deck as a single HTML file: the skill's
"Mode A" assembles it from the shipped engine files.

## Tips for the best result
- Say which language the deck should be in (the assistant will ask).
- Share your organisation's website or upload your own template (PowerPoint, PDF, brand guide or slide screenshots), so the
  deck uses your colours, font and logo. Without one, the base palette is used: clear blues on a pale-blue page.

## Needs
`python3` (builds the deck from fragments). For the render check: a browser and, optionally, Playwright. No network, no web fonts, no npm.
For the PowerPoint export: Playwright with Chromium (`pip install --user playwright && python3 -m playwright install chromium`); `pptx-export/run.sh` installs python-pptx into `pptx-export/.deps` on first run (needs network once).

## Try it by hand
```bash
cp -R template /tmp/my-deck-src && find /tmp/my-deck-src/examples -delete && cd /tmp/my-deck-src && python3 assemble.py --out /tmp/my-deck.html
pptx-export/run.sh /tmp/my-deck.html          # -> /tmp/my-deck.pptx
```

See `DISCLAIMER.md`.
