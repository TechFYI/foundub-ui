/*
 * The date picker and the date range picker: <c-form.date> and <c-form.daterange>.
 *
 * Both draw the same calendar (templates/cotton/form/_calendar.html): a month grid that
 * starts on Monday, today outlined, the chosen day in primary, days outside min/max
 * disabled. The keyboard follows the WAI-ARIA date picker dialog: arrows move a day or a
 * week, PageUp/PageDown a month (with Shift a year), Home/End the start and end of the
 * week, Enter or Space picks, Esc closes and gives focus back.
 *
 * Shown as dd-mm-yy (the product format), submitted as ISO. Month and day names come
 * from Intl in the page's language (<html lang>). Every name starts with `dp`, because the
 * hidden input's own expressions (x-model="from", @change="...") evaluate in this scope.
 */
(function () {
  'use strict';

  var DEFAULT_TIME = '09:00';  /* a day picked for a date and time, before a time is set */
  var seq = 0;

  var pad = function (n) { return (n < 10 ? '0' : '') + n; };
  var utc = function (y, m, d) { return new Date(Date.UTC(y, m, d)); };
  var iso = function (dt) { return dt.getUTCFullYear() + '-' + pad(dt.getUTCMonth() + 1) + '-' + pad(dt.getUTCDate()); };
  var lang = function () { return document.documentElement.lang || 'en'; };

  /* A real calendar day as yyyy-mm-dd, or null ('2026-02-31' is no day). */
  function day(y, m, d) {
    if (!(y >= 1000 && y <= 9999 && m >= 1 && m <= 12 && d >= 1 && d <= 31)) return null;
    var s = iso(utc(y, m - 1, d));
    return s === y + '-' + pad(m) + '-' + pad(d) ? s : null;
  }
  function parseIso(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s || '');
    return m ? day(+m[1], +m[2], +m[3]) : null;
  }
  var toDate = function (s) { return utc(+s.slice(0, 4), +s.slice(5, 7) - 1, +s.slice(8, 10)); };
  function addDays(s, n) { var d = toDate(s); d.setUTCDate(d.getUTCDate() + n); return iso(d); }
  function firstOf(s) { return s.slice(0, 8) + '01'; }
  function lastOf(s) { var d = toDate(firstOf(s)); d.setUTCMonth(d.getUTCMonth() + 1); d.setUTCDate(0); return iso(d); }
  /* The same day n months on, or the month's last day when it is shorter (31-01 + 1 = 28-02). */
  function addMonths(s, n) {
    var d = toDate(firstOf(s)); d.setUTCMonth(d.getUTCMonth() + n);
    var f = iso(d);
    return f.slice(0, 8) + pad(Math.min(+s.slice(8, 10), +lastOf(f).slice(8, 10)));
  }
  var weekday = function (s) { return (toDate(s).getUTCDay() + 6) % 7; };  /* Monday 0 */
  function today() { var n = new Date(); return n.getFullYear() + '-' + pad(n.getMonth() + 1) + '-' + pad(n.getDate()); }
  function now() { var n = new Date(); return pad(n.getHours()) + ':' + pad(n.getMinutes()); }
  /* dd-mm-yy, the product's one date format (uiDate in ui.js); sliced, so no time zone moves it. */
  var show = function (s) { return s ? s.slice(8, 10) + '-' + s.slice(5, 7) + '-' + s.slice(2, 4) : ''; };

  /* What a person types: dd-mm-yy, dd-mm-yyyy, d-m-yy with - / or . between, ddmmyy, or ISO.
     A two-digit year is this century, unless that is more than twenty years ahead
     (a date of birth typed as 85). */
  function parseDay(text) {
    var t = text.trim(), m, y, mo, d;
    if ((m = /^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})$/.exec(t))) { y = m[1]; mo = m[2]; d = m[3]; }
    else if ((m = /^(\d{1,2})[-/.](\d{1,2})[-/.](\d{2}|\d{4})$/.exec(t))) { d = m[1]; mo = m[2]; y = m[3]; }
    else if ((m = /^(\d{2})(\d{2})(\d{2}|\d{4})$/.exec(t))) { d = m[1]; mo = m[2]; y = m[3]; }
    else return null;
    if (y.length === 2) { var cur = new Date().getFullYear() % 100; y = (+y > cur + 20 ? 1900 : 2000) + +y; }
    return day(+y, +mo, +d);
  }
  /* 14:30, 14.30, 1430, 9 */
  function parseTime(text) {
    var m = /^(\d{1,2})(?:[:.]?(\d{2}))?$/.exec((text || '').trim());
    if (!m || +m[1] > 23 || +(m[2] || 0) > 59) return null;
    return pad(+m[1]) + ':' + (m[2] || '00');
  }
  /* A date, optionally followed by a time: "05-10-26 14:30". */
  function parseDayTime(text) {
    var m = /^(\S+)(?:\s+(\S+))?$/.exec((text || '').trim().replace('T', ' '));
    if (!m) return null;
    var d = parseDay(m[1]), t = m[2] ? parseTime(m[2]) : '';
    return d && t !== null ? { date: d, time: t } : null;
  }

  var fmt = {};
  function formatter(key, opts) {
    var k = lang() + key;
    if (!fmt[k]) fmt[k] = new Intl.DateTimeFormat(lang(), Object.assign({ timeZone: 'UTC' }, opts));
    return fmt[k];
  }
  function weekdays() {
    var out = [];
    for (var i = 0; i < 7; i++) {
      var d = utc(2024, 0, 1 + i);  /* 1 January 2024 was a Monday */
      out.push({ key: i, short: formatter('wd', { weekday: 'short' }).format(d), long: formatter('wl', { weekday: 'long' }).format(d) });
    }
    return out;
  }
  function title(s) {
    var t = formatter('my', { month: 'long', year: 'numeric' }).format(toDate(s));
    return t.charAt(0).toUpperCase() + t.slice(1);
  }
  var label = function (s) { return formatter('dl', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(toDate(s)); };

  /* Six weeks from the Monday on or before the first, so a month never changes the height. */
  function month(first) {
    var start = addDays(first, -weekday(first)), weeks = [];
    for (var w = 0; w < 6; w++) {
      var days = [];
      for (var i = 0; i < 7; i++) {
        var s = addDays(start, w * 7 + i);
        days.push({ key: s, iso: s, day: +s.slice(8, 10), out: s.slice(0, 7) !== first.slice(0, 7) });
      }
      weeks.push({ key: first + w, days: days });
    }
    return { key: first, title: title(first), weeks: weeks };
  }

  var CELL = 'flex size-9 items-center justify-center text-sm tabular-nums select-none focus-visible:outline-offset-0 ';

  /* What the single picker and the range picker share: the months shown, the active day
     (the one the keyboard is on), moving it, and placing the panel. */
  function calendar() {
    var self;
    return {
      dpOpen: false, dpView: firstOf(today()), dpActive: '', dpHover: '', dpCount: 1, dpMin: '', dpMax: '', dpUid: '',
      dpToday: today(), dpWeekdays: weekdays(),
      /* The range's first pick. The shared month grid (_calendar.html) reads it on mouseleave,
         so the single picker needs it too: without it every mouse leaving the grid threw
         "dpStart is not defined" (#1384). The range picker overrides it. */
      dpStart: '',

      dpMonths: function () {
        var out = [];
        for (var i = 0; i < this.dpCount; i++) out.push(month(addMonths(this.dpView, i)));
        return out;
      },
      dpLabel: label,
      dpShowDay: show,
      dpAllowed: function (s) { return !!s && (!this.dpMin || s >= this.dpMin) && (!this.dpMax || s <= this.dpMax); },
      /* Today, or the nearest allowed day: where the calendar opens when nothing is chosen. */
      dpStartDay: function () {
        var t = this.dpToday;
        if (this.dpMin && t < this.dpMin) return this.dpMin;
        if (this.dpMax && t > this.dpMax) return this.dpMax;
        return t;
      },
      dpVisible: function (s) { return s >= this.dpView && s < addMonths(this.dpView, this.dpCount); },
      /* Puts the keyboard on a day, turning the months so it is in view. */
      dpGo: function (s, focus) {
        self = this;
        this.dpActive = s;
        if (this.dpRange) this.dpHover = s;
        if (!this.dpVisible(s)) this.dpView = s < this.dpView ? firstOf(s) : addMonths(firstOf(s), 1 - this.dpCount);
        if (focus) this.$nextTick(function () { var c = self.dpCell(); if (c) c.focus(); });
      },
      dpCell: function () { return this.$refs.dpPanel.querySelector('[data-iso="' + this.dpActive + '"]:not([data-out])'); },
      dpShift: function (n) {
        this.dpView = addMonths(this.dpView, n);
        this.dpActive = addMonths(this.dpActive, n);
      },
      dpGridKey: function (e) {
        var k = e.key, a = this.dpActive, to = null;
        if (k === 'ArrowLeft') to = addDays(a, -1);
        else if (k === 'ArrowRight') to = addDays(a, 1);
        else if (k === 'ArrowUp') to = addDays(a, -7);
        else if (k === 'ArrowDown') to = addDays(a, 7);
        else if (k === 'Home') to = addDays(a, -weekday(a));
        else if (k === 'End') to = addDays(a, 6 - weekday(a));
        else if (k === 'PageUp') to = addMonths(a, e.shiftKey ? -12 : -1);
        else if (k === 'PageDown') to = addMonths(a, e.shiftKey ? 12 : 1);
        else if (k === 'Enter' || k === ' ') { e.preventDefault(); this.dpPick({ iso: a }); return; }
        else return;
        e.preventDefault();
        this.dpGo(to, true);
      },
      /* The classes of one day. In a range, the days between the ends are tinted and the
         ends are solid; while the end is being picked, the hovered day previews it. */
      dpCls: function (d) {
        var ok = this.dpAllowed(d.iso), lo = '', hi = '';
        if (this.dpRange) {
          if (d.out) return CELL + 'invisible';
          if (this.dpStart) { var h = this.dpHover || this.dpStart; lo = h < this.dpStart ? h : this.dpStart; hi = h < this.dpStart ? this.dpStart : h; }
          else { lo = this.dpFrom; hi = this.dpTo; }
        } else lo = hi = this.dpValue;
        var end = d.iso === lo || d.iso === hi, inside = lo && d.iso > lo && d.iso < hi;
        if (end && lo && ok) {
          return CELL + 'cursor-pointer bg-primary font-medium text-primary-fg hover:bg-primary-hover focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-surface ' +
            (lo === hi ? 'rounded-lg' : d.iso === lo ? 'rounded-l-lg' : 'rounded-r-lg');
        }
        if (inside && ok) return CELL + 'cursor-pointer bg-primary-soft text-fg hover:bg-pressed';
        if (!ok) return CELL + 'cursor-not-allowed rounded-lg text-fg-subtle/50';
        return CELL + 'cursor-pointer rounded-lg hover:bg-hover ' + (d.out ? 'text-fg-subtle ' : 'text-fg ') +
          (d.iso === this.dpToday ? 'font-semibold ring-1 ring-inset ring-border-strong' : '');
      },
      /* Under its anchor, left-aligned; above it when there is no room below (uiSelect). */
      dpPlace: function () {
        var panel = this.$refs.dpPanel;
        if (!this.dpOpen || !panel.matches(':popover-open')) return;
        var r = this.$refs.dpAnchor.getBoundingClientRect(), gap = 4, edge = 8;
        panel.style.left = '0px';  /* measured at full width, not squeezed against the right edge */
        var w = panel.offsetWidth, h = panel.offsetHeight;
        var left = Math.max(edge, Math.min(r.left, innerWidth - w - edge)), top = r.bottom + gap;
        if (top + h > innerHeight - edge && r.top - gap - h > edge) top = r.top - gap - h;
        panel.style.left = left + 'px'; panel.style.top = top + 'px';
      },
      dpPopover: function (open) {
        var panel = this.$refs.dpPanel, me = this;
        if (open) {
          this.dpToday = today();
          panel.showPopover();
          this.$nextTick(function () { me.dpPlace(); });
        } else if (panel.matches(':popover-open')) panel.hidePopover();
      },
      /* The visible control takes the hidden input's name: its <label for>, aria-labelledby or aria-label. */
      dpName: function (native, control) {
        var me = this;
        var ids = Array.prototype.map.call(native.labels || [], function (l, i) { if (!l.id) l.id = me.dpUid + '-label' + i; return l.id; });
        if (native.getAttribute('aria-labelledby')) ids.push(native.getAttribute('aria-labelledby'));
        if (ids.length) control.setAttribute('aria-labelledby', ids.join(' '));
        else if (native.getAttribute('aria-label')) control.setAttribute('aria-label', native.getAttribute('aria-label'));
      }
    };
  }

  var VALUE = {
    date: Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value')
  };

  /* x-data="uiDatePicker({time})": <c-form.date>. The hidden input (type date or
     datetime-local, with the name, id and every attribute the page passed) stays the
     source of truth: forms, x-model, htmx and page scripts read and write its ISO value,
     and a write shows in the field. The field next to it takes typing as well. */
  function uiDatePicker(cfg) {
    var native, text;
    return Object.assign(calendar(), {
      dpRange: false, dpTime: !!cfg.time, dpValue: '', dpClock: '', dpClockText: '', dpText: '', dpDisabled: false,
      /* answers (c-form.date answers=...): a chosen answer that is not a day, in its own hidden input. */
      dpAnswer: '', dpDateAnswer: cfg.dateAnswer || 'date', dpSum: cfg.sum || '',

      init: function () {
        var self = this;
        native = this.$el.querySelector(':scope > input');
        text = this.$refs.dpText;
        this.dpUid = (native.id || 'ui-date') + '-' + (++seq);
        Object.defineProperty(native, 'value', {
          configurable: true,
          get: function () { return VALUE.date.get.call(this); },
          set: function (v) { VALUE.date.set.call(this, v); self.dpSync(); }
        });
        native.addEventListener('input', function () { self.dpSync(); });
        native.addEventListener('focus', function () { text.focus(); });  /* <label for>, form validation */
        new MutationObserver(function () { self.dpSync(); })
          .observe(native, { attributes: true, attributeFilter: ['disabled', 'min', 'max'] });
        if (native.form) native.form.addEventListener('reset', function () { setTimeout(function () { self.dpSync(); }); });
        this.dpName(native, text);
        if (this.$refs.dpAnswerInput) this.dpAnswer = this.$refs.dpAnswerInput.value || '';
        this.dpSync();
      },
      dpAnswerLabel: function (v) {
        var b = this.$root.querySelector('[data-answer="' + (v || '').replace(/"/g, '') + '"]');
        return b ? b.textContent.trim() : '';
      },
      dpAnswerSet: function (v) {
        if (!this.$refs.dpAnswerInput || this.dpAnswer === v) return;
        this.dpAnswer = v;
        this.$refs.dpAnswerInput.value = v;
        this.$refs.dpAnswerInput.dispatchEvent(new Event('change', { bubbles: true }));
      },
      /* An answer that is not a day: the date empties, the field shows the answer's label. */
      dpAnswerPick: function (v) {
        this.dpAnswerSet(v);
        this.dpWrite('');
        this.dpHide(true);
      },
      /* For an answer that names a period (2w, 3m): the day it works out at from today. Shown, never posted. */
      dpAnswerSum: function () {
        var m = /(\d+)([wm])$/.exec(this.dpAnswer || '');
        if (!m || !this.dpSum) return '';
        var n = parseInt(m[1], 10), at = m[2] === 'w' ? addDays(today(), 7 * n) : addMonths(today(), n);
        return this.dpSum.replace('{date}', show(at));
      },
      dpSync: function () {
        var v = VALUE.date.get.call(native);
        this.dpValue = parseIso(v) || '';
        this.dpClock = this.dpTime && this.dpValue ? (parseTime(v.slice(11, 16)) || '') : '';
        this.dpClockText = this.dpClock;
        this.dpText = this.dpValue ? show(this.dpValue) + (this.dpClock ? ' ' + this.dpClock : '') : '';
        if (!this.dpValue && this.dpAnswer && this.dpAnswer !== this.dpDateAnswer) this.dpText = this.dpAnswerLabel(this.dpAnswer);
        this.dpDisabled = native.disabled;
        this.dpMin = parseIso(native.min) || '';
        this.dpMax = parseIso(native.max) || '';
      },
      /* Sets the hidden input and tells the page, once, when it changed. */
      dpWrite: function (v) {
        var before = VALUE.date.get.call(native);
        VALUE.date.set.call(native, v);
        this.dpSync();
        if (VALUE.date.get.call(native) !== before) {
          native.dispatchEvent(new Event('input', { bubbles: true }));
          native.dispatchEvent(new Event('change', { bubbles: true }));
        }
      },
      dpCompose: function (d, t) { return !d ? '' : this.dpTime ? d + 'T' + (t || this.dpClock || DEFAULT_TIME) : d; },

      dpShow: function (focusGrid) {
        if (this.dpOpen || this.dpDisabled) return;
        this.dpOpen = true;
        var at = this.dpValue || this.dpStartDay();
        this.dpView = firstOf(at);
        this.dpGo(at, false);
        this.dpPopover(true);
        if (focusGrid) this.dpGo(this.dpActive, true);
      },
      dpHide: function (refocus) {
        if (!this.dpOpen) return;
        this.dpOpen = false;
        this.dpPopover(false);
        if (refocus) text.focus();
      },
      dpPick: function (d) {
        if (!this.dpAllowed(d.iso)) return;
        this.dpActive = d.iso;
        this.dpAnswerSet(this.$refs.dpAnswerInput ? this.dpDateAnswer : '');
        this.dpWrite(this.dpCompose(d.iso, this.dpClockText && parseTime(this.dpClockText)));
        if (!this.dpTime) this.dpHide(true);
      },
      dpTodayPick: function () {
        if (this.dpTime) this.dpWrite(this.dpCompose(today(), now()));
        else if (this.dpAllowed(today())) this.dpWrite(today());
        this.dpHide(true);
      },
      dpClear: function () { this.dpAnswerSet(''); this.dpWrite(''); this.dpHide(true); },
      /* The time field in the panel: applied to the chosen day, or kept for the next pick. */
      dpClockCommit: function () {
        var t = parseTime(this.dpClockText);
        if (t === null) { this.dpClockText = this.dpClock; return; }
        this.dpClockText = t;
        if (this.dpValue) this.dpWrite(this.dpCompose(this.dpValue, t));
      },
      /* While typing, the open calendar follows what has been typed so far. */
      dpTyping: function () {
        var p = this.dpTime ? parseDayTime(this.dpText) : { date: parseDay(this.dpText) };
        if (p && p.date && this.dpOpen) this.dpGo(p.date, false);
      },
      /* Typed text is applied on Enter and on leaving the field. Something that is no day,
         or a day outside min/max, puts the last value back. */
      dpCommitText: function () {
        var t = this.dpText.trim();
        if (this.dpAnswer && t === this.dpAnswerLabel(this.dpAnswer)) return;  /* the answer's own label */
        if (!t) { this.dpAnswerSet(''); this.dpWrite(''); return; }
        var p = this.dpTime ? parseDayTime(t) : { date: parseDay(t), time: '' };
        if (!p || !p.date || !this.dpAllowed(p.date)) { this.dpSync(); return; }
        this.dpAnswerSet(this.$refs.dpAnswerInput ? this.dpDateAnswer : '');
        this.dpWrite(this.dpCompose(p.date, p.time));
      },
      dpTextKey: function (e) {
        var k = e.key;
        if (k === 'ArrowDown' || (k === 'ArrowUp' && this.dpOpen)) {
          e.preventDefault();
          if (this.dpOpen) this.dpGo(this.dpActive, true); else this.dpShow(true);
        } else if (k === 'Escape' && this.dpOpen) { e.preventDefault(); e.stopPropagation(); this.dpHide(false); }
        else if (k === 'Enter') {
          this.dpCommitText();  /* before the form submits, so it sends what was typed */
          if (this.dpOpen) { e.preventDefault(); this.dpHide(false); }
        } else if (k === 'Tab') this.dpHide(false);
      },
      dpPanelKey: function (e) {
        if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); this.dpHide(true); }
      }
    });
  }

  /* x-data="uiDateRange({min, max})": <c-form.daterange>. Two hidden ISO inputs; the first
     pick sets the start, the second the end (in either order), hovering previews it. A
     `change` event with detail {from, to} bubbles from the control when both ends are set
     or both are cleared. */
  function uiDateRange(cfg) {
    var from, to, trigger, root;
    return Object.assign(calendar(), {
      dpRange: true, dpFrom: '', dpTo: '', dpStart: '', dpDisabled: !!cfg.disabled,

      init: function () {
        root = this.$el; from = this.$refs.dpFromInput; to = this.$refs.dpToInput; trigger = this.$refs.dpAnchor;
        this.dpUid = (trigger.id || 'ui-daterange') + '-' + (++seq);
        this.dpMin = parseIso(cfg.min) || '';
        this.dpMax = parseIso(cfg.max) || '';
        var a = parseIso(from.value), b = parseIso(to.value);
        if (a && b) { this.dpFrom = a < b ? a : b; this.dpTo = a < b ? b : a; }
      },
      dpSet: function (a, b) {
        if (a === this.dpFrom && b === this.dpTo) return;
        this.dpFrom = from.value = a; this.dpTo = to.value = b;
        root.dispatchEvent(new CustomEvent('input', { bubbles: true, detail: { from: a, to: b } }));
        root.dispatchEvent(new CustomEvent('change', { bubbles: true, detail: { from: a, to: b } }));
      },
      dpShow: function () {
        if (this.dpOpen || this.dpDisabled) return;
        this.dpOpen = true;
        this.dpStart = '';
        this.dpCount = matchMedia('(min-width: 48rem)').matches ? 2 : 1;
        var at = this.dpFrom || this.dpStartDay();
        this.dpView = firstOf(at);
        this.dpGo(at, false);
        this.dpPopover(true);
        this.dpGo(this.dpActive, true);
      },
      dpHide: function (refocus) {
        if (!this.dpOpen) return;
        this.dpOpen = false; this.dpStart = '';
        this.dpPopover(false);
        if (refocus) trigger.focus();
      },
      dpPick: function (d) {
        if (!this.dpAllowed(d.iso)) return;
        this.dpActive = d.iso;
        if (!this.dpStart) { this.dpStart = this.dpHover = d.iso; return; }
        var a = this.dpStart, b = d.iso;
        this.dpStart = '';
        this.dpSet(a < b ? a : b, a < b ? b : a);
        this.dpHide(true);
      },
      /* The presets look ahead (closing dates are mostly in the future); a past range is
         picked in the calendar. */
      dpPresetRange: function (key) {
        var t = today(), m = firstOf(t);
        if (key === 'next7') return [t, addDays(t, 6)];
        if (key === 'next30') return [t, addDays(t, 29)];
        if (key === 'month') return [m, lastOf(m)];
        if (key === 'nextmonth') { var n = addMonths(m, 1); return [n, lastOf(n)]; }
        if (key === 'quarter') {
          var q = t.slice(0, 5) + pad(Math.floor((+t.slice(5, 7) - 1) / 3) * 3 + 1) + '-01';
          return [q, lastOf(addMonths(q, 2))];
        }
        return ['', ''];
      },
      dpPresetOn: function (key) {
        var r = this.dpPresetRange(key);
        return !!this.dpFrom && r[0] === this.dpFrom && r[1] === this.dpTo;
      },
      dpPresetAllowed: function (key) {
        var r = this.dpPresetRange(key);
        return !r[0] || (this.dpAllowed(r[0]) && this.dpAllowed(r[1]));
      },
      dpPreset: function (key) {
        if (!this.dpPresetAllowed(key)) return;
        var r = this.dpPresetRange(key);
        this.dpSet(r[0], r[1]);
        this.dpHide(true);
      },
      dpTriggerKey: function (e) {
        if (!this.dpOpen && (e.key === 'ArrowDown' || e.key === 'ArrowUp')) { e.preventDefault(); this.dpShow(); }
      },
      dpPanelKey: function (e) {
        if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); this.dpHide(true); }
      }
    });
  }

  document.addEventListener('alpine:init', function () {
    window.Alpine.data('uiDatePicker', uiDatePicker);
    window.Alpine.data('uiDateRange', uiDateRange);
  });
})();
