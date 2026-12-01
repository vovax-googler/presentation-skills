#!/usr/bin/env python3
"""Convert a light-deck HTML presentation into a PowerPoint (.pptx).

  python3 html2pptx.py <deck.html | deck src folder> [...] [-o out.pptx] [options]

  - Every `.card` is screenshotted (reveal stage 0) and placed as a picture at its exact position.
  - Staged reveals (.rv1, .rv2, ...) become separate pictures / text boxes that appear on click, like on stage.
  - Animations are approximated: a fade transition, then cards and text fade in, staggered, when the slide opens.
  - Text blocks (explain card eyebrow / h2 / bullets / takeaway, title-slide text, card titles) are hidden in the
    screenshot and re-created as native, editable PowerPoint text at the same position, size, colour and weight.
  - Speaker notes (the deck's NOTES array) go into the PPTX notes pages.
  - The web chrome (header pills, progress bar, Back/Next footer) is dropped; a slim native header
    (brand · chapter) and slide number replace it.

--mode image skips the native text (every slide is pure pictures + notes), for maximum visual fidelity.
--no-anim gives static slides at their final state.

A src folder (with deck.json, as made by the light-deck skill) is assembled to a temp file first.
Requires: python-pptx (installed into ./.deps by run.sh) and Playwright with Chromium.
"""
import argparse, json, os, re, subprocess, sys, tempfile
import copy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '.deps'))

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml import parse_xml
from pptx.util import Emu, Pt
from playwright.sync_api import sync_playwright

W, H = 1600, 900                 # light-deck canvas
EMU_PX = 12192000 // W           # 16:9 slide is 12192000 EMU (13.333 in) wide -> 7620 EMU per canvas px
PT_PX = 0.6                      # 1 canvas px = 1/120 in = 0.6 pt

# Default text blocks turned into native text. Nested matches are skipped (outermost wins);
# ul/ol are expanded to one text box per li so bullet spacing stays exact.
NATIVE = ', '.join([
    '.explain .eyebrow', '.explain h2', '.explain h3', '.explain h4', '.explain p', '.explain li', '.explain .takeaway',
    '.vhead .vtitle', '.solo .vtitle', '.hero-title', '.title-sub', '.solo h1', '.solo h2', '.solo h3', '.solo p',
])

# Injected into the page before capturing: drop web chrome, let the stage fill the 16:9 canvas.
PRINT_CSS = """
header.top, footer.nav, .notes-panel, .blackout { display: none !important; }
.deck { grid-template-rows: 1fr !important; transform: none !important; left: 0 !important; top: 0 !important; }
.__pp-hide, .__pp-hide * { color: transparent !important; -webkit-text-fill-color: transparent !important;
                           text-shadow: none !important; text-decoration-color: transparent !important; }
"""
# Decks whose chrome already overlays the stage (full-bleed themes) keep their own padding.
PAD_CSS = "main.stage { padding: 72px 56px 56px !important; }"

