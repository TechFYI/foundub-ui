/*
 * The product's behaviour layer. Replaces Bootstrap's JS.
 *
 * Dialogs are native <dialog>. Any element with data-dialog-open="<id>" opens
 * one, data-dialog-close closes the dialog it sits in, and a click on the
 * backdrop closes it. htmx responses can open one with the HX-Trigger header
 * {"ui:dialog": "<id>"} and raise a toast with {"ui:toast": {"text": ..., "tone": ...}}.
 */
(function () {
  'use strict';

  document.addEventListener('click', function (event) {
    var opener = event.target.closest('[data-dialog-open]');
    if (opener) {
      var dialog = document.getElementById(opener.dataset.dialogOpen);
      if (dialog && !dialog.open) dialog.showModal();
      event.preventDefault();
      return;
    }
    var closer = event.target.closest('[data-dialog-close]');
    if (closer) {
      var parent = closer.closest('dialog');
      if (parent) parent.close();
      return;
    }
    if (event.target.tagName === 'DIALOG' && event.target.open) {
      var r = event.target.getBoundingClientRect();
      var inside = event.clientX >= r.left && event.clientX <= r.right && event.clientY >= r.top && event.clientY <= r.bottom;
      if (!inside) event.target.close();
    }
  });

  /* Loaded with defer, so <body> exists. */
  document.body.addEventListener('ui:dialog', onDialog);
  document.body.addEventListener('ui:toast', function (e) {
    var d = e.detail || {};
    window.uiToast(d.text || d.value, d.tone, d.action);
  });

  function onDialog(e) {
    var id = typeof e.detail === 'string' ? e.detail : e.detail.value;
    var d = document.getElementById(id);
    if (d && !d.open) d.showModal();
  }

  /* Focus inside a dialog: data-autofocus, not autofocus (htmx focuses every
     [autofocus] on page load, which would pull focus out of the page). */
  document.addEventListener('ui:dialog-open', function (e) {
    var el = e.target.querySelector && e.target.querySelector('[data-autofocus]');
    if (el) el.focus();
  });

  /* Toasts: window.uiToast("Saved", "positive"), or with one link under the
     text: uiToast("Report sent", "positive", {label: "Open the ticket", href: url}),
     or with a button that runs a function and closes the toast: {label: "Undo", run: fn}.
     The <c-toasts> region listens. */
  window.uiToast = function (text, tone, action) {
    window.dispatchEvent(new CustomEvent('ui-toast', { detail: { text: text, tone: tone || 'neutral', action: action || null } }));
  };

  /* Links that leave the page by hand. data-copy="<url>" copies it;
     data-share="<url>" opens the device's share sheet (WhatsApp, Messages,
     mail), and copies where the browser has none. data-copied is the toast,
     translated by the template; data-share-title the title the sheet offers.
     A relative URL is made absolute first: a pasted "/vacature/1/x/" goes
     nowhere. Without clipboard access the URL is offered in a prompt. */
  document.addEventListener('click', function (e) {
    var el = e.target.closest('[data-copy], [data-share]');
    if (!el) return;
    e.preventDefault();
    var url = new URL(el.getAttribute('data-copy') || el.getAttribute('data-share'), window.location.href).href;
    var copy = function () {
      navigator.clipboard.writeText(url).then(
        function () { window.uiToast(el.getAttribute('data-copied') || url, 'positive'); },
        function () { window.prompt('', url); });
    };
    if (el.hasAttribute('data-share') && navigator.share) {
      navigator.share({ title: el.getAttribute('data-share-title') || document.title, url: url })
        .catch(function (err) { if (!err || err.name !== 'AbortError') copy(); });
    } else {
      copy();
    }
  });

  /* A table row with an href opens its page on a click (c-table.row). The one
     exception is a press that selected text: the pointer moved clearly and
     left a selection, so it was meant for copying. Everything else opens, also
     a click with a little movement, a double click and a click on text that
     is still selected: those looked like a dead row. A ctrl, cmd or middle
     click opens a tab. */
  var ROW_SKIP = 'a, button, input, label, select, textarea, summary, [data-no-row-click]';
  var ROW_DRAG = 10;  // pixels; less than this is a click with a shaky hand
  var rowPress = null;
  document.addEventListener('mousedown', function (e) { rowPress = { x: e.clientX, y: e.clientY }; }, true);
  window.uiRowOpen = function (e, href) {
    if (e.target.closest(ROW_SKIP)) return;
    if (e.type === 'auxclick' && e.button !== 1) return;
    var dragged = rowPress && Math.hypot(e.clientX - rowPress.x, e.clientY - rowPress.y) > ROW_DRAG;
    var sel = window.getSelection && window.getSelection();
    if (dragged && sel && !sel.isCollapsed && sel.toString().trim()) return;
    if (e.type === 'auxclick' || e.metaKey || e.ctrlKey) { window.open(href, '_blank'); return; }
    if (e.detail > 1) return;  // the first click of a double click already opens
    window.location.assign(href);
  };

  /* x-data="uiScrollEdges" on a horizontal scroller with scroll-fade-x: sets
     data-more-start / data-more-end, so the edge fades only on the side where
     there is more to see (c-table). Registered before Alpine starts, because
     ui.js loads before it. */
  document.addEventListener('alpine:init', function () {
    window.Alpine.data('uiScrollEdges', function () {
      return {
        init: function () {
          var el = this.$el, edges = function () {
            el.toggleAttribute('data-more-start', el.scrollLeft > 1);
            el.toggleAttribute('data-more-end', el.scrollLeft + el.clientWidth < el.scrollWidth - 1);
          };
          el.addEventListener('scroll', edges, { passive: true });
          var ro = new ResizeObserver(edges);
          ro.observe(el);
          if (el.firstElementChild) ro.observe(el.firstElementChild);
          edges();
        }
      };
    });

    window.Alpine.data('uiSelect', uiSelect);

    /* x-data="uiColor" on <c-form.color>: the text input holds the #RRGGBB code (x-model
       colValue); the swatch shows it once it is valid and its native colour picker writes
       back into it. The server validates; this only keeps the two in step. */
    window.Alpine.data('uiColor', function () {
      return {
        colValue: '',
        init: function () { this.colValue = this.$el.dataset.value || ''; },
        get colOk() { return /^#[0-9a-f]{6}$/i.test(this.colValue); },
        get colPicker() { return this.colOk ? this.colValue.toLowerCase() : '#000000'; },
        colPick: function (v) { this.colValue = String(v).toUpperCase(); }
      };
    });
  });

  /* x-data="uiSelect({searchable, src})": <c-form.select> and <c-form.combobox>. The hidden
     <select> stays the source of truth, so forms, htmx, x-model and page
     scripts keep reading and writing it; this only draws it. Every name here starts with
     `sel` because the hidden select's own expressions (x-model="owner", @change="...")
     evaluate in this scope, and a shorter name would shadow the page's data. */
  var selSeq = 0;
  var SELECT_PROPS = ['value', 'selectedIndex'].map(function (k) { return [k, Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, k)]; });
  var SELECT_CAP = 100;
  var OPTION_SELECTED = Object.getOwnPropertyDescriptor(HTMLOptionElement.prototype, 'selected');

  /* The ink for initials on a label colour somebody chose: 'white' or 'fg', whichever has
     the higher WCAG contrast. The browser twin of the `label_ink` filter
     (ui/templatetags/ui_ink.py); FG_LUMINANCE is the relative luminance of --color-fg and
     ui.tests checks it against app.css. */
  var FG_LUMINANCE = 0.00278;
  window.uiLabelInk = function (hex) {
    var m = /^#?([0-9a-f]{6}|[0-9a-f]{3})$/i.exec(String(hex || '').trim());
    if (!m) return '';
    var h = m[1].length === 3 ? m[1].replace(/./g, '$&$&') : m[1];
    var lin = [0, 2, 4].map(function (i) {
      var c = parseInt(h.slice(i, i + 2), 16) / 255;
      return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    });
    var lum = 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2];
    return 1.05 / (lum + 0.05) >= (lum + 0.05) / (FG_LUMINANCE + 0.05) ? 'white' : 'fg';
  };

  /* An option that names a person (data-initials, optionally data-photo and data-color) is
     drawn with a small avatar before its label. */
  function avatarOf(o) {
    var initials = o.getAttribute('data-initials');
    if (!initials) return null;
    var color = o.getAttribute('data-color') || '';
    return { initials: initials, photo: o.getAttribute('data-photo') || '', color: color, ink: window.uiLabelInk(color) };
  }

  function uiSelect(cfg) {
    /* Elements live in the closure, not in reactive data or $refs: a select that carries its
       own x-data (x-data x-on:change="...") is a component of its own and its x-ref would not
       reach this one. */
    var native, trigger, panel, search;
    return {
      selOpen: false, selItems: [], selValue: '', selLabel: '', selAvatar: null, selEmpty: true, selDisabled: false,
      selActive: null, selQuery: '', selSearchable: false, selRemote: null, selBusy: false, selFailed: false,
      selUid: '', selLabelledBy: null, selName: null, selTyped: '', selTypedAt: 0, selTimer: null, selTicket: 0, selMore: false,
      selCreating: false,

      init: function () {
        var self = this;
        native = this.$el.querySelector(':scope > select');
        trigger = this.$refs.selTrigger; panel = this.$refs.selPanel; search = this.$refs.selSearch;
        this.selUid = (native.id || 'ui-select') + '-' + (++selSeq);
        /* Script writes (sel.value = x, sel.selectedIndex = 0) show in the button. */
        SELECT_PROPS.forEach(function (p) {
          Object.defineProperty(native, p[0], { configurable: true, get: function () { return p[1].get.call(this); }, set: function (v) { p[1].set.call(this, v); self.selSync(); } });
        });
        this.selBusy = !!cfg.busy;
        this.selRead();
        this.selSync();
        new MutationObserver(function () { if (!cfg.src) self.selBusy = false; self.selRead(); self.selSync(); })
          .observe(native, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['selected', 'disabled', 'label', 'hidden'] });
        native.addEventListener('change', function () { self.selSync(); });
        native.addEventListener('focus', function () { trigger.focus(); });  /* <label for>, form validation */
        if (native.form) native.form.addEventListener('reset', function () { setTimeout(function () { self.selSync(); }); });
        /* The button takes the select's accessible name: its <label for>, aria-labelledby or aria-label. */
        trigger.id = this.selUid + '-trigger';
        var ids = Array.prototype.map.call(native.labels || [], function (l, i) { if (!l.id) l.id = self.selUid + '-label' + i; return l.id; });
        if (native.getAttribute('aria-labelledby')) ids.push(native.getAttribute('aria-labelledby'));
        if (ids.length) {
          this.selLabelledBy = ids.join(' ');
          trigger.setAttribute('aria-labelledby', this.selLabelledBy + ' ' + trigger.id);
        } else if (native.getAttribute('aria-label')) {
          this.selName = native.getAttribute('aria-label');
          trigger.setAttribute('aria-label', this.selName);
        }
      },

      /* The hidden select's options as list rows; group headers are rows too. A required
         select does not offer its empty placeholder as a choice. */
      selRead: function () {
        var self = this, items = [], n = 0;
        var add = function (o, off) {
          if (!o.__uiSelect) {
            o.__uiSelect = true;
            Object.defineProperty(o, 'selected', { configurable: true, get: function () { return OPTION_SELECTED.get.call(this); }, set: function (v) { OPTION_SELECTED.set.call(this, v); self.selSync(); } });
          }
          if (o.hidden || (o.value === '' && native.required)) return;
          items.push({ key: 'o' + (n++), value: o.value, label: o.text.trim() || o.label, disabled: o.disabled || off, avatar: avatarOf(o) });
        };
        Array.prototype.forEach.call(native.children, function (c) {
          if (c.tagName === 'OPTGROUP') {
            items.push({ key: 'g' + (n++), group: true, label: c.label });
            Array.prototype.forEach.call(c.children, function (o) { if (o.tagName === 'OPTION') add(o, c.disabled); });
          } else if (c.tagName === 'OPTION') add(c, false);
        });
        this.selItems = items;
        var mode = String(cfg.searchable || 'auto');
        this.selSearchable = mode === 'true' || (mode !== 'false' && (!!cfg.src || items.filter(function (i) { return !i.group && i.value !== ''; }).length > 10));
      },

      selSync: function () {
        var o = native.options[native.selectedIndex];
        this.selValue = native.value;
        this.selEmpty = !o || o.value === '';
        this.selLabel = o ? (o.text.trim() || o.label) : '';
        this.selAvatar = o && o.value !== '' ? avatarOf(o) : null;
        this.selDisabled = native.disabled;
      },

      /* What the open list shows: the server's answer (src), or the options filtered by the
         search text, with a group header only while one of its options is left. At most
         SELECT_CAP options are drawn (a vacancy list runs into the thousands); the rest is
         reached by typing, and selMore says so. */
      get selView() {
        if (!this.selOpen) return [];
        if (this.selRemote) return this.selRemote;
        var q = this.selQuery.trim().toLowerCase(), out = [], head = null, shown = 0;
        this.selItems.forEach(function (it) {
          if (it.group) { head = it; return; }
          if (q && it.label.toLowerCase().indexOf(q) === -1) return;
          if (++shown > SELECT_CAP) return;
          if (head) { out.push(head); head = null; }
          out.push(it);
        });
        this.selMore = shown > SELECT_CAP;
        return out;
      },
      selChoices: function () { return this.selView.filter(function (it) { return !it.group && !it.disabled; }); },

      selShow: function () {
        if (this.selOpen || this.selDisabled) return;
        var self = this;
        this.selQuery = ''; this.selRemote = null; this.selFailed = false;
        this.selOpen = true;
        var current = this.selItems.filter(function (it) { return !it.group && !it.disabled && it.value === self.selValue; })[0];
        this.selActive = current ? current.key : ((this.selChoices()[0] || {}).key || null);
        panel.showPopover();
        if (cfg.src) this.selFetch(0);
        this.$nextTick(function () {
          self.selPlace();
          if (self.selSearchable) search.focus();
          self.selReveal();
        });
      },
      selHide: function (refocus) {
        if (!this.selOpen) return;
        this.selOpen = false;
        if (panel.matches(':popover-open')) panel.hidePopover();
        if (refocus) trigger.focus();
      },
      /* Under the button, as wide as it at least; above it when there is no room below. */
      selPlace: function () {
        if (!this.selOpen || !panel.matches(':popover-open')) return;
        var r = trigger.getBoundingClientRect(), gap = 4, edge = 8;
        panel.style.setProperty('--sel-w', r.width + 'px');
        var w = panel.offsetWidth, h = panel.offsetHeight;
        var left = Math.max(edge, Math.min(r.left, innerWidth - w - edge)), top = r.bottom + gap;
        if (top + h > innerHeight - edge && r.top - gap - h > edge) top = r.top - gap - h;
        panel.style.left = left + 'px'; panel.style.top = top + 'px';
      },
      selReveal: function () {
        var el = this.selActive && document.getElementById(this.selUid + '-' + this.selActive);
        if (el) el.scrollIntoView({ block: 'nearest' });
      },
      selMove: function (to) {
        var list = this.selChoices(), key = this.selActive;
        if (!list.length) return;
        var i = list.findIndex(function (it) { return it.key === key; });
        var next = to === 'first' ? 0 : to === 'last' ? list.length - 1 : i === -1 ? (to > 0 ? 0 : list.length - 1) : Math.max(0, Math.min(list.length - 1, i + to));
        this.selActive = list[next].key;
        this.$nextTick(this.selReveal.bind(this));
      },
      selPick: function (it) {
        if (!it || it.group || it.disabled) return;
        var before = native.value;
        if (!Array.prototype.some.call(native.options, function (o) { return o.value === it.value; })) native.add(new Option(it.label, it.value));
        native.value = it.value;
        this.selHide(true);
        if (native.value !== before) {
          native.dispatchEvent(new Event('input', { bubbles: true }));
          native.dispatchEvent(new Event('change', { bubbles: true }));
        }
      },
      /* Type-ahead: the next option that starts with the letters typed within 600 ms; one
         letter pressed again cycles through the options that start with it. */
      selType: function (ch) {
        var now = Date.now();
        this.selTyped = (now - this.selTypedAt > 600 ? '' : this.selTyped) + ch.toLowerCase();
        this.selTypedAt = now;
        var typed = this.selTyped, same = typed.split('').every(function (c) { return c === typed[0]; });
        var needle = same ? typed[0] : typed, list = this.selChoices(), key = this.selActive;
        var at = list.findIndex(function (it) { return it.key === key; });
        var start = same || at === -1 ? at + 1 : at;
        for (var k = 0; k < list.length; k++) {
          var it = list[(start + k) % list.length];
          if (it.label.toLowerCase().indexOf(needle) === 0) { this.selActive = it.key; this.$nextTick(this.selReveal.bind(this)); return; }
        }
      },
      selKey: function (e, inSearch) {
        var k = e.key, printable = k.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey;
        if (!this.selOpen) {
          if (k === 'Enter' || k === ' ' || k === 'ArrowDown' || k === 'ArrowUp' || k === 'Home' || k === 'End') {
            e.preventDefault();
            this.selShow();
            if (k === 'Home') this.selMove('first');
            if (k === 'End') this.selMove('last');
          } else if (printable) {
            e.preventDefault();
            this.selShow();
            if (this.selSearchable) { this.selQuery = k; this.selFilter(); } else this.selType(k);
          }
          return;
        }
        if (k === 'ArrowDown') { e.preventDefault(); this.selMove(1); }
        else if (k === 'ArrowUp') { e.preventDefault(); this.selMove(-1); }
        else if (k === 'PageDown') { e.preventDefault(); this.selMove(10); }
        else if (k === 'PageUp') { e.preventDefault(); this.selMove(-10); }
        else if ((k === 'Home' || k === 'End') && !inSearch) { e.preventDefault(); this.selMove(k === 'Home' ? 'first' : 'last'); }
        else if (k === 'Enter' || (k === ' ' && !inSearch)) {
          e.preventDefault();
          var key = this.selActive, it = this.selChoices().filter(function (c) { return c.key === key; })[0];
          if (it) this.selPick(it); else this.selHide(true);
        } else if (k === 'Escape') { e.preventDefault(); e.stopPropagation(); this.selHide(true); }
        else if (k === 'Tab') this.selHide(false);
        else if (printable && !inSearch) this.selType(k);
      },
      selFilter: function () {
        this.selActive = (this.selChoices()[0] || {}).key || null;
        if (cfg.src) this.selFetch(250);
        this.$nextTick(this.selPlace.bind(this));
      },
      /* create: POST the search text as `name`; the answer {value, label} becomes an
         option and is picked. A refusal answers {error}, which is the toast. */
      selCreate: function () {
        var self = this, name = this.selQuery.trim();
        if (!cfg.create || this.selCreating) return;
        if (!name) { window.uiToast(cfg.createEmpty, 'danger'); if (search) search.focus(); return; }
        var body = new FormData();
        body.append('name', name);
        this.selCreating = true;
        fetch(cfg.create, { method: 'POST', body: body, headers: { Accept: 'application/json', 'X-CSRFToken': window.uiCsrf() } })
          .then(function (r) {
            return r.json().catch(function () { return {}; }).then(function (d) {
              if (!r.ok || d.value == null) throw new Error(d.error || cfg.createFail);
              return d;
            });
          })
          .then(function (d) {
            var value = String(d.value), label = String(d.label);
            if (!Array.prototype.some.call(native.options, function (o) { return o.value === value; })) native.add(new Option(label, value));
            self.selPick({ value: value, label: label });
            window.uiToast(cfg.createDone.replace('{name}', label), 'positive');
          })
          .catch(function (e) { window.uiToast(e.message || cfg.createFail, 'danger'); })
          .finally(function () { self.selCreating = false; });
      },
      /* src: ?q=<text> answers [value, label] pairs or {value, label} objects; an answer
         that a newer request overtook is dropped. */
      selFetch: function (wait) {
        var self = this;
        clearTimeout(this.selTimer);
        this.selTimer = setTimeout(function () {
          var url = cfg.src + (cfg.src.indexOf('?') === -1 ? '?' : '&') + 'q=' + encodeURIComponent(self.selQuery.trim());
          var ticket = ++self.selTicket;
          self.selBusy = true; self.selFailed = false;
          fetch(url, { headers: { Accept: 'application/json' } })
            .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
            .then(function (rows) {
              if (ticket !== self.selTicket) return;
              self.selRemote = (rows || []).map(function (r, i) {
                var o = Array.isArray(r) ? { value: r[0], label: r[1] } : r;
                return { key: 'r' + i, value: String(o.value), label: String(o.label), disabled: !!o.disabled };
              });
              self.selActive = (self.selChoices()[0] || {}).key || null;
            })
            .catch(function () { if (ticket === self.selTicket) { self.selRemote = []; self.selFailed = true; } })
            .finally(function () { if (ticket === self.selTicket) self.selBusy = false; self.$nextTick(self.selPlace.bind(self)); });
        }, wait);
      }
    };
  }

  /* CSRF for every fetch() a page still makes by hand. */
  window.uiCsrf = function () {
    var m = document.cookie.match(/(?:^|; )csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : '';
  };

  /* The product's one date format (the product format): uiDate(x) gives
     '31-08-26', uiDateTime(x) '31-08-26 14:05'. Takes a Date, an ISO string or
     epoch milliseconds, and optionally an IANA time zone (default: the
     browser's); '' when it is no date. */
  function uiParts(value, timeZone) {
    var d = value instanceof Date ? value : new Date(value);
    if (value == null || value === '' || isNaN(d)) return null;
    var p = {};
    new Intl.DateTimeFormat('en-GB', {
      day: '2-digit', month: '2-digit', year: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZone: timeZone || undefined
    }).formatToParts(d).forEach(function (part) { p[part.type] = part.value; });
    return { date: p.day + '-' + p.month + '-' + p.year, time: p.hour + ':' + p.minute };
  }
  window.uiDate = function (value, timeZone) { var p = uiParts(value, timeZone); return p ? p.date : ''; };
  window.uiDateTime = function (value, timeZone) { var p = uiParts(value, timeZone); return p ? p.date + ' ' + p.time : ''; };

  /* c-filter-bar with a target (#1605). The search box sits inside the region a
     search replaces, so the bar marks it hx-preserve: the swap keeps the element
     a person is typing in (text, caret, focus) instead of rebuilding it with the
     text the request carried. Two guards make that safe:
     - an answer to a search the box has already moved past is dropped, because the
       search for the newer text is on its way (the bar's own debounce sends it);
     - the box is kept only when the bar itself asked. A chip, Clear all, a tab or
       the panel replaces it with what the server rendered.
     Both guards read e.detail.requestConfig.elt in htmx:beforeSwap: the element
     that issued the request. htmx does not document it; it is there because
     htmx:configRequest's detail object becomes requestConfig (htmx 2.0.8). On an
     htmx upgrade, check that it is still the form or link that asked, or #1605
     comes back without an error (ui.tests.FilterBarSearchKeptTests checks the
     template side only). */
  function searchBar(el) {
    return el && el.matches && el.matches('form[role=search][hx-target]') ? el : null;
  }
  document.addEventListener('htmx:configRequest', function (e) {
    var bar = searchBar(e.detail.elt);
    var box = bar && bar.querySelector('[role=searchbox]');
    if (box) bar._uiSentQ = box.value;
  });
  document.addEventListener('htmx:beforeSwap', function (e) {
    var bar = searchBar(e.detail.requestConfig && e.detail.requestConfig.elt);
    var box = bar && bar.querySelector('[role=searchbox]');
    if (box && bar._uiSentQ !== undefined && box.value !== bar._uiSentQ) {
      e.detail.shouldSwap = false;
      return;
    }
    if (!e.detail.shouldSwap) return;
    if (bar) {
      if (box && document.activeElement === box) box._uiCaret = { start: box.selectionStart, end: box.selectionEnd };
      return;
    }
    var target = e.detail.target;
    document.querySelectorAll('form[role=search][hx-target] [hx-preserve][id]').forEach(function (kept) {
      if (!target || !target.contains(kept)) return;
      var id = kept.id;
      kept.removeAttribute('id');
      setTimeout(function () { if (kept.isConnected && !kept.id) kept.id = id; });
    });
  });
  /* Moving the kept box out and back during the swap loses its caret (and, in
     Chromium, the keyboard), so both are put back where the person left them. */
  document.addEventListener('htmx:afterSwap', function () {
    document.querySelectorAll('form[role=search][hx-target] [role=searchbox]').forEach(function (box) {
      var k = box._uiCaret;
      if (!k) return;
      box._uiCaret = null;
      box.focus({ preventScroll: true });
      try { box.setSelectionRange(k.start, k.end); } catch (err) { /* not a text field */ }
    });
  });
})();
