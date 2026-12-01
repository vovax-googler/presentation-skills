#!/usr/bin/env python3
"""Assemble a light-deck from fragments.

  python3 assemble.py [--out path.html]

Reads (relative to this script):
  deck.json        {"title": ..., "brand": ..., "lang": "en", "dir": "ltr", "ui": {...}, "out": "../my-deck.html"}
                   (out is relative to this folder; lang/dir default to en/ltr, he/ar/fa/ur default to rtl;
                    "ui" overrides the button labels: back, next, replay, notes, speaker_notes)
  order.txt        one slide id per line, presentation order ('#' comments allowed)
  frag/<id>.html   exactly one <section class="step" id="<id>" data-chapter data-title> per slide
  notes/<id>.txt   the speaker note for that slide (one paragraph, HTML allowed)
  css/*.css        slide-specific CSS, scoped by #id (appended where /*BATCH_CSS*/ sits in head.html)
  js/core.js       optional, concatenated first; then js/*.js alphabetically (anim.js holds the per-slide animation CFG)

Fails on missing fragments/notes. Prints lint warnings (hex colours, old dark-theme names, long slide names).
"""
import json, os, re, sys

D = os.path.dirname(os.path.abspath(__file__))
read = lambda p: open(os.path.join(D, p), encoding='utf-8').read()

cfg = json.loads(read('deck.json'))
ids = [l.split('#')[0].strip() for l in read('order.txt').splitlines()]
ids = [i for i in ids if i]
out = sys.argv[sys.argv.index('--out') + 1] if '--out' in sys.argv else os.path.normpath(os.path.join(D, cfg.get('out', '../deck.html')))

errors, warns = [], []
for i in ids:
    for p in (f'frag/{i}.html', f'notes/{i}.txt'):
        if not os.path.exists(os.path.join(D, p)):
            errors.append('missing ' + p)
if len(set(ids)) != len(ids):
    errors.append('duplicate ids in order.txt')
if errors:
    sys.exit('ERROR: ' + '; '.join(errors))

frags = {i: read(f'frag/{i}.html').strip('\n') for i in ids}
notes = [read(f'notes/{i}.txt').strip() for i in ids]

OLD = re.compile(r'(?<![\w-])(cyan|lime|violet|rose|ink-dim|ink-faint|spectrum|glow)(?![\w-])', re.I)  # bare names only: theme classes like g-violet-red are fine
for i, f in frags.items():
    m = re.search(r'<section class="step[^"]*" id="([^"]+)"([^>]*)>', f)
    if not m or m.group(1) != i:
        warns.append(f'{i}: fragment must contain <section class="step" id="{i}" ...>')
        continue
    attrs = m.group(2)
    t = re.search(r'data-title="([^"]*)"', attrs)
    if not t or not re.search(r'data-chapter="[^"]+"', attrs):
        warns.append(f'{i}: needs data-chapter and data-title')
    elif len(t.group(1).split()) > 2 and len(t.group(1)) > 14:
        warns.append(f'{i}: data-title "{t.group(1)}" is long for the slide pill (aim for one or two words)')
    if re.search(r'#[0-9a-fA-F]{3,6}\b', f):
        warns.append(f'{i}: hex colour in markup (use var(--tokens) or classes)')
    if OLD.search(f):
        warns.append(f'{i}: old dark-theme name found')

css_parts, js_parts = [], []
cdir = os.path.join(D, 'css')
for f in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:  # css/ is optional (empty folders are not kept in git)
    if f.endswith('.css'):
        c = open(os.path.join(cdir, f), encoding='utf-8').read()
        if 'brand-tokens' not in f and re.search(r'#[0-9a-fA-F]{3,6}\b', c):  # css/aa-brand-tokens.css is the one place hex is allowed
            warns.append(f'css/{f}: hex colour (use var(--tokens))')
        css_parts.append(c)
jdir = os.path.join(D, 'js')
order = (['core.js'] if os.path.exists(os.path.join(jdir, 'core.js')) else []) + [f for f in sorted(os.listdir(jdir)) if f.endswith('.js') and f != 'core.js']
for f in order:
    js_parts.append(open(os.path.join(jdir, f), encoding='utf-8').read())

head, tail = read('head.html'), read('tail.html')
title = cfg.get('title', 'Deck'); brand = cfg.get('brand', 'Deck')
lang = cfg.get('lang', 'en')
direction = cfg.get('dir', 'rtl' if lang.split('-')[0] in ('he', 'ar', 'fa', 'ur') else 'ltr')
UI = {'en': {'back': 'Back', 'next': 'Next', 'replay': 'Replay', 'notes': 'Notes', 'speaker_notes': 'Speaker notes'},
      'he': {'back': 'הקודם', 'next': 'הבא', 'replay': 'הפעלה חוזרת', 'notes': 'הערות', 'speaker_notes': 'הערות דובר'}}
ui = dict(UI.get(lang.split('-')[0], UI['en']), **cfg.get('ui', {}))
rtl = direction == 'rtl'
ui['back'] = ('→ ' if rtl else '← ') + ui['back']   # arrows point the way the slides move
ui['next'] = ui['next'] + (' ←' if rtl else ' →')
head = (head.replace('{{LANG}}', lang).replace('{{DIR}}', direction)
            .replace('{{TITLE}}', title).replace('{{BRAND}}', brand).replace('{{UI_NOTES}}', ui['notes'])
            .replace('/*BATCH_CSS*/', '\n'.join(css_parts)))
for k in ('back', 'next', 'replay', 'speaker_notes'):
    tail = tail.replace('{{UI_%s}}' % k.upper(), ui[k])
tail = tail.replace('/*NOTES*/', json.dumps(notes, ensure_ascii=False, indent=2)).replace('/*BATCH_JS*/', '\n'.join(js_parts))
tail = tail.replace('<b>01</b> / 06', '<b>01</b> / %02d' % len(ids))

# animation CFG keys must be real slide ids
anim = open(os.path.join(jdir, 'anim.js'), encoding='utf-8').read() if os.path.exists(os.path.join(jdir, 'anim.js')) else ''
m = re.search(r'var CFG = \{(.*?)\n    \};', anim, re.S)
if m:
    for k in re.findall(r'^\s{6}(\w+):\s*\{', m.group(1), re.M):
        if k not in ids:
            warns.append(f'anim.js CFG key "{k}" is not a slide id')

os.makedirs(os.path.dirname(out), exist_ok=True)
open(out, 'w', encoding='utf-8').write(head + '\n\n'.join(frags[i] for i in ids) + '\n\n' + tail)
print(f'{len(ids)} slides, {len(notes)} notes -> {out}')
for w in warns:
    print('WARN:', w)
