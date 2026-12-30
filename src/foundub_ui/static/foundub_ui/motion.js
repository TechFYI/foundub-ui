/*
 * The product's motion. One module, driven by data attributes, on Motion
 * (motion.dev, foundub_ui/static/foundub_ui/vendor/motion.min.js). Pages never write animation code:
 * a component carries the attribute and this file does the rest.
 *
 *   data-motion="dialog" | "drawer"  <dialog>: fades in and out (drawer: slides); CSS only, app.css
 *   data-motion="pop" | "tip"        [popover] menu, popover, tooltip: fades in and out; CSS only
 *   data-motion="enter"              fades up when a page is first opened (not when the same page reloads
 *                                    for a filter or tab in the query string) and after an htmx swap
 *   data-motion="stagger"            the same for its children, one after the other
 *   data-motion="count"              an integer (optionally with %) counts up once
 *   data-motion="tabs"               an underline slides to the selected tab
 *   data-motion="segmented"          the white pill slides to the selected option
 *   data-motion="toasts"             children slide in from the right, close up when one leaves
 *
 * Overlays are CSS, not JavaScript (app.css, `@starting-style` and `transition-behavior:
 * allow-discrete`): opacity and a few px, no scaling, the backdrop in step, and close()
 * and hidePopover() take effect at once, so focus, `open`, Esc and a click outside behave
 * as without motion while the element fades on its way out.
 * Only what is in view animates; anything below the fold is simply there. Under
 * prefers-reduced-motion nothing moves. Kanban cards lift and settle on drag
 * (SortableJS's choose/end events), and htmx swaps fade in, except polling ones.
 */
