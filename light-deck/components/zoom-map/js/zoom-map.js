  /* Zoom map component: one canvas (<template id="zmTpl"> in the overview slide), a camera per slide.
     Each zoom slide has .zm-host[data-focus="<node>"] ("all" = whole map) and optionally .zm-mini (mini-map) and .zm-chip. Moving between map slides zooms out
     just enough to frame both parts, then zooms into the next one. */
  (function () {
    var tpl = document.getElementById('zmTpl');
    if (!tpl) return;
    var W = 1500, H = 700, MINI = 210 / W;
    var last = null, lastRect = null, prevZoom = false;
    var ALL = { x: 0, y: 0, w: W, h: H };

    function mount(host) {
      var c = tpl.content.firstElementChild.cloneNode(true);
      host.appendChild(c);
      var f = host.dataset.focus;
      if (f !== 'all') {
        if (host.classList.contains('zm-host')) host.classList.add('focused');
        var n = c.querySelector('[data-node="' + f + '"]');
        if (n) n.classList.add('is-focus');
      }
      return c;
    }
    document.querySelectorAll('.zm-host').forEach(mount);
    document.querySelectorAll('.zm-mini').forEach(function (m) { mount(m).style.transform = 'scale(' + MINI + ')'; });
    document.querySelectorAll('.step.zoom').forEach(function (s) { s._ap = true; });

    function rectOf(c, f) {
      if (f === 'all') return ALL;
      var n = c.querySelector('[data-node="' + f + '"]');
      return { x: n.offsetLeft, y: n.offsetTop, w: n.offsetWidth, h: n.offsetHeight };
    }
    function fit(host, r, pad) {
      var hw = host.clientWidth, hh = host.clientHeight;
      var s = Math.min(hw * pad / r.w, hh * pad / r.h);
      return { s: s, tx: hw / 2 - s * (r.x + r.w / 2), ty: hh / 2 - s * (r.y + r.h / 2) };
    }
    function union(a, b, m) {
      var x = Math.min(a.x, b.x) - m, y = Math.min(a.y, b.y) - m;
      return { x: x, y: y, w: Math.max(a.x + a.w, b.x + b.w) + m - x, h: Math.max(a.y + a.h, b.y + b.h) + m - y };
    }
    function T(k) { return 'translate(' + k.tx + 'px,' + k.ty + 'px) scale(' + k.s + ')'; }

    function enter(s) {
      var host = s.querySelector('.zm-host');
      if (!host) { prevZoom = false; last = null; lastRect = null; return; }
      if (prevZoom) s.classList.remove('in-fwd', 'in-back');
      var c = host.querySelector('.zm-canvas');
      var f = host.dataset.focus;
      var r = rectOf(c, f);
      var to = f === 'all' ? fit(host, ALL, 1) : fit(host, r, 0.92);
      var frames = [];
      if (prevZoom && last) {
        frames.push(last);
        if (lastRect && lastRect !== ALL && f !== 'all') frames.push(fit(host, union(lastRect, r, 40), 0.96));
      } else if (f !== 'all') {
        frames.push(fit(host, ALL, 1));
      }
      frames.push(to);
      host.classList.remove('arrived');
      c.style.transform = T(to);
      var arrive = function () { host.classList.add('arrived'); };
      if (frames.length > 1 && c.animate && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
        var a = c.animate(frames.map(function (k, i) {
          return { transform: T(k), offset: frames.length === 3 ? [0, 0.42, 1][i] : i };
        }), { duration: frames.length === 3 ? 1700 : 1300, easing: 'cubic-bezier(.55,0,.25,1)' });
        a.onfinish = arrive;
      } else {
        arrive();
      }
      last = to; lastRect = r; prevZoom = true;
    }

    setTimeout(function () {
      var animEnter = window.__animEnter, animReplay = window.__animReplay;
      window.__animEnter = function (s) { if (animEnter) animEnter(s); enter(s); };
      window.__animReplay = function () {
        if (animReplay) animReplay();
        var s = document.querySelector('.step.active');
        if (s && s.querySelector('.zm-host')) { prevZoom = false; last = null; lastRect = null; enter(s); }
      };
      var a = document.querySelector('.step.active');
      if (a) enter(a);
    }, 0);
  })();
