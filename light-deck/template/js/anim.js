  /* ===== slide animations (auto-play on entry; Replay button / R key) ===== */
  (function () {
    var REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
    var runId = 0;
    var countNodes = [];

    /* per-slide extras, on top of the generic stagger that every slide gets:
       gx/gy = bars that grow (x from the left, y from the bottom), pulse = ring that pulses after the build,
       march = dashed line whose dashes march, count = [selector, target, template with {n}, optional index] */
    var CFG = {
      /* sSlideId: { gx: ['.bar-a'], gy: ['.bar-b'], pulse: ['.ring'], march: ['.loop-arc'],
                     count: [['.num', 15, '{n}'], ['.pct', 70, '~{n}% of traffic', 0]] }
         See examples/anim-cfg-example.js for a worked example config. */
    };

    var SKIP = 'defs,style,title,desc,clipPath,marker,mask,script';
    var ALL = ['a-u', 'a-pt', 'a-f', 'a-draw', 'a-gx', 'a-gy', 'a-pulse', 'a-march'];

    function isBox(el) {
      var cs = getComputedStyle(el);
      var border = parseFloat(cs.borderTopWidth) > 0 || parseFloat(cs.borderLeftWidth) > 0;
      var bg = cs.backgroundColor && cs.backgroundColor !== 'rgba(0, 0, 0, 0)' && cs.backgroundColor !== 'transparent';
      return border || bg || cs.backgroundImage !== 'none';
    }
    function hasOwnText(el) {
      for (var i = 0; i < el.childNodes.length; i++) {
        var n = el.childNodes[i];
        if (n.nodeType === 3 && n.textContent.trim()) return true;
      }
      return false;
    }
    /* collect "units": layout wrappers are looked through, boxes/leaves animate as one piece */
    function units(host, out, depth) {
      Array.prototype.forEach.call(host.children, function (ch) {
        if (ch.matches(SKIP) || ch.matches('.rv1, .rv2')) return;
        var svg = ch instanceof SVGElement;
        if (svg) {
          if (ch.tagName === 'svg' || (ch.tagName === 'g' && ch.children.length >= 2)) { units(ch, out, depth + 1); return; }
          out.push(ch); return;
        }
        if (depth < 4 && ch.children.length >= 2 && !hasOwnText(ch) && !isBox(ch)) { units(ch, out, depth + 1); return; }
        if (depth < 4 && ch.children.length === 1 && !hasOwnText(ch) && !isBox(ch) && !ch.matches('svg')) { units(ch, out, depth + 1); return; }
        out.push(ch);
      });
      return out;
    }
    function kindFor(el) {
      if (!(el instanceof SVGElement)) return 'a-u';
      var tag = el.tagName.toLowerCase(), cs = getComputedStyle(el), hasT = el.hasAttribute('transform');
      if ((tag === 'line' || tag === 'path' || tag === 'polyline') && cs.fill === 'none' && cs.stroke !== 'none' && cs.strokeDasharray === 'none') {
        el.setAttribute('pathLength', '1'); return 'a-draw';
      }
      if (tag === 'circle' && !hasT) return 'a-pt';
      if ((tag === 'rect' || tag === 'ellipse') && !hasT) return 'a-u';
      return 'a-f';
    }
    function mark(el, cls, delay) {
      ALL.forEach(function (c) { el.classList.remove(c); });
      el.classList.add(cls);
      el.style.setProperty('--ad', Math.round(delay) + 'ms');
    }

    function prepare(s) {
      if (s._ap) return;
      s._ap = true;
      var vis = s.querySelector('.visual'), exp = s.querySelector('.explain');
      var groups = [];
      if (vis) groups.push([units(vis, [], 0), 120, 1500]);
      if (exp) groups.push([units(exp, [], 0), 80, 700]);
      if (!vis && !exp) { var card = s.querySelector('.card'); if (card) groups.push([units(card, [], 0), 80, 1100]); }
      groups.forEach(function (g) {
        var list = g[0], start = g[1], span = g[2];
        var step = Math.max(14, Math.min(110, span / Math.max(1, list.length)));
        list.forEach(function (el, i) { mark(el, kindFor(el), start + i * step); });
      });
      var cfg = CFG[s.id] || {};
      ['gx', 'gy'].forEach(function (k) {
        (cfg[k] || []).forEach(function (sel) {
          Array.prototype.forEach.call(s.querySelectorAll(sel), function (el, i) { mark(el, k === 'gx' ? 'a-gx' : 'a-gy', 900 + i * 170); });
        });
      });
      (cfg.pulse || []).forEach(function (sel) {
        Array.prototype.forEach.call(s.querySelectorAll(sel), function (el) { mark(el, 'a-pulse', 1500); });
      });
      (cfg.march || []).forEach(function (sel) {
        Array.prototype.forEach.call(s.querySelectorAll(sel), function (el) {
          var da = (getComputedStyle(el).strokeDasharray || '').split(/[ ,]+/).map(parseFloat).filter(function (x) { return !isNaN(x); });
          var sum = da.reduce(function (a, b) { return a + b; }, 0) || 12;
          el.style.setProperty('--dash', sum);
          mark(el, 'a-march', 900);
        });
      });
      (cfg.count || []).forEach(function (c) {
        var node = s.querySelectorAll(c[0])[c[3] || 0];
        if (node) { node._final = node.textContent; node._count = c; countNodes.push(node); }
      });
    }

    function restoreCounts() {
      countNodes.forEach(function (n) { n.textContent = n._final; });
    }
    function startCounts(s, id) {
      var cfg = CFG[s.id];
      if (!cfg || !cfg.count) return;
      cfg.count.forEach(function (c) {
        var node = s.querySelectorAll(c[0])[c[3] || 0];
        if (!node) return;
        var tpl = c[2], to = c[1];
        if (REDUCED) { node.textContent = node._final; return; }
        node.textContent = tpl.replace('{n}', '0');
        var t0 = performance.now(), delay = 700, dur = 900;
        (function tick(now) {
          if (id !== runId) return;
          var k = Math.min(1, Math.max(0, (now - t0 - delay) / dur)), e = 1 - Math.pow(1 - k, 3);
          node.textContent = tpl.replace('{n}', String(Math.round(to * e)));
          if (k < 1) requestAnimationFrame(tick); else node.textContent = node._final;
        })(t0);
      });
    }

    function enter(s) {
      runId++;
      restoreCounts();
      prepare(s);
      s.classList.remove('play');
      void s.offsetWidth;
      s.classList.add('play');
      startCounts(s, runId);
    }
    window.__animEnter = enter;
    window.__animReplay = function () {
      var s = document.querySelector('.step.active');
      if (s) enter(s);
    };
    document.getElementById('replayBtn').addEventListener('click', function () { window.__animReplay(); });

    /* base-vs-assistant demo: fade the two answers when a prompt chip is clicked */
    document.querySelectorAll('.chip').forEach(function (c) {
      c.addEventListener('click', function () {
        document.querySelectorAll('.democard').forEach(function (d) {
          d.classList.remove('a-swap'); void d.offsetWidth; d.classList.add('a-swap');
        });
      });
    });
  })();