(function () {
  'use strict';

  var M = window.Motion;
  var root = document.documentElement;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  var SPRING = { type: 'spring', visualDuration: 0.25, bounce: 0.12 };
  var SNAP = { type: 'spring', visualDuration: 0.3, bounce: 0.2 };
  var ENTER = { duration: 0.3, ease: [0.2, 0, 0, 1] };

  function still() { return !M || reduce.matches; }
  function done() { root.removeAttribute('data-motion-pending'); }

  /* Motion leaves its end state inline; hand the element back to the stylesheet. */
  function settle(el, anim) {
    var clear = function () { ['transform', 'opacity', 'scale', 'translate'].forEach(function (p) { el.style.removeProperty(p); }); };
    if (anim && anim.finished) anim.finished.then(clear, clear); else clear();
    return anim;
  }
  function play(el, keyframes, options) {
    if (still()) return null;
    return settle(el, M.animate(el, keyframes, options));
  }
  function inView(el) {
    var r = el.getBoundingClientRect();
    return r.bottom > 0 && r.top < window.innerHeight && r.width > 0;
  }

  /* Content entering ------------------------------------------------------- */

  var ITEMS = '[data-motion="enter"], [data-motion="stagger"] > *';

  function enter(scope) {
    var found = [];
    if (scope.matches && scope.matches(ITEMS)) found.push(scope);
    if (scope.querySelectorAll) found.push.apply(found, scope.querySelectorAll(ITEMS));
    /* An item inside another item rides along with its parent. */
    var set = new Set(found);
    var items = found.filter(function (el) {
      for (var p = el.parentElement; p; p = p.parentElement) if (set.has(p)) return false;
      return !el.hidden && el.getAttribute('aria-hidden') !== 'true' && inView(el);
    });
    if (still() || !items.length) return;
    items.forEach(function (el) { el.style.opacity = '0'; });
    items.forEach(function (el, i) {
      settle(el, M.animate(el, { opacity: [0, 1], y: [8, 0] }, Object.assign({ delay: Math.min(i, 10) * 0.03 }, ENTER)));
    });
  }

  function count(scope) {
    var els = scope.querySelectorAll ? Array.prototype.slice.call(scope.querySelectorAll('[data-motion="count"]')) : [];
    if (scope.matches && scope.matches('[data-motion="count"]')) els.push(scope);
    els.forEach(function (el) {
      if (still() || el.dataset.counted || !inView(el)) return;
      var m = /^(\D*?)(\d{1,6})(%?)$/.exec(el.textContent.trim());
      if (!m || el.children.length) return;
      el.dataset.counted = '1';
      var to = parseInt(m[2], 10), pre = m[1], post = m[3];
      M.animate(0, to, { duration: Math.min(0.8, 0.3 + to / 400), ease: [0.2, 0, 0, 1], onUpdate: function (v) { el.textContent = pre + Math.round(v) + post; } });
    });
  }

  /* Sliding indicators: tabs and segmented control -------------------------- */

  var INDICATOR = {
    tabs: 'pointer-events-none absolute -bottom-px left-0 h-0.5 rounded-full bg-selected',
    segmented: 'pointer-events-none absolute top-1 left-0 h-7 rounded-md border border-border bg-surface shadow-xs'
  };
  function current(box) {
    var all = box.querySelectorAll('[aria-selected="true"], [aria-current="page"], label:has(input:checked)');
    for (var i = 0; i < all.length; i++) if (all[i].closest('[data-motion="tabs"], [data-motion="segmented"]') === box) return all[i];
    return null;
  }
  function slide(box, animate) {
    var bar = box.querySelector(':scope > [data-motion-indicator]');
    var on = current(box);
    if (!bar || !on || !on.offsetWidth) { if (bar) bar.hidden = true; return; }
    bar.hidden = false;
    var to = { x: on.offsetLeft, width: on.offsetWidth };
    if (box.dataset.motion === 'segmented') to.y = on.offsetTop - 4;
    if (animate && !still() && bar.dataset.placed) M.animate(bar, to, SPRING);
    else M.animate(bar, to, { duration: 0 });
    bar.dataset.placed = '1';
  }
  function indicators(scope) {
    if (!M) return;
    (scope.querySelectorAll ? scope.querySelectorAll('[data-motion="tabs"], [data-motion="segmented"]') : []).forEach(function (box) {
      if (box.dataset.motionReady) return;
      var bar = document.createElement('span');
      bar.setAttribute('aria-hidden', 'true');
      bar.setAttribute('data-motion-indicator', '');
      bar.className = INDICATOR[box.dataset.motion];
      box.prepend(bar);
      box.dataset.motionReady = '1';
      slide(box, false);
      new MutationObserver(function () { slide(box, true); }).observe(box, { subtree: true, attributes: true, attributeFilter: ['aria-selected', 'aria-current'] });
      box.addEventListener('change', function () { slide(box, true); });
      new ResizeObserver(function () { slide(box, false); }).observe(box);
    });
  }

  /* Toasts: slide in, close up when one leaves ------------------------------ */

  function toasts(scope) {
    (scope.querySelectorAll ? scope.querySelectorAll('[data-motion="toasts"]') : []).forEach(function (box) {
      if (box.dataset.motionReady) return;
      box.dataset.motionReady = '1';
      var tops = new WeakMap();
      var measure = function () { Array.prototype.forEach.call(box.children, function (c) { tops.set(c, c.getBoundingClientRect().top); }); };
      new MutationObserver(function (records) {
        var added = new Set();
        records.forEach(function (r) { r.addedNodes.forEach(function (n) { if (n.nodeType === 1) added.add(n); }); });
        Array.prototype.forEach.call(box.children, function (c) {
          if (c.tagName === 'TEMPLATE') return;
          if (added.has(c)) { play(c, { opacity: [0, 1], x: [32, 0] }, SNAP); return; }
          var was = tops.get(c);
          if (was !== undefined && !still()) {
            var dy = was - c.getBoundingClientRect().top;
            if (Math.abs(dy) > 1) play(c, { y: [dy, 0] }, SPRING);
          }
        });
        measure();
      }).observe(box, { childList: true });
    });
  }
  /* Called by <c-toasts> before it drops an item; `then` removes it. */
  function leave(el, then) {
    if (still() || !el) { then(); return; }
    M.animate(el, { opacity: 0, x: 24 }, { duration: 0.15, ease: [0.4, 0, 1, 1] }).finished.then(then, then);
  }

  /* Kanban: cards lift on pick-up and settle on drop ------------------------ */

  document.addEventListener('choose', function (e) {
    var card = e.item || (e.target && e.target.closest && e.target.closest('[data-kanban-card]'));
    if (card && card.matches && card.matches('[data-kanban-card]') && !still()) M.animate(card, { scale: 1.02 }, SPRING);
  }, true);
  ['unchoose', 'end'].forEach(function (name) {
    document.addEventListener(name, function (e) {
      var card = e.item;
      if (!card || !card.matches || !card.matches('[data-kanban-card]')) return;
      if (name === 'end') play(card, { scale: [1.03, 1] }, SNAP);
      else play(card, { scale: 1 }, SPRING);
    }, true);
  });

  /* htmx: what lands fades in, polling excluded ----------------------------- */

  document.addEventListener('htmx:afterSettle', function (e) {
    var elt = e.detail && e.detail.elt, target = e.detail && e.detail.target;
    if (!target || (elt && /every\s/.test(elt.getAttribute('hx-trigger') || ''))) return;
    /* An outerHTML swap replaced the target; animate its successor. */
    if (!target.isConnected) target = (target.id && document.getElementById(target.id)) || null;
    if (!target) return;
    wire(target);
    /* A panel that swaps in place (a master-detail pane) opts out: content that
       replaces content should not re-enter, or every click flashes. */
    if (target.hasAttribute('data-motion-skip')) return;
    if (!target.querySelector(ITEMS) && !target.matches(ITEMS) && inView(target)) play(target, { opacity: [0.4, 1] }, { duration: 0.2, ease: 'easeOut' });
    else enter(target);
    count(target);
  });

  function wire(scope) { indicators(scope); toasts(scope); }

  window.uiMotion = { enter: enter, count: count, leave: leave, slide: slide };

  /* Loaded with defer: the document is parsed. */
  if (still()) { done(); wire(document); return; }
  root.setAttribute('data-motion-ready', '');
  wire(document);
  /* Same page again (a filter, tab, sort or page number in the query string):
     no entrance and no count-up, or the title and every card would replay on
     each click and the screen feels restless. A new page still enters. */
  var samePage = false;
  try {
    samePage = sessionStorage.getItem('uiMotionPath') === location.pathname;
    sessionStorage.setItem('uiMotionPath', location.pathname);
  } catch (e) { /* storage blocked: animate as a new page */ }
  if (!samePage) enter(document);
  done();
  if (!samePage) count(document);
})();
