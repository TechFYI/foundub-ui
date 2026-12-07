/*
 * The product's confirmation dialog for scripts and htmx. Replaces the
 * browser's confirm() and the htmx default.
 *
 * Needs the shared host <c-confirm global /> (layouts/bare.html). Then:
 *   uiConfirm({ title, text, confirm, tone }).then(function (ok) { ... })
 * and every hx-confirm="<question>" opens this dialog instead of the browser's,
 * with data-confirm-title, data-confirm-label and data-confirm-tone="primary"
 * on the same element for the title, the button label and the colour.
 */
(function () {
  'use strict';

  window.uiConfirm = function (opts) {
    opts = opts || {};
    var d = document.getElementById('ui-confirm');
    if (!d) {
      console.error('uiConfirm: <c-confirm global /> is missing from the layout; using the browser dialog');
      return Promise.resolve(window.confirm(opts.text || ''));
    }
    var tone = opts.tone === 'primary' ? 'primary' : 'destructive';
    var label = opts.confirm || d.dataset.defaultLabel;
    d.querySelector('[data-confirm-title]').textContent = opts.title || d.dataset.defaultTitle;
    d.querySelector('[data-confirm-text]').textContent = opts.text || '';
    d.querySelectorAll('[data-confirm-ok]').forEach(function (b) {
      b.hidden = b.dataset.confirmOk !== tone;
      b.querySelector('[data-confirm-label]').textContent = label;
    });
    d.returnValue = '';
    d.showModal();
    var first = d.querySelector("[data-autofocus]:not([hidden])");
    if (first) first.focus();
    return new Promise(function (resolve) {
      d.addEventListener('close', function () { resolve(d.returnValue === 'ok'); }, { once: true });
    });
  };

  document.addEventListener('htmx:confirm', function (e) {
    if (!e.detail.question) return;
    e.preventDefault();
    var el = e.detail.elt;
    window.uiConfirm({
      title: el.dataset.confirmTitle,
      text: e.detail.question,
      confirm: el.dataset.confirmLabel,
      tone: el.dataset.confirmTone
    }).then(function (ok) {
      if (ok) e.detail.issueRequest(true);
    });
  });
})();
