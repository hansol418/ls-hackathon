/* @ds-bundle: {"format":4,"namespace":"LSJumpUp","components":[]} */
/* LS Jump Up deck runtime: screen fit, page numbers, progress line + easter eggs. Classic script, no network. */
(function () {
  var ARROW = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21V4M5 11l7-7 7 7"/></svg>';
  var PHRASES = ['MSM', '간식왔어요', '빨리빨리 하셨어야죠!!'];
  var EVERY = [20, 45];   /* seconds between flashes in a real deck */
  var opts = { phrases: PHRASES, every: EVERY };

  function fit(root) {
    (root || document).querySelectorAll('.lj-fit').forEach(function (f) {
      var s = f.firstElementChild;
      if (!s || f.__ljFit) return;
      f.__ljFit = true;
      function r() { var k = f.clientWidth / 1280; s.style.transform = 'scale(' + k + ')'; f.style.height = (720 * k) + 'px'; }
      r();
      if (window.ResizeObserver) new ResizeObserver(r).observe(f);
    });
  }

  /* --p: progress line; the closing slide gets lj-slide--done and "수료 100%" */
  function number(root) {
    var slides = Array.prototype.slice.call((root || document).querySelectorAll('.lj-slide'));
    var n = slides.length;
    if (n < 2) return;
    slides.forEach(function (s, i) {
      s.style.setProperty('--p', ((i + 1) / n).toFixed(3));
      var page = s.querySelector('.lj-foot__page');
      if (i === n - 1) {
        s.classList.add('lj-slide--done');
        if (page) page.textContent = '수료 100%';
      } else if (page && !page.textContent.trim()) {
        page.textContent = (i + 1 < 10 ? '0' : '') + (i + 1) + ' / ' + (n < 10 ? '0' : '') + n;
      }
    });
  }

  /* ---------- flash phrases ---------- */
  function pick(a) { return a[Math.floor(Math.random() * a.length)]; }
  function between(r) { return (r[0] + Math.random() * (r[1] - r[0])) * 1000; }

  /* the slide taking up most of the screen (in a scrolling deck or a one-slide preview) */
  function current() {
    var best = null, area = 0, vh = window.innerHeight, vw = window.innerWidth;
    document.querySelectorAll('.lj-slide').forEach(function (s) {
      var r = s.getBoundingClientRect();
      var h = Math.max(0, Math.min(r.bottom, vh) - Math.max(r.top, 0));
      var w = Math.max(0, Math.min(r.right, vw) - Math.max(r.left, 0));
      if (h * w > area) { area = h * w; best = s; }
    });
    return best;
  }

  var MOVES = ['zip', 'peek', 'float', 'swap'];

  /* footer swap: the team name rolls out, the phrase rolls in and stays ~1.8s, then the name comes back */
  function swap(team, phrase) {
    if (team.__ljBusy) return false;
    team.__ljBusy = true;
    var keep = team.textContent;
    team.classList.add('is-out');
    setTimeout(function () {
      team.textContent = phrase; team.classList.add('is-swapped'); team.classList.remove('is-out');
      setTimeout(function () {
        team.classList.add('is-out');
        setTimeout(function () {
          team.textContent = keep; team.classList.remove('is-swapped', 'is-out'); team.__ljBusy = false;
        }, 250);
      }, 1800);
    }, 250);
    return true;
  }

  function flashOn(s, phrase, move) {
    move = move || pick(MOVES);
    var team = s.querySelector('.lj-foot__team');
    if (move === 'swap') { if (team && swap(team, phrase)) return; move = 'float'; }
    if (s.querySelector('.lj-flash')) return;
    var el = document.createElement('span');
    el.className = 'lj-flash lj-flash--' + move;
    el.setAttribute('aria-hidden', 'true');
    el.textContent = phrase;
    s.appendChild(el);
    el.addEventListener('animationend', function () { el.remove(); });
    setTimeout(function () { if (el.parentNode) el.remove(); }, 4000);
  }

  function flash() {
    var s = current();
    if (!s || document.hidden) return;
    var list = (s.getAttribute('data-flash') || '').split('|').filter(Boolean);
    flashOn(s, pick(list.length ? list : opts.phrases));
  }

  function loop() {
    if (window.__ljFlash) return;
    window.__ljFlash = true;
    var s = document.querySelector('[data-flash-every]');
    var every = s ? s.getAttribute('data-flash-every').split(',').map(Number) : opts.every;
    (function next(first) {
      setTimeout(function () { flash(); next(false); }, first ? between([every[0] / 2, every[0]]) : between(every));
    })(true);
  }

  /* ---------- type "jumpup": arrows rise through the slide in view ---------- */
  function jump() {
    var s = current();
    if (!s) return;
    var layer = document.createElement('div');
    layer.className = 'lj-jump';
    for (var i = 0; i < 14; i++) {
      var w = document.createElement('div');
      w.innerHTML = ARROW;
      var a = w.firstChild;
      a.style.left = (4 + Math.random() * 92) + '%';
      a.style.animationDelay = (Math.random() * 0.6) + 's';
      var sz = 28 + Math.random() * 40;
      a.style.width = sz + 'px'; a.style.height = sz + 'px';
      layer.appendChild(a);
    }
    s.appendChild(layer);
    setTimeout(function () { layer.remove(); }, 2600);
  }
  var buf = '';
  function keys() {
    if (window.__ljKeys) return;
    window.__ljKeys = true;
    document.addEventListener('keydown', function (e) {
      if (!e.key || e.key.length !== 1) return;
      buf = (buf + e.key.toLowerCase()).slice(-6);
      if (buf === 'jumpup') { buf = ''; jump(); }
    });
  }

  /* init({ phrases: [...], every: [min, max] seconds, flash: false to turn it off }) */
  function init(o) {
    o = o && !o.nodeType ? o : {};
    if (o.phrases && o.phrases.length) opts.phrases = o.phrases;
    if (o.every) opts.every = o.every;
    fit(); number(); keys();
    if (o.flash !== false) loop();
  }

  window.LSJumpUp = { init: init, fit: fit, number: number, flash: flash, show: function (phrase, move) { var c = current(); if (c) flashOn(c, phrase || pick(opts.phrases), move); }, jump: jump };
})();
