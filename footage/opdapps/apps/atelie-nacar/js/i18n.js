/* Language, money and dates. One button switches English and Portuguese. */
(function (root) {
  'use strict';

  var KEY = 'nacar.lang';
  var LANGS = ['en', 'pt'];
  var listeners = [];

  function load() {
    try { return root.localStorage.getItem(KEY); } catch (e) { return null; }
  }
  function save(v) {
    try { root.localStorage.setItem(KEY, v); } catch (e) { /* private mode */ }
  }

  var lang = load();
  if (LANGS.indexOf(lang) === -1) {
    var nav = (root.navigator && root.navigator.language ? root.navigator.language : 'en').toLowerCase();
    lang = nav.indexOf('pt') === 0 ? 'pt' : 'en';
  }

  function table() {
    return root.NACAR.text[lang];
  }
  function t(v) {
    if (v == null) return '';
    if (typeof v === 'string') return v;
    return v[lang] != null ? v[lang] : (v.en || '');
  }
  function isEmbedded() {
    /* Android wrapper: https://appassets.androidplatform.net/...
       iPhone wrapper: any scheme other than http/https (file:// inside an app bundle included).
       Explicit bridges also mark a native wrapper. */
    try {
      if (/appassets\.androidplatform\.net$/i.test(root.location.hostname || '')) return true;
      var proto = (root.location.protocol || '').toLowerCase();
      if (proto !== 'http:' && proto !== 'https:') return true;
      if (root.webkit && root.webkit.messageHandlers && root.webkit.messageHandlers.nacarNative) return true;
      if (root.Android && root.Android.isNativeApp) return true;
    } catch (e) { /* ignore */ }
    return false;
  }
  function ui(path, vars) {
    var cur = table();
    var keys = path.split('.');
    for (var i = 0; i < keys.length; i++) {
      if (cur == null) return path;
      cur = cur[keys[i]];
    }
    if (cur == null) return path;
    if (typeof cur !== 'string') return cur;
    if (!vars) return cur;
    return cur.replace(/\{(\w+)\}/g, function (m, k) { return vars[k] != null ? vars[k] : m; });
  }
  function locale() { return lang === 'pt' ? 'pt-BR' : 'en-GB'; }
  function dayOf(date) { return Object.prototype.toString.call(date) === '[object Date]' ? date : parseISO(date); }

  function money(n) {
    return new Intl.NumberFormat(locale(), { style: 'currency', currency: 'BRL', maximumFractionDigits: 0 }).format(n);
  }
  function minutes(m) {
    if (m < 60) {
      var s = table().services.minutes;
      return (typeof s === 'string') ? s.replace('{n}', m) : (m + ' min');
    }
    var h = Math.floor(m / 60), rest = m % 60;
    return rest ? h + 'h' + String(rest).padStart(2, '0') : h + 'h';
  }
  function clean(s) { return s.replace(/[.,\u00a0]$/, '').replace(/^([a-záàãâéêíóôõúç])/, function (c) { return c.toUpperCase(); }); }
  function weekdayShort(date) { return clean(new Intl.DateTimeFormat(locale(), { weekday: 'short' }).format(dayOf(date))); }
  function weekdayLong(date) { return Intl.DateTimeFormat(locale(), { weekday: 'long' }).format(dayOf(date)); }
  function monthShort(date) { return clean(new Intl.DateTimeFormat(locale(), { month: 'short' }).format(dayOf(date))); }
  function monthLong(date) { return clean(new Intl.DateTimeFormat(locale(), { month: 'long' }).format(dayOf(date))); }
  function monthRawShort(date) { return new Intl.DateTimeFormat(locale(), { month: 'short' }).format(dayOf(date)).replace(/[.\u00a0]/g, '').trim(); }
  function monthRawLong(date) { return new Intl.DateTimeFormat(locale(), { month: 'long' }).format(dayOf(date)); }
  function dayShort(date) {
    var d = dayOf(date);
    if (lang === 'pt') return new Intl.DateTimeFormat(locale(), { weekday: 'short' }).format(d).replace(/[.]/g, '') + ' ' + d.getDate() + ' ' + monthRawShort(d);
    /* English keeps a capital on the month: "Tue 12 Jan" */
    return weekdayShort(d) + ' ' + d.getDate() + ' ' + monthShort(d);
  }
  function dayLong(date) {
    var d = dayOf(date);
    if (lang === 'pt') {
      var wd = new Intl.DateTimeFormat(locale(), { weekday: 'long' }).format(d).toLowerCase();
      return wd + ', ' + d.getDate() + ' de ' + monthRawLong(d).toLowerCase();
    }
    return weekdayLong(d) + ', ' + d.getDate() + ' ' + monthLong(d);
  }
  function monthYear(date) {
    return new Intl.DateTimeFormat(locale(), { month: 'long', year: 'numeric' }).format(dayOf(date));
  }
  function parseISO(iso) {
    var p = String(iso).split('-');
    return new Date(+p[0], +p[1] - 1, +p[2]);
  }
  function iso(date) {
    return date.getFullYear() + '-' + String(date.getMonth() + 1).padStart(2, '0') + '-' + String(date.getDate()).padStart(2, '0');
  }

  function set(next) {
    if (LANGS.indexOf(next) === -1 || next === lang) return;
    lang = next;
    save(lang);
    root.document.documentElement.lang = locale();
    listeners.forEach(function (fn) { fn(lang); });
  }
  function toggle() { set(lang === 'en' ? 'pt' : 'en'); }
  function onChange(fn) { listeners.push(fn); }

  root.document.documentElement.lang = locale();

  root.I18N = {
    t: t, ui: ui, money: money, minutes: minutes,
    weekdayShort: weekdayShort, weekdayLong: weekdayLong,
    dayShort: dayShort, dayLong: dayLong, monthYear: monthYear,
    monthShort: monthShort, parseISO: parseISO, iso: iso,
    locale: locale, set: set, toggle: toggle, onChange: onChange,
    isEmbedded: isEmbedded,
    get lang() { return lang; }
  };
})(window);