# Runs in the page. Shows slide n at its final state and returns its layout + text structure.
EXTRACT_JS = r"""
([n, nativeSel, full]) => {
  go(n);
  const s = steps[n];
  if (s.dataset.revealStages) s.dataset.stage = s.dataset.revealStages;
  document.querySelectorAll('.__pp-hide').forEach(e => e.classList.remove('__pp-hide'));

  const deckR = document.getElementById('deck').getBoundingClientRect();
  const box = el => { const r = el.getBoundingClientRect(); return [r.left - deckR.left, r.top - deckR.top, r.width, r.height]; };
  const visible = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && parseFloat(cs.opacity) > 0.05; };
  // reveal stage an element belongs to: nearest .rvN on it or an ancestor (0 = visible from the start)
  const rvOf = el => { for (let e = el; e && e !== s; e = e.parentElement) {
    const m = (e.getAttribute('class') || '').match(/\brv(\d+)\b/); if (m) return +m[1]; } return 0; };
  const rvEls = Array.from(s.querySelectorAll('[class*="rv"]')).filter(e => /\brv\d+\b/.test(e.getAttribute('class') || ''))
                     .filter(e => rvOf(e.parentElement) === 0);
  window.__ppRv = rvEls.map(el => ({ el, stage: rvOf(el) }));

  const cards = Array.from(s.querySelectorAll('.card')).filter(c => !c.parentElement.closest('.card'));
  const shots = full ? [[0, 0, deckR.width, deckR.height]] : (cards.length ? cards : [s]).map(box);

  // pick native text targets
  let targets = [];
  if (nativeSel) {
    const cand = Array.from(s.querySelectorAll(nativeSel)).filter(el => !el.closest('svg') && !el.closest('.zm-canvas'));  // zoom-map text is scaled: keep it in the picture
    targets = cand.filter(el => !cand.some(o => o !== el && o.contains(el)))
                  .filter(el => visible(el) && el.textContent.trim());
  }

  const BLOCK = /^(block|list-item|flex|grid|table|flow-root)$/;
  const rgb = c => { const m = c.match(/[\d.]+/g); return m ? [+m[0], +m[1], +m[2], m.length > 3 ? +m[3] : 1] : [0, 0, 0, 1]; };
  const isMono = f => /mono|menlo|consolas|courier/i.test(f);

  const blocks = targets.map(el => {
    const cs = getComputedStyle(el);
    const r = box(el);
    const pl = parseFloat(cs.paddingLeft) + parseFloat(cs.borderLeftWidth), pr = parseFloat(cs.paddingRight) + parseFloat(cs.borderRightWidth);
    const pt = parseFloat(cs.paddingTop) + parseFloat(cs.borderTopWidth), pb = parseFloat(cs.paddingBottom) + parseFloat(cs.borderBottomWidth);
    const paras = [];
    let cur = null;
    const newPara = (pcs) => {
      if (cur && cur.runs.length) paras.push(cur);
      const lh = parseFloat(pcs.lineHeight);
      cur = { runs: [], align: pcs.textAlign, dir: pcs.direction, lineHeight: isNaN(lh) ? parseFloat(pcs.fontSize) * 1.25 : lh, spaceAfter: 0 };
    };
    const walk = (node, inheritedCs) => {
      node.childNodes.forEach(ch => {
        if (ch.nodeType === 3) {
          let t = ch.textContent.replace(/\s+/g, ' ');
          if (!t) return;
          const pcs = getComputedStyle(ch.parentElement);
          if (pcs.textTransform === 'uppercase') t = t.toUpperCase();
          const c = rgb(pcs.color);
          cur.runs.push({ text: t, size: parseFloat(pcs.fontSize), bold: parseInt(pcs.fontWeight, 10) >= 600,
                          italic: pcs.fontStyle === 'italic', color: c, mono: isMono(pcs.fontFamily),
                          spacing: parseFloat(pcs.letterSpacing) || 0 });
        } else if (ch.nodeType === 1) {
          const ccs = getComputedStyle(ch);
          if (ccs.display === 'none' || ch.tagName === 'svg' || ch.tagName === 'STYLE') return;
          if (ch.tagName === 'BR') { newPara(inheritedCs); return; }
          if (BLOCK.test(ccs.display)) {
            newPara(ccs); walk(ch, ccs);
            if (cur) cur.spaceAfter = parseFloat(ccs.marginBottom) || 0;
            newPara(inheritedCs);
          } else walk(ch, inheritedCs);
        }
      });
    };
    newPara(cs); walk(el, cs); newPara(cs);
    // trim whitespace at paragraph edges, drop empty paragraphs
    paras.forEach(p => {
      if (p.runs.length) { p.runs[0].text = p.runs[0].text.replace(/^\s+/, ''); const l = p.runs[p.runs.length - 1]; l.text = l.text.replace(/\s+$/, ''); }
      p.runs = p.runs.filter(x => x.text);
    });
    el.classList.add('__pp-hide');
    return { box: [r[0] + pl, r[1] + pt, r[2] - pl - pr, r[3] - pt - pb], paras: paras.filter(p => p.runs.length), stage: rvOf(el) };
  });

  // notes: the template's NOTES array, or (older light decks) a hidden .notes div inside the slide
  const tmp = document.createElement('div');
  tmp.innerHTML = (typeof NOTES !== 'undefined' ? NOTES[n] : (s.querySelector('.notes') || {}).innerHTML) || '';
  return { id: s.id || s.dataset.id || 's' + (n + 1), chapter: s.dataset.chapter || '', title: s.dataset.title || '', shots, blocks,
           stages: parseInt(s.dataset.revealStages || '0', 10),
           note: tmp.textContent.replace(/\s+/g, ' ').trim() };
}
"""

# Sets the active slide's reveal stage and returns the boxes of the staged elements that appear at it.
STAGE_JS = r"""
k => {
  const s = steps.find(x => x.classList.contains('active'));
  s.dataset.stage = String(k);
  const d = document.getElementById('deck').getBoundingClientRect();
  return (window.__ppRv || []).filter(r => r.stage === k).map(r => r.el.getBoundingClientRect())
    .filter(r => r.width > 0 && r.height > 0).map(r => [r.left - d.left, r.top - d.top, r.width, r.height]);
}
"""


def resolve_input(path, tmpdir):
    """Return (HTML path, deck name, folder of the built deck); assemble a light-deck src folder first if needed."""
    path = os.path.abspath(path)
    if os.path.isdir(path):
        if not os.path.exists(os.path.join(path, 'assemble.py')):
            sys.exit(f'ERROR: {path} is a folder without assemble.py (expected a light-deck src folder)')
        built = os.path.normpath(os.path.join(path, json.load(open(os.path.join(path, 'deck.json'))).get('out', '../deck.html')))
        name = os.path.splitext(os.path.basename(built))[0]
        out = os.path.join(tmpdir, name + '.html')
        subprocess.run([sys.executable, os.path.join(path, 'assemble.py'), '--out', out], check=True)
        return out, name, os.path.dirname(built)
    return path, os.path.splitext(os.path.basename(path))[0], os.path.dirname(path)


def css_color(c, page_rgb):
    """rgba -> RGBColor, alpha-blended onto the page colour (PowerPoint text has no per-run alpha in python-pptx)."""
    r, g, b, a = c
    pr, pg, pb = page_rgb
    return RGBColor(*(round(v * a + p * (1 - a)) for v, p in ((r, pr), (g, pg), (b, pb))))


def emu(px):
    return Emu(int(round(px * EMU_PX)))


def add_text_block(slide, blk, font, mono_font, page_rgb):
    x, y, w, h = blk['box']
    # small slack: PowerPoint and Chromium metrics differ, never let a line wrap that did not wrap in the browser
    # (RTL text is right-aligned, so the slack goes on the left)
    rtl_box = any(p.get('dir') == 'rtl' for p in blk['paras'])
    tb = slide.shapes.add_textbox(emu(x - 8 if rtl_box else x), emu(y), emu(w + 8), emu(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, p in enumerate(blk['paras']):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.line_spacing = Pt(p['lineHeight'] * PT_PX)
        para.space_after = Pt(p['spaceAfter'] * PT_PX)
        rtl = p.get('dir') == 'rtl'
        if rtl:  # right-to-left paragraph (Hebrew, Arabic): start/end swap sides
            para._p.get_or_add_pPr().set('rtl', '1')
            para.alignment = {'center': PP_ALIGN.CENTER, 'left': PP_ALIGN.LEFT, 'end': PP_ALIGN.LEFT}.get(p['align'], PP_ALIGN.RIGHT)
        else:
            para.alignment = {'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT, 'end': PP_ALIGN.RIGHT}.get(p['align'], PP_ALIGN.LEFT)
        for r in p['runs']:
            run = para.add_run()
            run.text = r['text']
            f = run.font
            f.name = mono_font if r['mono'] else font
            f.size = Pt(round(r['size'] * PT_PX * 2) / 2)
            f.bold = r['bold']
            f.italic = r['italic']
            f.color.rgb = css_color(r['color'], page_rgb)
            if rtl:  # RTL scripts render with the complex-script font, not the latin one
                rpr = run._r.get_or_add_rPr()
                latin = rpr.find(qn('a:latin'))
                cs = rpr.makeelement(qn('a:cs'), {'typeface': f.name})
                (latin.addnext(cs) if latin is not None else rpr.append(cs))
            if r['spacing']:  # letter-spacing, in hundredths of a point
                run._r.get_or_add_rPr().set('spc', str(int(round(r['spacing'] * PT_PX * 100))))
    return tb


def add_chrome(slide, brand, chapter, n, total, font, ink, rtl=False):
    """Slim header (brand · chapter, top left) and slide number (bottom right), like the web deck's chrome; mirrored for RTL decks."""
    def line(x, y, w, align, parts):
        tf = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(28)).text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        if rtl:
            p._p.get_or_add_pPr().set('rtl', '1')
        for text, size, bold, color in parts:
            run = p.add_run()
            run.text = text
            run.font.name, run.font.size, run.font.bold, run.font.color.rgb = font, Pt(size * PT_PX), bold, color
            if rtl:
                rpr = run._r.get_or_add_rPr()
                rpr.find(qn('a:latin')).addnext(rpr.makeelement(qn('a:cs'), {'typeface': font}))
    head = [(brand, 18, True, ink['primary'])] if brand else []
    if chapter:
        head += [('  ·  ' if brand else '', 17, False, ink['muted']), (chapter, 17, False, ink['secondary'])]
    if head:
        line(W - 56 - 1000 if rtl else 56, 26, 1000, PP_ALIGN.RIGHT if rtl else PP_ALIGN.LEFT, head)
    num = [(f'{n} / {total}', 14, False, ink['muted'])]
    if rtl:  # keep the number LTR ("3 / 10"), bottom left
        tf = slide.shapes.add_textbox(emu(56), emu(H - 42), emu(200), emu(28)).text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        r = tf.paragraphs[0].add_run(); r.text = num[0][0]
        r.font.name, r.font.size, r.font.color.rgb = font, Pt(14 * PT_PX), ink['muted']
    else:
        line(W - 56 - 200, H - 42, 200, PP_ALIGN.RIGHT, num)


P_NS = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'


def add_animations(slide, entrance, clicks):
    """Fade transition, then `entrance` [(shape, delay ms)] fade in automatically when the slide opens,
    then each list in `clicks` fades in on one click (the deck's reveal stages)."""
    ids = iter(range(3, 10_000))
    builds = []

    def fade(shape, delay, node):
        spid = shape.shape_id
        if shape.has_text_frame:
            builds.append(spid)
        tgt = f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
        return (f'<p:par><p:cTn id="{next(ids)}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="{node}">'
                f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
                f'<p:set><p:cBhvr><p:cTn id="{next(ids)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>{tgt}'
                f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
                f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{next(ids)}" dur="450"/>{tgt}</p:cBhvr></p:animEffect>'
                f'</p:childTnLst></p:cTn></p:par>')

    def group(items, auto):
        # items: [(shape, delay)]; the first effect starts the group, the rest run with it at their own delay
        cond = '<p:cond delay="indefinite"/>' + ('<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>' if auto else '')
        outer, inner = next(ids), next(ids)
        first = 'afterEffect' if auto else 'clickEffect'
        effects = ''.join(fade(sh, d, first if i == 0 else 'withEffect') for i, (sh, d) in enumerate(items))
        return (f'<p:par><p:cTn id="{outer}" fill="hold"><p:stCondLst>{cond}</p:stCondLst><p:childTnLst>'
                f'<p:par><p:cTn id="{inner}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
                f'{effects}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>')

    groups = ([group(entrance, True)] if entrance else []) + \
             [group([(sh, i * 60) for i, sh in enumerate(c)], False) for c in clicks if c]
    sld = slide._element
    sld.append(parse_xml(f'<p:transition {P_NS} spd="med"><p:fade/></p:transition>'))
    if not groups:
        return
    bld = ''.join(f'<p:bldP spid="{i}" grpId="0"/>' for i in dict.fromkeys(builds))
    sld.append(parse_xml(
        f'<p:timing {P_NS}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
        f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>{"".join(groups)}'
        f'</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
        f'</p:childTnLst></p:cTn></p:par></p:tnLst>' + (f'<p:bldLst>{bld}</p:bldLst>' if bld else '') + '</p:timing>'))


def convert(html, out, args, tmpdir, deck_dir=None):
    args = copy.copy(args)   # full-bleed detection adjusts options per deck
    prs = Presentation()
    prs.slide_width, prs.slide_height = emu(W), emu(H)
    blank = prs.slide_layouts[6]
    native = None if args.mode == 'image' else (args.native or NATIVE)

    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except Exception as e:  # missing browser or system libraries: show the fix, not the Playwright trace
            lib = next((l for l in str(e).splitlines() if 'shared libraries' in l), '')
            sys.exit('ERROR: Chromium did not start.\n' + (f'  {lib.strip()}\n  fix: python3 -m playwright install-deps chromium'
                     '  (or: sudo apt-get install libxkbcommon0)' if lib else f'  {str(e).splitlines()[0]}\n'
                     '  fix: python3 -m playwright install chromium'))
        page = browser.new_page(viewport={'width': W, 'height': H}, device_scale_factor=args.scale, reduced_motion='reduce', color_scheme='light')
        page.goto('file://' + html)
        if not page.evaluate("typeof go === 'function' && typeof steps !== 'undefined'"):
            sys.exit(f'ERROR: {html} does not look like a light-deck (no go() / steps)')
        # decks that mark themselves full-bleed (<html data-deck-full-bleed>: art bleeding off cards, own chrome):
        # one full-slide picture per slide, no added header or slide number
        if page.evaluate("document.documentElement.hasAttribute('data-deck-full-bleed')"):
            args.full_bleed = args.no_chrome = True
            print('  data-deck-full-bleed: --full-bleed --no-chrome')
        if args.font is None:
            args.font = 'Arial'
        page.add_style_tag(content=PRINT_CSS + ('' if args.full_bleed else PAD_CSS))
        total = page.evaluate('steps.length')
        deck_rtl = page.evaluate("getComputedStyle(document.documentElement).direction") == 'rtl'
        brand = page.evaluate("(document.querySelector('.brand')||{}).textContent||''").strip()
        page_rgb = tuple(int(v) for v in re.findall(r'\d+', page.evaluate("getComputedStyle(document.body).backgroundColor"))[:3])
        # resolve the deck's text tokens to RGB through a probe element
        ink = {k: RGBColor(*(int(v) for v in re.findall(r'\d+', page.evaluate(
            "t => { const e = document.createElement('i'); e.style.color = 'var(' + t + ')'; document.body.appendChild(e);"
            " const c = getComputedStyle(e).color; e.remove(); return c; }", '--text-' + k))[:3]))
            for k in ('primary', 'secondary', 'muted')}

        for n in range(total):
            info = page.evaluate(EXTRACT_JS, [n, native, args.full_bleed])
            page.wait_for_timeout(args.wait)   # let reduced-motion animations, count-ups and fonts settle

            slide = prs.slides.add_slide(blank)
            bg = slide.background.fill
            bg.solid()
            bg.fore_color.rgb = RGBColor(*page_rgb)

            def picture(name, x, y, w, h, pad=0):
                x, y = max(0, x - pad), max(0, y - pad)
                w, h = min(W - x, w + 2 * pad), min(H - y, h + 2 * pad)
                png = os.path.join(tmpdir, f'{n:02d}_{name}.png')
                page.screenshot(path=png, clip={'x': x, 'y': y, 'width': w, 'height': h})
                return slide.shapes.add_picture(png, emu(x), emu(y), emu(w), emu(h))

            # cards at stage 0 (or the final state with --no-anim), then each reveal stage's elements on top
            stages = 0 if args.no_anim else info['stages']
            page.evaluate(STAGE_JS, 0 if stages else info['stages'])
            page.wait_for_timeout(args.wait)
            cards = [picture(f'c{k}', *b) for k, b in enumerate(info['shots'])]
            clicks = [[] for _ in range(stages)]
            for k in range(1, stages + 1):
                boxes = page.evaluate(STAGE_JS, k)
                page.wait_for_timeout(args.wait)
                if boxes:
                    clicks[k - 1] = [picture(f's{k}_{i}', *b, pad=3) for i, b in enumerate(boxes)]
                else:   # reveal done with slide-specific CSS (no .rv1/.rv2): capture the cards again at this stage
                    clicks[k - 1] = [picture(f's{k}_c{i}', *b) for i, b in enumerate(info['shots'])]
            entrance = [(c, 150 * i) for i, c in enumerate(cards)]
            for i, blk in enumerate(info['blocks']):
                tb = add_text_block(slide, blk, args.font, args.mono_font, page_rgb)
                if 0 < blk['stage'] <= stages:
                    clicks[blk['stage'] - 1].append(tb)
                else:
                    entrance.append((tb, 300 + 70 * len(entrance)))
            if not args.no_chrome:
                add_chrome(slide, brand, info['chapter'], n + 1, total, args.font, ink, deck_rtl)
            if info['note']:
                slide.notes_slide.notes_text_frame.text = info['note']
            slide.name = info['title'] or info['id']
            add_animations(slide, [] if args.no_anim else entrance, clicks)
            extra = f', {stages} click reveal(s)' if stages else ''
            print(f"  {n + 1:2d}/{total} {info['id']:<16} {len(info['shots'])} card(s), {len(info['blocks'])} text box(es){extra}")
        browser.close()

    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    prs.save(out)
    print(f'{total} slides -> {out}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('inputs', nargs='+', help='light-deck HTML file(s) or src folder(s) with deck.json')
    ap.add_argument('-o', '--out', help='output .pptx (single input) or folder (default: next to the deck HTML)')
    ap.add_argument('--mode', choices=['native', 'image'], default='native',
                    help='native: pictures + editable text (default); image: pictures only')
    ap.add_argument('--font', default=None, help='font for native text (default Arial: present on most machines; pass the brand font only if every presenting machine has it)')
    ap.add_argument('--mono-font', default='Consolas', help='font for code / monospace runs')
    ap.add_argument('--native', help='CSS selector list of text blocks to make native (overrides the default)')
    ap.add_argument('--scale', type=float, default=2, help='screenshot pixel density (default 2 = 3200x1800 per slide)')
    ap.add_argument('--wait', type=int, default=150, help='ms to wait per slide before capturing')
    ap.add_argument('--no-anim', action='store_true', help='no transition / fade-ins / click reveals: final state only')
    ap.add_argument('--full-bleed', action='store_true',
                    help='capture each slide as one full-slide picture (keeps art that bleeds off cards, logos, page background); '
                         'native text still goes on top. For branded decks whose chrome overlays the stage')
    ap.add_argument('--no-chrome', action='store_true', help='omit the brand · chapter header and slide number')
    args = ap.parse_args()

    with tempfile.TemporaryDirectory(prefix='html2pptx-') as tmpdir:
        for src in args.inputs:
            html, name, deck_dir = resolve_input(src, tmpdir)
            if args.out and args.out.endswith('.pptx'):
                if len(args.inputs) > 1:
                    sys.exit('ERROR: -o file.pptx only works with one input; pass a folder instead')
                out = args.out
            else:
                out = os.path.join(args.out or deck_dir, name + '.pptx')
            print(f'{src}')
            convert(html, os.path.abspath(out), args, tmpdir, deck_dir)


if __name__ == '__main__':
    main()
